from typing import List, Dict, Any, Optional
import chromadb
from sentence_transformers import SentenceTransformer
from config import VECTOR_DB_DIR, EMBEDDING_MODEL, TOP_K_RESULTS


class VectorStore:

    def __init__(self):
        self.client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        self.collection = self.client.get_or_create_collection(
            name="enterprise_docs",
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, chunks: List[Dict[str, Any]]):
        if not chunks:
            return

        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            ids = [chunk["chunk_id"] for chunk in batch]
            documents = [chunk["content"] for chunk in batch]
            embeddings = self.embedding_model.encode(documents).tolist()
            metadatas = []
            for chunk in batch:
                meta = {
                    "source": chunk.get("source", ""),
                    "source_type": chunk.get("source_type", ""),
                    "department": chunk.get("department", "general"),
                    "security_level": chunk.get("security_level", "internal"),
                    "title": chunk.get("title", ""),
                }
                metadatas.append(meta)
            self.collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )

    def search(self, query: str, top_k: int = TOP_K_RESULTS,
               filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        query_embedding = self.embedding_model.encode([query]).tolist()
        where_filter = filter_metadata if filter_metadata else None

        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        search_results = []
        if results["documents"] and results["documents"][0]:
            for idx, (doc, meta, dist) in enumerate(zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )):
                search_results.append({
                    "content": doc,
                    "metadata": meta,
                    "score": 1 - dist,
                    "rank": idx + 1,
                    "search_type": "semantic",
                })
        return search_results

    def get_collection_stats(self) -> Dict[str, Any]:
        return {
            "total_documents": self.collection.count(),
            "collection_name": "enterprise_docs",
        }
