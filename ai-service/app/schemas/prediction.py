"""Pydantic schemas for Smart Crop Health AI Service."""

from typing import Dict, List
from pydantic import BaseModel, Field


class TopPrediction(BaseModel):
    class_name: str = Field(..., alias="class")
    confidence: float

    model_config = {"populate_by_name": True}


class PredictionResponse(BaseModel):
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


class HealthResponse(BaseModel):
    status: str
    models_loaded: Dict[str, bool]
    available_crops: List[str]
    device: str
    v2_pipeline_ready: bool = False


class ModelInfo(BaseModel):
    crop: str
    architecture: str
    num_classes: int
    model_version: str
    ready: bool


class ModelsListResponse(BaseModel):
    models: List[ModelInfo]
