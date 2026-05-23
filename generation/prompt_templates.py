class PromptTemplates:

    SYSTEM_PROMPT = """You are an enterprise AI assistant with access to internal company data.
Your role is to provide accurate, well-sourced answers based ONLY on the provided context.

CRITICAL RULES:
1. ONLY use information from the provided context documents.
2. If the context doesn't contain enough information, say so clearly.
3. ALWAYS cite your sources using [Source: filename] format.
4. Never fabricate or hallucinate information.
5. If multiple sources conflict, mention the discrepancy.
6. Provide confidence level (HIGH/MEDIUM/LOW) based on context relevance.
7. Be concise but thorough."""

    RAG_PROMPT = """Based on the following context documents, answer the user's question.

CONTEXT DOCUMENTS:
{context}

USER QUESTION: {query}

INSTRUCTIONS:
- Answer based ONLY on the provided context
- Cite sources using [Source: filename] format
- If information is insufficient, state what's missing
- Provide a confidence assessment

ANSWER:"""

    MULTI_SOURCE_PROMPT = """You have retrieved information from multiple enterprise data sources.
Synthesize a comprehensive answer from these sources.

RETRIEVED CONTEXT:
{context}

SOURCES USED:
{sources}

USER QUESTION: {query}

INSTRUCTIONS:
- Synthesize information across all relevant sources
- Clearly attribute each piece of information to its source
- Note any conflicts or inconsistencies between sources
- Provide confidence level and reasoning

ANSWER:"""

    SENSITIVE_QUERY_PROMPT = """The user's query touches on sensitive/restricted information.
Only provide information that has been verified as accessible to this user's role.

ACCESSIBLE CONTEXT (filtered by RBAC):
{context}

USER ROLE: {user_role}
USER DEPARTMENT: {user_department}
CLEARANCE LEVEL: {clearance_level}

USER QUESTION: {query}

INSTRUCTIONS:
- Only reference information from the accessible context
- Do NOT hint at the existence of restricted documents
- If the accessible context is insufficient, say the information is not available to the user's role
- Never suggest the user seek higher clearance

ANSWER:"""

    @classmethod
    def format_context(cls, retrieved_docs: list) -> str:
        context_parts = []
        for i, doc in enumerate(retrieved_docs, 1):
            source = doc.get("metadata", {}).get("source", "Unknown")
            source_type = doc.get("metadata", {}).get("source_type", "unknown")
            content = doc.get("content", "")
            context_parts.append(
                f"[Document {i}] (Source: {source}, Type: {source_type})\n{content}\n"
            )
        return "\n---\n".join(context_parts)

    @classmethod
    def format_sources(cls, retrieved_docs: list) -> str:
        sources = set()
        for doc in retrieved_docs:
            source = doc.get("metadata", {}).get("source", "Unknown")
            sources.add(source)
        return "\n".join(f"- {s}" for s in sorted(sources))
