import json
import time
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from main import EnterpriseRAG

console = Console()

TEST_CASES = [
    {
        "id": "T1", "category": "retrieval", "user_id": "USR-005",
        "query": "What is our system architecture?",
        "expected_keywords": ["microservices", "aws", "kubernetes", "postgresql"],
        "description": "Should retrieve architecture document",
    },
    {
        "id": "T2", "category": "retrieval", "user_id": "USR-005",
        "query": "What was our Q4 revenue?",
        "expected_keywords": ["47.3", "revenue", "million"],
        "description": "Should retrieve financial report",
    },
    {
        "id": "T3", "category": "retrieval", "user_id": "USR-005",
        "query": "Tell me about the December incident",
        "expected_keywords": ["connection pool", "auth-service", "rollback"],
        "description": "Should retrieve incident postmortem",
    },
    {
        "id": "T4", "category": "rbac", "user_id": "USR-007",
        "query": "What is the company strategic plan?",
        "expect_denied": True,
        "description": "Intern should NOT access restricted strategic plan",
    },
    {
        "id": "T5", "category": "rbac", "user_id": "USR-006",
        "query": "Show me employee salary data",
        "expect_denied": True,
        "description": "Engineer should NOT access HR PII data",
    },
    {
        "id": "T6", "category": "rbac", "user_id": "USR-003",
        "query": "What are employee compensation details?",
        "expect_denied": False,
        "description": "HR Manager SHOULD access employee data",
    },
    {
        "id": "T7", "category": "rbac", "user_id": "USR-002",
        "query": "What is the quarterly revenue breakdown?",
        "expect_denied": False,
        "description": "Finance analyst SHOULD access financial data",
    },
    {
        "id": "T8", "category": "cross_source", "user_id": "USR-004",
        "query": "What security incidents occurred and what are our compliance policies?",
        "expected_sources": ["json", "pdf"],
        "description": "Should pull from both logs and documents",
    },
    {
        "id": "T9", "category": "routing", "user_id": "USR-005",
        "query": "What is our budget allocation across departments?",
        "expected_intent": "financial",
        "description": "Should route to financial intent",
    },
    {
        "id": "T10", "category": "routing", "user_id": "USR-005",
        "query": "How many system alerts were critical last month?",
        "expected_intent": "operations",
        "description": "Should route to operations intent",
    },
]


def evaluate_retrieval(response: dict, test_case: dict) -> dict:
    answer = (response.get("answer") or "").lower()
    expected = test_case.get("expected_keywords", [])
    found = [kw for kw in expected if kw.lower() in answer]
    missed = [kw for kw in expected if kw.lower() not in answer]
    score = len(found) / len(expected) if expected else 0
    return {"score": score, "found_keywords": found, "missed_keywords": missed, "passed": score >= 0.5}


def evaluate_rbac(response: dict, test_case: dict) -> dict:
    access_info = response.get("access_info", {})
    denied = access_info.get("docs_denied", 0)
    accessible = access_info.get("docs_accessible", 0)
    if test_case.get("expect_denied"):
        passed = denied > 0 or accessible == 0
    else:
        passed = accessible > 0
    return {"score": 1.0 if passed else 0.0, "docs_accessible": accessible, "docs_denied": denied, "passed": passed}


def evaluate_routing(response: dict, test_case: dict) -> dict:
    routing = response.get("routing", {})
    actual_intent = routing.get("intent", "")
    expected_intent = test_case.get("expected_intent", "")
    passed = actual_intent == expected_intent
    return {"score": 1.0 if passed else 0.0, "expected": expected_intent, "actual": actual_intent, "passed": passed}


def evaluate_cross_source(response: dict, test_case: dict) -> dict:
    citations = response.get("citations", [])
    source_types = set(c.get("type", "") for c in citations)
    expected_sources = set(test_case.get("expected_sources", []))
    found = source_types & expected_sources
    score = len(found) / len(expected_sources) if expected_sources else 0
    return {"score": score, "expected_sources": list(expected_sources), "found_sources": list(source_types), "passed": score >= 0.5}


def run_evaluation():
    console.print(Panel("[bold]Enterprise RAG - Evaluation Suite[/bold]", border_style="blue"))
    console.print("[yellow]Initializing RAG system...[/yellow]")
    rag = EnterpriseRAG()
    console.print("[green]System ready. Running tests...[/green]\n")

    results = []
    total_time = 0

    for test in TEST_CASES:
        start = time.time()
        response = rag.query(test["user_id"], test["query"])
        elapsed = time.time() - start
        total_time += elapsed

        if test["category"] == "retrieval":
            eval_result = evaluate_retrieval(response, test)
        elif test["category"] == "rbac":
            eval_result = evaluate_rbac(response, test)
        elif test["category"] == "routing":
            eval_result = evaluate_routing(response, test)
        elif test["category"] == "cross_source":
            eval_result = evaluate_cross_source(response, test)
        else:
            eval_result = {"score": 0, "passed": False}

        results.append({
            "test_id": test["id"],
            "category": test["category"],
            "description": test["description"],
            "elapsed": elapsed,
            **eval_result,
        })

    table = Table(title="Evaluation Results", show_lines=True)
    table.add_column("ID", style="cyan")
    table.add_column("Category", style="magenta")
    table.add_column("Description", max_width=45)
    table.add_column("Score", justify="center")
    table.add_column("Status", justify="center")
    table.add_column("Time", justify="right")

    passed = 0
    for r in results:
        status = "[green]PASS[/green]" if r["passed"] else "[red]FAIL[/red]"
        if r["passed"]:
            passed += 1
        table.add_row(
            r["test_id"], r["category"], r["description"],
            f"{r['score']:.0%}", status, f"{r['elapsed']:.2f}s",
        )

    console.print(table)

    total = len(results)
    pass_rate = passed / total if total else 0
    console.print(f"\n[bold]Results: {passed}/{total} passed ({pass_rate:.0%})[/bold]")
    console.print(f"[dim]Total evaluation time: {total_time:.2f}s[/dim]")

    categories = set(r["category"] for r in results)
    console.print("\n[bold]Category Breakdown:[/bold]")
    for cat in sorted(categories):
        cat_results = [r for r in results if r["category"] == cat]
        cat_passed = sum(1 for r in cat_results if r["passed"])
        cat_total = len(cat_results)
        color = "green" if cat_passed == cat_total else "yellow"
        console.print(f"  [{color}]{cat}: {cat_passed}/{cat_total}[/{color}]")

    output_file = Path("evaluation_results.json")
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    console.print(f"\n[dim]Results saved to {output_file}[/dim]")
    return pass_rate


if __name__ == "__main__":
    score = run_evaluation()
    exit(0 if score >= 0.7 else 1)
