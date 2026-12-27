"""Pydantic schemas for /v1/recommendations. A recommendation is never a diagnosis."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evidence import ClaimEvidence, GeographicScope
from app.schemas.prediction import Crop, PredictionStatus
from app.schemas.reliability import GateStatus

RecommendationStatus = Literal["AVAILABLE", "NO_APPROVED_GUIDANCE", "REVIEW_REQUIRED", "NOT_ELIGIBLE"]
RecommendationType = Literal[
    "MONITORING", "CULTURAL_PRACTICE", "FIELD_SANITATION", "WATER_MANAGEMENT", "BIOLOGICAL", "NUTRITION", "CHEMICAL",
]


class RecommendationRequest(BaseModel):
    """Copy the values from the prediction response. This service stores no predictions, so it cannot look one up."""

    model_config = ConfigDict(extra="forbid")

    prediction_id: str = Field(..., pattern=r"^[A-Za-z0-9_-]{1,64}$")
    crop: Crop
    prediction_status: Optional[PredictionStatus] = Field(
        ..., description="Required. Null, as V2 sends after an internal error, gives no recommendation.")
    predicted_class: Optional[str] = Field(
        None, pattern=r"^[a-z0-9_]{1,64}$", description="The model class, such as bacterial_blight. Null for a rejected photo.")
    gate_status: Optional[GateStatus] = Field(None, description="V2 only.")
    low_confidence: Optional[bool] = Field(None, description="If true, the result is treated as uncertain, whatever the status says.")
    state: Optional[str] = Field(None, max_length=64, description="Indian state of the farm. Only Gujarat is covered.")


class AdviceWarning(BaseModel):
    code: str
    message: str


class RecommendationItem(BaseModel):
    recommendation_type: RecommendationType
    title: str
    description: str
    action: str = Field(..., description="The exact text of the knowledge base claim.")
    reason: str
    evidence_claim_ids: List[str] = Field(..., min_length=1)
    source_ids: List[str] = Field(..., min_length=1)
    geographic_applicability: GeographicScope
    verification_status: Literal["EXPERT_APPROVED"] = "EXPERT_APPROVED"
    safety_notes: List[str]


class RecommendationResponse(BaseModel):
    recommendation_id: str = Field(..., description="The same input and versions always give the same id.")
    prediction_id: str
    crop: Crop
    disease_or_class: Optional[str] = Field(None, description="The model class that was sent. An identifier, not a diagnosis.")
    display_name: Optional[str] = Field(None, description="Set only when recommendations are available.")
    diagnosis_confirmed: Literal[False] = False
    recommendation_status: RecommendationStatus
    reasons: List[str] = Field(..., description="Codes for every check that held the advice back. Empty when available.")
    message: str = Field(..., description="Safe text to show to a farmer as it is.")
    recommendations: List[RecommendationItem]
    evidence: List[ClaimEvidence]
    warnings: List[AdviceWarning]
    requires_expert_review: bool
    generated_at: datetime
    knowledge_base_version: str
    engine_version: str
