"""RAG retrieval + agent context builder.

`build_agent_context` is the canonical way to assemble what a clinical
agent sees: country-specific RAG chunks + recent biomarkers + (already
serialized) vision context string. The combined block is what the
DiagnosticAgent / TriageAgent consume.
"""

from __future__ import annotations

from typing import Any

from app.data.indexer import get_indexer


def rag_query(
    query: str,
    country_code: str,
    top_k: int = 5,
    doc_types: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Run a similarity search against the country-specific RAG collection."""
    indexer = get_indexer()
    return indexer.query_rag(query, country_code=country_code, top_k=top_k, doc_types=doc_types)


def build_agent_context(
    patient_token: str,
    clinical_query: str,
    country_code: str,
    vision_context_string: str = "",
    top_k: int = 5,
) -> dict[str, Any]:
    """Build the complete context block for an agent prompt.

    Combines:
      1. pgvector RAG retrieval from the country-specific clinical DB
      2. (stub) recent biomarker readings from TimescaleDB
      3. Structured vision context string (already serialized)
    """
    rag_chunks = rag_query(clinical_query, country_code=country_code, top_k=top_k)
    rag_context = "\n".join(
        [
            f"[SOURCE: {c['source']} | COUNTRY: {c['country']} | SCORE: {c['score']:.2f}]\n{c['content']}"
            for c in rag_chunks
        ]
    ) or "No RAG chunks retrieved for this query."

    # Biomarker stub — wired to TimescaleDB in app/agents/tools/biomarker_tools.py
    biomarker_context = (
        f"[Recent biomarkers placeholder for patient {patient_token} — "
        "will be populated from biomarker_readings hypertable]"
    )

    full_context = (
        "=== COUNTRY-SPECIFIC CLINICAL KNOWLEDGE (RAG) ===\n"
        f"{rag_context}\n\n"
        "=== PATIENT BIOMARKERS (last 2h) ===\n"
        f"{biomarker_context}\n\n"
        "=== VISUAL CLINICAL FINDINGS (camera analysis) ===\n"
        f"{vision_context_string or 'No visual analysis performed for this case.'}"
    )

    return {
        "full_context": full_context,
        "rag_sources": [c["source"] for c in rag_chunks],
        "rag_country_used": country_code,
        "vision_included": bool(vision_context_string),
        "biomarker_window_hours": 2,
    }


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    rag_query_tool = FunctionTool(func=rag_query)
    build_agent_context_tool = FunctionTool(func=build_agent_context)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    rag_query_tool = _StubTool(rag_query)
    build_agent_context_tool = _StubTool(build_agent_context)
