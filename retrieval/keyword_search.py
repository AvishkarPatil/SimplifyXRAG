from typing import List, Dict, Any, Optional
import numpy as np
from rank_bm25 import BM25Okapi


class BM25Search:

    def __init__(self):
        self.documents: List[Dict[str, Any]] = []
        self.tokenized_corpus: List[List[str]] = []
        self.bm25: Optional[BM25Okapi] = None

    def index_documents(self, chunks: List[Dict[str, Any]]):
        self.documents = chunks
        self.tokenized_corpus = [
            self._tokenize(chunk["content"]) for chunk in chunks
        ]
        if self.tokenized_corpus:
            self.bm25 = BM25Okapi(self.tokenized_corpus)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        if not self.bm25 or not self.documents:
            return []

        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for rank, idx in enumerate(top_indices):
            if scores[idx] > 0:
                doc = self.documents[idx]
                results.append({
                    "content": doc["content"],
                    "metadata": {
                        "source": doc.get("source", ""),
                        "source_type": doc.get("source_type", ""),
                        "department": doc.get("department", "general"),
                        "security_level": doc.get("security_level", "internal"),
                        "title": doc.get("title", ""),
                    },
                    "score": float(scores[idx]),
                    "rank": rank + 1,
                    "search_type": "keyword",
                })
        return results

    def _tokenize(self, text: str) -> List[str]:
        return text.lower().split()
