from typing import List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class Citation:
    source: str
    source_type: str
    content_snippet: str
    relevance_score: float
    department: str


@dataclass
class AnswerWithCitations:
    answer: str
    citations: List[Citation]
    confidence: float
    reasoning: str
    sources_used: List[str]
    retrieval_metadata: Dict[str, Any] = field(default_factory=dict)


class CitationEngine:

    def build_citations(self, retrieved_docs: List[Dict[str, Any]]) -> List[Citation]:
        citations = []
        for doc in retrieved_docs:
            meta = doc.get("metadata", {})
            citations.append(Citation(
                source=meta.get("source", "Unknown"),
                source_type=meta.get("source_type", "unknown"),
                content_snippet=doc.get("content", "")[:200],
                relevance_score=doc.get("score", 0.0),
                department=meta.get("department", "general"),
            ))
        return citations

    def calculate_confidence(self, retrieved_docs: List[Dict[str, Any]], query: str) -> float:
        if not retrieved_docs:
            return 0.0

        scores = [doc.get("score", 0) for doc in retrieved_docs]
        avg_score = sum(scores) / len(scores) if scores else 0
        doc_count_factor = min(1.0, len(retrieved_docs) / 3)
        sources = set(doc.get("metadata", {}).get("source_type", "") for doc in retrieved_docs)
        diversity_factor = min(1.0, len(sources) / 2)
        top_score = max(scores) if scores else 0

        confidence = (
            0.35 * avg_score +
            0.25 * doc_count_factor +
            0.15 * diversity_factor +
            0.25 * top_score
        )
        return round(min(1.0, max(0.0, confidence)), 3)

    def create_answer_with_citations(
        self,
        answer: str,
        retrieved_docs: List[Dict[str, Any]],
        query: str,
        routing_info: Dict[str, Any],
    ) -> AnswerWithCitations:
        citations = self.build_citations(retrieved_docs)
        confidence = self.calculate_confidence(retrieved_docs, query)
        sources_used = list(set(
            doc.get("metadata", {}).get("source", "Unknown") for doc in retrieved_docs
        ))

        if confidence >= 0.7:
            conf_label = "HIGH"
        elif confidence >= 0.4:
            conf_label = "MEDIUM"
        else:
            conf_label = "LOW"

        reasoning = (
            f"Confidence: {conf_label} ({confidence:.1%}). "
            f"Based on {len(retrieved_docs)} retrieved documents from "
            f"{len(sources_used)} source(s). "
            f"Query intent: {routing_info.get('intent', 'general')}."
        )

        return AnswerWithCitations(
            answer=answer,
            citations=citations,
            confidence=confidence,
            reasoning=reasoning,
            sources_used=sources_used,
            retrieval_metadata={
                "query": query,
                "intent": routing_info.get("intent", "general"),
                "routing_confidence": routing_info.get("confidence", 0),
                "docs_retrieved": len(retrieved_docs),
            },
        )
