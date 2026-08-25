"""
RAG Retriever — automatically builds a search query from a `FusedContext`
and retrieves the most relevant knowledge base chunks from ChromaDB to be
injected into the LLM prompt.
"""

from __future__ import annotations

from models.context_models import FusedContext
from rag.vector_store import vector_store
from utils.logger import get_logger

logger = get_logger(__name__)


class RAGRetriever:
    """Builds queries from fused context and retrieves relevant documents."""

    def build_query(self, context: FusedContext) -> str:
        """
        Construct a natural-language search query from the current context's
        triggered flags and summary, so retrieval reflects the *specific*
        hazard pattern rather than generic terms.
        """
        query_parts: list[str] = []

        if context.triggered_flags:
            query_parts.append("Safety guidance for: " + ", ".join(context.triggered_flags))
        else:
            query_parts.append("General safety monitoring guidance")

        query_parts.append(context.summary_text())

        if context.risk.overall_risk >= 0.6:
            query_parts.append("emergency escalation procedure")

        return ". ".join(query_parts)

    def retrieve(self, context: FusedContext, top_k: int | None = None) -> list[dict]:
        if context.risk.overall_risk <= 0.0 and not context.triggered_flags:
            # Nothing noteworthy happening — skip retrieval to save latency.
            return []

        query = self.build_query(context)
        results = vector_store.query(query_text=query, top_k=top_k)
        logger.debug("RAG retrieved {} doc(s) for query: {}", len(results), query)
        return results


rag_retriever = RAGRetriever()
