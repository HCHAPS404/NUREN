"""ADK function-tool that exposes the vision pipeline.

The DiagnosticAgent / TriageAgent call this tool whenever a camera frame
is available. The output is a dict containing the validated
`ClinicalVisionResult` plus the ready-to-inject RAG context string.
"""

from __future__ import annotations

import asyncio
from typing import Any

from app.vision.medgemma_client import MedGemmaVisionClient

_client = MedGemmaVisionClient()


def analyze_clinical_image(
    image_base64: str,
    image_type: str,
    analysis_mode: str = "cloud_full",
) -> dict[str, Any]:
    """Run the vision pipeline on a clinical image.

    Args:
      image_base64: Base64-encoded JPEG/PNG.
      image_type: One of `facial`, `wound`, `full_body`, `scene`.
      analysis_mode: `cloud_full` or `edge_reduced`.

    Returns:
      vision_result: full ClinicalVisionResult dict.
      rag_context_string: structured natural-language string ready to
        concatenate into the agent prompt context.
      validation_status: one of `validated`, `flagged`, `rejected`.
    """
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(
            _client.analyze(
                image_base64=image_base64,
                image_type=image_type,
                analysis_mode=analysis_mode,
            )
        )
    finally:
        loop.close()

    return {
        "vision_result": result.model_dump(mode="json"),
        "rag_context_string": result.to_rag_context_string(),
        "validation_status": result.validation_status,
    }


# ── ADK tool registration (lazy — google-adk may not be installed in CI) ──
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    analyze_clinical_image_tool = FunctionTool(func=analyze_clinical_image)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):  # noqa: D401
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    analyze_clinical_image_tool = _StubTool(analyze_clinical_image)
