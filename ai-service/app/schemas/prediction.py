"""Pydantic schemas for Smart Crop Health AI Service."""

from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TopPrediction(BaseModel):
    class_name: str = Field(..., alias="class")
    confidence: float

    model_config = {"populate_by_name": True}


class PredictionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    success: bool = True
    crop: str
    predicted_class: str
    confidence: float
    low_confidence: bool
    confidence_note: str = (
        "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness."
    )
    top_3: List[Dict[str, object]]
    model_name: str
    inference_time_ms: float
    # Additive fields: older consumers can ignore them.
    raw_confidence: Optional[float] = Field(None, description="Top-1 softmax before temperature scaling.")
    model_version: Optional[str] = None
    quality_warnings: List[str] = Field(
        default_factory=list, description="Advisory only: BLURRY, TOO_DARK or OVEREXPOSED."
    )
    requires_expert_review: bool = Field(
        False, description="True when confidence is low or the photo has a quality warning."
    )


class HealthResponse(BaseModel):
    status: str
    models_loaded: Dict[str, bool]
    available_crops: List[str]
    device: str
    v2_pipeline_ready: bool = False


class ModelInfo(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    crop: str
    architecture: str
    num_classes: int
    model_version: str
    ready: bool
    model_name: Optional[str] = None
    class_names: Optional[List[str]] = None
    temperature: Optional[float] = None
    low_confidence_threshold: Optional[float] = None
    checkpoint_sha256: Optional[str] = None


class ModelsListResponse(BaseModel):
    models: List[ModelInfo]
