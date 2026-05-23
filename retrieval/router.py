from typing import List, Dict, Any
import re


class QueryRouter:

    INTENT_PATTERNS = {
        "financial": {
            "keywords": ["revenue", "budget", "expense", "profit", "cost", "salary",
                        "compensation", "financial", "quarterly", "fiscal", "invoice",
                        "payment", "billing", "forecast", "earnings"],
            "sources": ["csv", "sql", "pdf"],
            "department_hint": "finance",
        },
        "compliance": {
            "keywords": ["compliance", "regulation", "audit", "policy", "violation",
                        "gdpr", "hipaa", "sox", "risk", "control", "governance",
                        "standard", "certification", "assessment"],
            "sources": ["pdf", "json", "csv"],
            "department_hint": "compliance",
        },
        "hr": {
            "keywords": ["employee", "hiring", "onboarding", "performance", "review",
                        "leave", "attendance", "training", "headcount", "attrition",
                        "benefits", "promotion", "termination"],
            "sources": ["csv", "sql", "pdf"],
            "department_hint": "hr",
        },
        "operations": {
            "keywords": ["incident", "outage", "deployment", "server", "uptime",
                        "latency", "error", "alert", "monitoring", "infrastructure",
                        "system", "log", "performance", "cpu", "memory"],
            "sources": ["json", "csv", "pdf"],
            "department_hint": "operations",
        },
        "engineering": {
            "keywords": ["code", "release", "sprint", "bug", "feature", "api",
                        "architecture", "database", "migration", "testing",
                        "deployment", "pipeline", "repository"],
            "sources": ["json", "pdf", "csv"],
            "department_hint": "engineering",
        },
        "general": {
            "keywords": [],
            "sources": ["pdf", "csv", "json", "sql"],
            "department_hint": None,
        },
    }

    def route_query(self, query: str) -> Dict[str, Any]:
        query_lower = query.lower()
        intent_scores: Dict[str, float] = {}

        for intent, config in self.INTENT_PATTERNS.items():
            if intent == "general":
                continue
            score = sum(1 for kw in config["keywords"] if kw in query_lower)
            if score > 0:
                intent_scores[intent] = score

        if not intent_scores:
            return {
                "intent": "general",
                "confidence": 0.5,
                "target_sources": ["pdf", "csv", "json", "sql"],
                "department_hint": None,
                "reasoning": "No specific intent detected, searching all sources.",
            }

        top_intent = max(intent_scores, key=intent_scores.get)
        max_score = intent_scores[top_intent]
        confidence = min(0.95, 0.5 + (max_score * 0.15))

        config = self.INTENT_PATTERNS[top_intent]
        return {
            "intent": top_intent,
            "confidence": confidence,
            "target_sources": config["sources"],
            "department_hint": config["department_hint"],
            "reasoning": f"Query classified as '{top_intent}' intent (matched {int(max_score)} keywords).",
        }

    def extract_entities(self, query: str) -> Dict[str, List[str]]:
        entities = {
            "dates": re.findall(r'\b\d{4}[-/]\d{2}[-/]\d{2}\b', query),
            "numbers": re.findall(r'\b\d+(?:\.\d+)?\b', query),
            "departments": [],
        }
        query_lower = query.lower()
        for dept in ["engineering", "finance", "hr", "operations", "compliance", "executive"]:
            if dept in query_lower:
                entities["departments"].append(dept)
        return entities
