import json
import sys
import os
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import POLICIES_DIR
from rbac.models import User, Role, Permission, SecurityLevel, Document
from rbac.engine import RBACEngine
from retrieval import VectorStore, BM25Search, HybridRetriever, QueryRouter
from generation import LLMGenerator, CitationEngine
from ingestion import PDFLoader, SQLCSVLoader, JSONLogLoader
from config import DOCUMENTS_DIR, DATABASES_DIR, LOGS_DIR

console = Console()


class EnterpriseRAG:

    def __init__(self):
        self.rbac_engine = RBACEngine()
        self.query_router = QueryRouter()
        self.citation_engine = CitationEngine()
        self.llm = LLMGenerator()
        self.users = {}
        self.roles = {}
        self.doc_metadata = {}

        self.vector_store = VectorStore()
        self.bm25_search = BM25Search()
        self.hybrid_retriever = None

        self._load_policies()
        self._initialize_search()

    def _load_policies(self):
        roles_file = POLICIES_DIR / "role_definitions.json"
        if roles_file.exists():
            with open(roles_file) as f:
                role_data = json.load(f)
            for role_name, config in role_data.items():
                clearance = SecurityLevel(config["security_clearance"])
                permission = Permission(
                    departments=config["departments"],
                    security_clearance=clearance,
                    data_sources=config["data_sources"],
                    can_access_pii=config["can_access_pii"],
                    can_access_financial=config["can_access_financial"],
                )
                self.roles[role_name] = Role(
                    name=role_name,
                    description=config["description"],
                    permission=permission,
                )

        users_file = POLICIES_DIR / "user_role_mappings.json"
        if users_file.exists():
            with open(users_file) as f:
                user_data = json.load(f)
            for u in user_data:
                role = self.roles.get(u["role"])
                if role:
                    user = User(
                        user_id=u["user_id"],
                        name=u["name"],
                        email=u["email"],
                        department=u["department"],
                        role=role,
                    )
                    self.users[u["user_id"]] = user

        meta_file = POLICIES_DIR / "document_metadata.json"
        if meta_file.exists():
            with open(meta_file) as f:
                doc_data = json.load(f)
            for d in doc_data:
                self.doc_metadata[d["filename"]] = d

    def _initialize_search(self):
        all_chunks = []
        pdf_loader = PDFLoader(DOCUMENTS_DIR)
        all_chunks.extend(pdf_loader.load_all())
        sql_loader = SQLCSVLoader(DATABASES_DIR)
        all_chunks.extend(sql_loader.load_all())
        json_loader = JSONLogLoader(LOGS_DIR)
        all_chunks.extend(json_loader.load_all())

        self.bm25_search.index_documents(all_chunks)
        self.hybrid_retriever = HybridRetriever(self.vector_store, self.bm25_search)

    def query(self, user_id: str, question: str) -> dict:
        user = self.users.get(user_id)
        if not user:
            return {"error": f"User '{user_id}' not found.", "answer": None}

        routing = self.query_router.route_query(question)
        retrieved = self.hybrid_retriever.search(question, top_k=10)

        filtered_docs = []
        denied_count = 0
        for doc in retrieved:
            meta = doc.get("metadata", {})
            source_file = Path(meta.get("source", "")).name
            doc_meta = self.doc_metadata.get(source_file, {})
            doc_obj = Document(
                doc_id=doc_meta.get("doc_id", "unknown"),
                title=meta.get("title", source_file),
                source_type=meta.get("source_type", "pdf"),
                department=meta.get("department", "general"),
                security_level=SecurityLevel(meta.get("security_level", "internal")),
                contains_pii=doc_meta.get("contains_pii", False),
                contains_financial=doc_meta.get("contains_financial", False),
            )
            allowed, reason = self.rbac_engine.check_access(user, doc_obj)
            if allowed:
                filtered_docs.append(doc)
            else:
                denied_count += 1

        answer = self.llm.generate(
            query=question,
            retrieved_docs=filtered_docs,
            user_role=user.role.name,
            user_department=user.department,
            clearance_level=user.role.permission.security_clearance.value,
        )

        cited_answer = self.citation_engine.create_answer_with_citations(
            answer=answer,
            retrieved_docs=filtered_docs,
            query=question,
            routing_info=routing,
        )

        return {
            "answer": cited_answer.answer,
            "confidence": cited_answer.confidence,
            "reasoning": cited_answer.reasoning,
            "citations": [
                {
                    "source": c.source,
                    "type": c.source_type,
                    "snippet": c.content_snippet,
                    "relevance": c.relevance_score,
                }
                for c in cited_answer.citations
            ],
            "routing": routing,
            "access_info": {
                "docs_retrieved": len(retrieved),
                "docs_accessible": len(filtered_docs),
                "docs_denied": denied_count,
            },
            "user": {
                "name": user.name,
                "role": user.role.name,
                "clearance": user.role.permission.security_clearance.value,
            },
        }


