"""Pydantic schemas for the camera-based clinical analysis pipeline.

Vision results are NEVER passed raw to the LLM. They are first validated
against these schemas, then serialized into a structured natural-language
string via `ClinicalVisionResult.to_rag_context_string()`, which becomes
the only form in which visual data enters the agent prompts.

This is the architectural cornerstone described in Section 4 of the
NUREN specification.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PainLevel(str, Enum):
    NONE = "none"        # CPOT 0
    MILD = "mild"        # CPOT 1-2
    MODERATE = "moderate"  # CPOT 3-4
    SEVERE = "severe"    # CPOT 5-6
    CRITICAL = "critical"  # CPOT 7-8


class WoundType(str, Enum):
    LACERATION = "laceration"
    ABRASION = "abrasion"
    PUNCTURE = "puncture"
    BURN = "burn"
    CONTUSION = "contusion"
    PRESSURE_INJURY = "pressure_injury"
    DIABETIC_ULCER = "diabetic_ulcer"
    SURGICAL = "surgical"
    UNKNOWN = "unknown"


class WoundSeverity(str, Enum):
    SUPERFICIAL = "superficial"
    PARTIAL = "partial_thickness"
    FULL = "full_thickness"
    DEEP = "deep_tissue"


class SkinColorIndicator(str, Enum):
    NORMAL = "normal"
    PALLOR = "pallor"
    CYANOSIS = "cyanosis"
    JAUNDICE = "jaundice"
    ERYTHEMA = "erythema"
    MOTTLING = "mottling"


class FacialExpressionIndicators(BaseModel):
    """CPOT-based facial action units.

    Validated 88% alignment with clinical CPOT scoring on the UNBC-McMaster,
    BioVid, and AI4Pain datasets.
    """

    pain_level: PainLevel
    cpot_estimated_score: int = Field(ge=0, le=8, description="CPOT scale 0-8")
    brow_furrowing: bool = Field(description="Corrugator activation detected")
    eye_tightening: bool = Field(description="Orbicularis oculi activation")
    lip_tightening: bool = Field(description="Orbicularis oris activation")
    nose_wrinkling: bool = Field(description="Levator labii activation")
    grimacing: bool = Field(description="Zygomaticus major activation")
    confidence: float = Field(ge=0.0, le=1.0)
    model_attention_region: str = Field(
        description="Primary facial region driving the prediction: eyebrows|eyes|lips|nose|full_face"
    )

    @field_validator("cpot_estimated_score")
    @classmethod
    def validate_cpot_range(cls, v: int) -> int:
        if v < 0 or v > 8:
            raise ValueError("CPOT score must be between 0 and 8")
        return v


class WoundAnalysisResult(BaseModel):
    """Structured wound assessment from MedGemma 4B vision model.

    Validated against DFU2020 dataset benchmarks (65-86% accuracy on
    independent images).
    """

    wound_present: bool
    wound_type: WoundType | None = None
    wound_severity: WoundSeverity | None = None
    estimated_area_cm2: float | None = Field(
        None,
        ge=0,
        le=2000,
        description="Estimated wound area in cm2. Null if not measurable from image.",
    )
    tissue_types_present: list[str] = Field(
        default_factory=list,
        description="List from: granulation, slough, necrosis, eschar, epithelial, bone_visible",
    )
    signs_of_infection: bool = Field(
        description="Presence of erythema halo, exudate, or peri-wound edema"
    )
    infection_indicators: list[str] = Field(
        default_factory=list,
        description="List from: erythema, purulent_exudate, edema, warmth_suggested, odor_not_assessable",
    )
    anatomical_location_suggested: str | None = None
    image_quality: Literal["adequate", "poor", "unacceptable"] = "adequate"
    confidence: float = Field(ge=0.0, le=1.0)
    clinical_urgency_suggested: Literal["routine", "urgent", "emergent"]


class SkinAssessmentResult(BaseModel):
    """Global skin assessment — color, circulation, perfusion."""

    color_indicator: SkinColorIndicator
    diaphoresis_detected: bool = Field(description="Sweating visible on skin")
    edema_visible: bool
    jugular_vein_distension: bool = Field(description="JVD visible — cardiac/volume indicator")
    respiratory_use_of_accessory_muscles: bool
    body_posture: Literal[
        "normal", "tripod", "fetal", "rigid", "flaccid", "unknown"
    ] = "unknown"
    altered_consciousness_signs: bool = Field(
        description="Eyes closed inappropriately, no response to surroundings"
    )
    confidence: float = Field(ge=0.0, le=1.0)


class ClinicalVisionResult(BaseModel):
    """Master schema for all camera-based clinical analysis.

    Every camera capture in NUREN MUST be reduced to this schema before
    its findings enter the agent pipeline. See `to_rag_context_string()`
    for the serialization contract.
    """

    analysis_timestamp: str
    analysis_mode: Literal["cloud_full", "edge_reduced"]
    image_type: Literal["facial", "wound", "full_body", "scene"]

    facial_expression: FacialExpressionIndicators | None = None
    wound_analysis: WoundAnalysisResult | None = None
    skin_assessment: SkinAssessmentResult | None = None

    overall_clinical_concern: Literal["low", "moderate", "high", "critical"]
    key_findings: list[str] = Field(
        description="Ordered list of 1-5 most clinically relevant visual findings, plain language"
    )
    recommended_immediate_action: str | None = Field(
        None,
        description="Single most urgent action if critical findings detected. Null otherwise.",
    )
    analysis_limitations: list[str] = Field(
        default_factory=list,
        description="Image quality issues or anatomical areas not assessable",
    )
    validation_status: Literal["validated", "flagged", "rejected"] = "validated"

    def to_rag_context_string(self) -> str:
        """Serialize this result into a structured natural-language string
        suitable for injection as RAG context into the agent prompt.

        This is how visual findings become part of the RAG pipeline without
        ever passing raw image embeddings to the LLM.
        """
        parts: list[str] = [
            f"[VISUAL ANALYSIS — {self.image_type.upper()} — {self.analysis_mode.upper()}]",
            f"Clinical concern level: {self.overall_clinical_concern.upper()}",
        ]

        if self.facial_expression:
            fe = self.facial_expression
            parts.append(
                f"Pain assessment (CPOT-based): level={fe.pain_level.value}, "
                f"estimated CPOT score={fe.cpot_estimated_score}/8, "
                f"confidence={fe.confidence:.0%}. "
                f"Facial indicators: brow_furrowing={fe.brow_furrowing}, "
                f"eye_tightening={fe.eye_tightening}, grimacing={fe.grimacing}."
            )

        if self.wound_analysis and self.wound_analysis.wound_present:
            wa = self.wound_analysis
            parts.append(
                f"Wound detected: type={wa.wound_type.value if wa.wound_type else 'unknown'}, "
                f"severity={wa.wound_severity.value if wa.wound_severity else 'unknown'}, "
                f"infection_signs={wa.signs_of_infection}, "
                f"tissue_types={', '.join(wa.tissue_types_present) if wa.tissue_types_present else 'not assessed'}, "
                f"clinical_urgency={wa.clinical_urgency_suggested}, "
                f"confidence={wa.confidence:.0%}."
            )

        if self.skin_assessment:
            sa = self.skin_assessment
            parts.append(
                f"Skin and perfusion assessment: color={sa.color_indicator.value}, "
                f"diaphoresis={sa.diaphoresis_detected}, "
                f"accessory_muscles_use={sa.respiratory_use_of_accessory_muscles}, "
                f"posture={sa.body_posture}, "
                f"altered_consciousness_signs={sa.altered_consciousness_signs}."
            )

        if self.key_findings:
            parts.append("Key clinical findings: " + "; ".join(self.key_findings) + ".")

        if self.recommended_immediate_action:
            parts.append(
                f"RECOMMENDED IMMEDIATE ACTION: {self.recommended_immediate_action}"
            )

        if self.analysis_limitations:
            parts.append(
                "Analysis limitations: " + "; ".join(self.analysis_limitations) + "."
            )

        return " ".join(parts)
