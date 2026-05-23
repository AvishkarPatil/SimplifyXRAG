from typing import List, Dict, Any
from config import HYBRID_ALPHA, TOP_K_RESULTS
from .vector_store import VectorStore
from .keyword_search import BM25Search


class HybridRetriever:

    def __init__(self, vector_store: VectorStore, bm25_search: BM25Search):
        self.vector_store = vector_store
        self.bm25_search = bm25_search
        self.alpha = HYBRID_ALPHA

    def search(self, query: str, top_k: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
        semantic_results = self.vector_store.search(query, top_k=top_k * 2)
        keyword_results = self.bm25_search.search(query, top_k=top_k * 2)

        fused_scores: Dict[str, float] = {}
        fused_docs: Dict[str, Dict[str, Any]] = {}
        k = 60

        for result in semantic_results:
            doc_key = result["content"][:100]
            rrf_score = self.alpha * (1.0 / (k + result["rank"]))
            fused_scores[doc_key] = fused_scores.get(doc_key, 0) + rrf_score
            fused_docs[doc_key] = result

        for result in keyword_results:
            doc_key = result["content"][:100]
            rrf_score = (1 - self.alpha) * (1.0 / (k + result["rank"]))
            fused_scores[doc_key] = fused_scores.get(doc_key, 0) + rrf_score
            if doc_key not in fused_docs:
                fused_docs[doc_key] = result

        sorted_keys = sorted(fused_scores.keys(), key=lambda x: fused_scores[x], reverse=True)

        results = []
        for rank, key in enumerate(sorted_keys[:top_k]):
            doc = fused_docs[key]
            doc["score"] = fused_scores[key]
            doc["rank"] = rank + 1
            doc["search_type"] = "hybrid"
            results.append(doc)
        return results
