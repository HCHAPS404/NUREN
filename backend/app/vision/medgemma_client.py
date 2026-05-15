"""Vision client wrapper.

Pairs the abstract `LLMProvider` with the strict Pydantic schema in
`vision/schemas.py` to guarantee deterministic, validated visual findings
before they enter the agent pipeline.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

import structlog
from pydantic import ValidationError

from app.agents.llm_provider import LLMProvider, get_llm_provider
from app.vision.schemas import ClinicalVisionResult

logger = structlog.get_logger("nuren.vision")

VISION_SYSTEM_PROMPT = """You are a clinical image analysis AI assistant.
Analyze the provided medical image and return ONLY a valid JSON object.
The JSON must strictly conform to the ClinicalVisionResult schema provided.
Do NOT include any text, explanation, or markdown outside the JSON object.
Do NOT invent or hallucinate clinical findings not visible in the image.
If a field cannot be determined from the image, use null or the closest
valid enum value with low confidence score.

ClinicalVisionResult schema (JSON Schema):
{schema}
"""


class MedGemmaVisionClient:
    """High-level facade for clinical image analysis."""

    def __init__(self, provider: LLMProvider | None = None) -> None:
        self.provider = provider or get_llm_provider()

    async def analyze(
        self,
        *,
        image_base64: str,
        image_type: str,
        analysis_mode: str = "cloud_full",
        max_retries: int = 2,
        agent_id: str = "VisionTool",
    ) -> ClinicalVisionResult:
        """Analyze an image, validate against schema, retry on parse failure.

        Returns a validated `ClinicalVisionResult`. If all retries fail,
        returns a `ClinicalVisionResult` with `validation_status='rejected'`
        and a graceful fallback message in `analysis_limitations`.
        """
        schema_str = json.dumps(ClinicalVisionResult.model_json_schema())
        system = VISION_SYSTEM_PROMPT.format(schema=schema_str)
        user = (
            f"image_type={image_type} | analysis_mode={analysis_mode} | "
            "Analyze the image and return ClinicalVisionResult JSON only."
        )

        last_error: str | None = None
        for attempt in range(max_retries + 1):
            try:
                raw = await self.provider.analyze_image(
                    image_base64=image_base64,
                    system_prompt=system,
                    user_prompt=user,
                    agent_id=agent_id,
                )
                result = ClinicalVisionResult.model_validate_json(raw)
                return self._validate_physiology(result)
            except ValidationError as exc:
                last_error = f"Schema validation failed: {str(exc)[:200]}"
                logger.warning("vision_schema_invalid", attempt=attempt, error=last_error)
            except Exception as exc:
                last_error = f"Vision provider error: {str(exc)[:200]}"
                logger.warning("vision_provider_error", attempt=attempt, error=last_error)
            await asyncio.sleep(0.5 * (attempt + 1))

        return ClinicalVisionResult(
            analysis_timestamp=datetime.now(timezone.utc).isoformat(),
            analysis_mode=analysis_mode,  # type: ignore[arg-type]
            image_type=image_type,  # type: ignore[arg-type]
            overall_clinical_concern="low",
            key_findings=["Vision analysis unavailable — manual assessment required."],
            recommended_immediate_action=None,
            analysis_limitations=[last_error or "Unknown error"],
            validation_status="rejected",
        )

    @staticmethod
    def _validate_physiology(result: ClinicalVisionResult) -> ClinicalVisionResult:
        """Flag results whose values fall outside plausible clinical ranges."""
        if result.facial_expression:
            fe = result.facial_expression
            if fe.cpot_estimated_score > 8:
                result.validation_status = "flagged"
            if fe.confidence < 0.4:
                result.analysis_limitations.append(
                    "Low confidence facial analysis — image quality or patient position."
                )
        if result.wound_analysis and result.wound_analysis.estimated_area_cm2:
            if result.wound_analysis.estimated_area_cm2 > 500:
                result.validation_status = "flagged"
                result.analysis_limitations.append(
                    "Wound area estimate flagged — verify manually."
                )
        return result