def display_response(response: dict):
    if response.get("error"):
        console.print(f"[red]Error: {response['error']}[/red]")
        return

    user_info = response["user"]
    console.print(Panel(
        f"User: {user_info['name']} | Role: {user_info['role']} | Clearance: {user_info['clearance']}",
        title="[bold]User Context[/bold]",
        border_style="blue",
    ))

    console.print(Panel(
        response["answer"],
        title="[bold green]Answer[/bold green]",
        border_style="green",
    ))

    conf = response["confidence"]
    color = "green" if conf >= 0.7 else "yellow" if conf >= 0.4 else "red"
    console.print(f"\n[{color}]Confidence: {conf:.1%}[/{color}]")
    console.print(f"[dim]{response['reasoning']}[/dim]")

    routing = response["routing"]
    console.print(f"\n[cyan]Intent: {routing['intent']} (confidence: {routing['confidence']:.0%})[/cyan]")
    console.print(f"[dim]{routing['reasoning']}[/dim]")

    access = response["access_info"]
    console.print(
        f"\n[dim]Documents: {access['docs_retrieved']} retrieved -> "
        f"{access['docs_accessible']} accessible, {access['docs_denied']} denied by RBAC[/dim]"
    )

    if response["citations"]:
        table = Table(title="Citations", show_lines=True)
        table.add_column("Source", style="cyan", max_width=40)
        table.add_column("Type", style="magenta")
        table.add_column("Relevance", style="green")
        table.add_column("Snippet", max_width=50)
        for cite in response["citations"][:5]:
            table.add_row(
                Path(cite["source"]).name,
                cite["type"],
                f"{cite['relevance']:.3f}",
                cite["snippet"][:50] + "...",
            )
        console.print(table)


def interactive_mode(rag: EnterpriseRAG):
    console.print("\n[bold]Available Users:[/bold]")
    for uid, user in rag.users.items():
        perm = user.role.permission
        console.print(
            f"  {uid}: {user.name} ({user.role.name}) - "
            f"Clearance: {perm.security_clearance.value}"
        )

    console.print("\n[bold yellow]Enter queries as: <user_id> | <question>[/bold yellow]")
    console.print("[dim]Example: USR-001 | What is our system architecture?[/dim]")
    console.print("[dim]Type 'quit' to exit[/dim]\n")

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if user_input.lower() in ("quit", "exit", "q"):
            break

        if "|" not in user_input:
            console.print("[red]Format: <user_id> | <question>[/red]")
            continue

        parts = user_input.split("|", 1)
        user_id = parts[0].strip()
        question = parts[1].strip()

        console.print(f"\n[bold]Processing query...[/bold]")
        response = rag.query(user_id, question)
        display_response(response)


def run_demo(rag: EnterpriseRAG):
    demo_queries = [
        ("USR-001", "What is our system architecture and deployment pipeline?"),
        ("USR-002", "What was our Q4 2024 revenue and EBITDA margin?"),
        ("USR-007", "What is the company's strategic plan for 2025?"),
        ("USR-006", "Show me employee salary information"),
        ("USR-004", "What are our data governance policies and incident response procedures?"),
        ("USR-005", "What are the M&A targets and financial forecasts?"),
    ]

    for user_id, question in demo_queries:
        console.print(f"\n{'='*70}")
        console.print(f"[bold cyan]Query: {question}[/bold cyan]")
        console.print(f"[dim]User: {user_id}[/dim]")
        console.print(f"{'='*70}")
        response = rag.query(user_id, question)
        display_response(response)
        console.print()


def main():
    console.print(Panel(
        "[bold]Enterprise RAG Intelligence System[/bold]\n"
        "Secure, context-aware retrieval with RBAC enforcement",
        border_style="blue",
    ))

    console.print("[yellow]Initializing RAG pipeline...[/yellow]")
    rag = EnterpriseRAG()
    console.print("[green]Pipeline ready![/green]\n")

    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        run_demo(rag)
    else:
        interactive_mode(rag)


if __name__ == "__main__":
    main()
