# Enterprise RAG Intelligence System

Production-grade RAG pipeline with multi-format data ingestion, hybrid search, RBAC enforcement, and grounded answer generation with citations.

## Setup

```bash
pip install -r requirements.txt
python ingest.py
python main.py
python evaluate.py
```

## Usage

Interactive mode:
```
python main.py
```

Demo mode (shows RBAC enforcement across different user roles):
```
python main.py --demo
```

## Architecture

- Hybrid retrieval: semantic search (ChromaDB + sentence-transformers) combined with BM25 keyword search using Reciprocal Rank Fusion
- RBAC: Multi-level access control (public/internal/confidential/restricted) with department, PII, and financial data restrictions
- Query routing: Intent classification routes queries to relevant data sources
- Answer generation: OpenAI API with extractive fallback, always grounded in retrieved context
- Explainability: Confidence scoring, source citations, retrieval traceability, and full audit logging
