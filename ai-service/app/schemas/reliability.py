"""Pydantic schemas for /v2 reliability endpoints."""

from typing import Dict, List, Optional
from pydantic import BaseModel


class QualityFlagsV2(BaseModel):
    laplacian_var: float
    mean_luma: float
    blur_min: float
    luma_min: float
    luma_max: float
    passed: bool


class DiseasePredictionV2(BaseModel):
    predicted_class: str
    confidence: float
    low_confidence: bool
    raw_confidence: Optional[float] = None
    top_3: List[Dict[str, object]]
    confidence_note: str = (
        "Calibrated model confidence (temperature-scaled); not disease severity or guaranteed correctness."
    )


class OodMetricsV2(BaseModel):
    energy_t: float
    mahalanobis: float
    combined_score: float
    threshold: float
    rejected: bool


class ReliabilityV2Response(BaseModel):
    success: bool
    crop: str
    gate_status: str
    detected_crop: Optional[str] = None
    gate_confidence: Optional[float] = None
    gate_margin: Optional[float] = None
    rejection_reason: Optional[str] = None
    quality_flags: Optional[QualityFlagsV2] = None
    disease_prediction: Optional[DiseasePredictionV2] = None
    ood_metrics: Optional[OodMetricsV2] = None
    model_versions: Dict[str, str]
    requires_expert_review: bool
    inference_time_ms: float


class V2HealthResponse(BaseModel):
    enabled: bool
    ready: bool
    device: str
    model_versions: Dict[str, str]
