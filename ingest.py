import sys
from pathlib import Path
from rich.console import Console
from rich.progress import Progress

from config import DOCUMENTS_DIR, DATABASES_DIR, LOGS_DIR
from ingestion import PDFLoader, SQLCSVLoader, JSONLogLoader
from retrieval import VectorStore, BM25Search

console = Console()


def main():
    console.print("\n[bold blue]Enterprise RAG - Data Ingestion Pipeline[/bold blue]\n")

    all_chunks = []

    with Progress() as progress:
        task = progress.add_task("[green]Loading documents...", total=3)

        pdf_loader = PDFLoader(DOCUMENTS_DIR)
        doc_chunks = pdf_loader.load_all()
        all_chunks.extend(doc_chunks)
        console.print(f"  Loaded {len(doc_chunks)} chunks from documents")
        progress.advance(task)

        sql_loader = SQLCSVLoader(DATABASES_DIR)
        sql_chunks = sql_loader.load_all()
        all_chunks.extend(sql_chunks)
        console.print(f"  Loaded {len(sql_chunks)} chunks from databases")
        progress.advance(task)

        json_loader = JSONLogLoader(LOGS_DIR)
        json_chunks = json_loader.load_all()
        all_chunks.extend(json_chunks)
        console.print(f"  Loaded {len(json_chunks)} chunks from logs")
        progress.advance(task)

    console.print(f"\n[bold]Total chunks: {len(all_chunks)}[/bold]\n")

    console.print("[yellow]Building vector index...[/yellow]")
    vector_store = VectorStore()
    vector_store.add_documents(all_chunks)
    stats = vector_store.get_collection_stats()
    console.print(f"  Vector store: {stats['total_documents']} documents indexed\n")

    console.print("[yellow]Building BM25 keyword index...[/yellow]")
    bm25 = BM25Search()
    bm25.index_documents(all_chunks)
    console.print(f"  BM25 index: {len(all_chunks)} documents indexed\n")

    console.print("[bold green]Ingestion complete![/bold green]")
    return all_chunks


if __name__ == "__main__":
    main()
