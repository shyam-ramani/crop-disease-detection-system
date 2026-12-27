"""Pydantic schemas for /v2 reliability endpoints."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.schemas.prediction import (
    Crop, DecisionFields, Milliseconds, PredictionStatus, Probability, TopPrediction, check_ranking,
)

GateStatus = Literal[
    "ACCEPTED", "REJECTED_QUALITY", "REJECTED_LOW_GATE_MARGIN", "REJECTED_NON_PLANT",
    "REJECTED_UNSUPPORTED_CROP", "REJECTED_OOD", "INTERNAL_ERROR",
]


class QualityFlagsV2(BaseModel):
    laplacian_var: float
    mean_luma: float
    blur_min: float
    luma_min: float
    luma_max: float
    passed: bool


class DiseasePredictionV2(BaseModel):
    predicted_class: str = Field(..., min_length=1)
    confidence: float = Probability
    low_confidence: bool
    raw_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    top_3: List[TopPrediction]
    confidence_note: str = (
        "Calibrated model confidence (temperature-scaled); not disease severity or guaranteed correctness."
    )
    diagnosis_status: Optional[str] = Field(
        None, description="EXPERT_VERIFICATION_REQUIRED when the predicted label must not be shown as a diagnosis."
    )
    advisory_message: Optional[str] = Field(None, description="Safe text to show in place of the disease name.")

    @model_validator(mode="after")
    def _consistent(self) -> "DiseasePredictionV2":
        check_ranking(self.predicted_class, self.confidence, self.top_3)
        return self


class OodMetricsV2(BaseModel):
    energy_t: float
    mahalanobis: float
    combined_score: float
    threshold: float
    rejected: bool


class ReliabilityV2Response(DecisionFields):
    prediction_id: str = Field(..., min_length=1)
    success: bool
    crop: Crop
    gate_status: GateStatus
    prediction_status: Optional[PredictionStatus] = Field(
        None, description="Null only when gate_status is INTERNAL_ERROR.")
    low_confidence: Optional[bool] = Field(
        None, description="Same value as disease_prediction.low_confidence, where V1 clients look for it.")
    detected_crop: Optional[str] = None
    gate_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    gate_margin: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    rejection_reason: Optional[str] = None
    quality_flags: Optional[QualityFlagsV2] = None
    disease_prediction: Optional[DiseasePredictionV2] = None
    ood_metrics: Optional[OodMetricsV2] = None
    model_versions: Dict[str, str]
    requires_expert_review: bool
    inference_time_ms: float = Milliseconds

    @model_validator(mode="after")
    def _label_only_when_accepted(self) -> "ReliabilityV2Response":
        accepted = self.gate_status == "ACCEPTED"
        if self.success is not accepted or (self.disease_prediction is not None) is not accepted:
            raise ValueError("a disease label is allowed only, and always, with gate_status ACCEPTED")
        return self


class V2HealthResponse(BaseModel):
    enabled: bool
    ready: bool
    device: str
    model_versions: Dict[str, str]
