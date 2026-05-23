import os
from typing import List, Dict, Any, Optional
from config import OPENAI_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from .prompt_templates import PromptTemplates


class LLMGenerator:

    def __init__(self):
        self.api_key = OPENAI_API_KEY
        self.model = LLM_MODEL
        self.templates = PromptTemplates()
        self._client = None

    @property
    def client(self):
        if self._client is None and self.api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key)
            except Exception:
                self._client = None
        return self._client

    def generate(self, query: str, retrieved_docs: List[Dict[str, Any]],
                 user_role: Optional[str] = None, user_department: Optional[str] = None,
                 clearance_level: Optional[str] = None) -> str:
        context = PromptTemplates.format_context(retrieved_docs)
        sources = PromptTemplates.format_sources(retrieved_docs)

        if user_role and clearance_level:
            prompt = PromptTemplates.SENSITIVE_QUERY_PROMPT.format(
                context=context,
                user_role=user_role,
                user_department=user_department or "general",
                clearance_level=clearance_level,
                query=query,
            )
        elif len(set(doc.get("metadata", {}).get("source_type", "") for doc in retrieved_docs)) > 1:
            prompt = PromptTemplates.MULTI_SOURCE_PROMPT.format(
                context=context,
                sources=sources,
                query=query,
            )
        else:
            prompt = PromptTemplates.RAG_PROMPT.format(
                context=context,
                query=query,
            )

        if self.client:
            return self._generate_openai(prompt)
        return self._generate_extractive(query, retrieved_docs)

    def _generate_openai(self, prompt: str) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PromptTemplates.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=LLM_TEMPERATURE,
                max_tokens=LLM_MAX_TOKENS,
            )
            return response.choices[0].message.content
        except Exception as e:
            return self._generate_extractive_from_prompt(prompt, str(e))

    def _generate_extractive(self, query: str, retrieved_docs: List[Dict[str, Any]]) -> str:
        if not retrieved_docs:
            return "I don't have enough information in the available documents to answer this question."

        query_words = set(query.lower().split())
        scored_sentences = []

        for doc in retrieved_docs:
            content = doc.get("content", "")
            source = doc.get("metadata", {}).get("source", "Unknown")
            sentences = content.replace("\n", ". ").split(". ")
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) < 10:
                    continue
                sentence_words = set(sentence.lower().split())
                overlap = len(query_words & sentence_words)
                if overlap > 0:
                    scored_sentences.append((overlap, sentence, source))

        if not scored_sentences:
            best_doc = retrieved_docs[0]
            source = best_doc.get("metadata", {}).get("source", "Unknown")
            content = best_doc.get("content", "")[:500]
            return (
                f"Based on the available documents, here is the most relevant information:\n\n"
                f"{content}\n\n[Source: {source}]"
            )

        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        top_sentences = scored_sentences[:5]

        answer_parts = ["Based on the available enterprise documents:\n"]
        sources_cited = set()
        for _, sentence, source in top_sentences:
            answer_parts.append(f"- {sentence}")
            sources_cited.add(source)

        answer_parts.append(f"\n\n[Sources: {', '.join(sources_cited)}]")
        confidence = "MEDIUM" if len(top_sentences) >= 3 else "LOW"
        answer_parts.append(f"\nConfidence: {confidence}")
        return "\n".join(answer_parts)

    def _generate_extractive_from_prompt(self, prompt: str, error: str) -> str:
        return (
            f"[Note: LLM API unavailable ({error}). Using extractive fallback.]\n\n"
            f"The retrieved context contains relevant information. "
            f"Please review the sources directly for detailed answers."
        )
