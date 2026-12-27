"""Pydantic schemas for Smart Crop Health AI Service."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

Crop = Literal["cotton", "groundnut"]
PredictionStatus = Literal["ACCEPTED", "LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED", "UNKNOWN"]
# Strict: a string or an out-of-range or non-finite number is an error, never converted.
Probability = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False)
Milliseconds = Field(..., ge=0.0, allow_inf_nan=False)


class TopPrediction(BaseModel):
    class_name: str = Field(..., alias="class", min_length=1)
    confidence: float = Probability

    model_config = {"populate_by_name": True}


def check_ranking(predicted_class: str, confidence: float, top_3: List[TopPrediction]) -> None:
    """The headline label must be the first of a sorted list of different classes."""
    names, scores = [t.class_name for t in top_3], [t.confidence for t in top_3]
    if not names or len(set(names)) != len(names):
        raise ValueError("top_3 is empty or repeats a class")
    if scores != sorted(scores, reverse=True):
        raise ValueError("top_3 is not sorted by confidence")
    if names[0] != predicted_class or scores[0] != confidence:
        raise ValueError("top_3 does not start with the predicted class")


class DecisionFields(BaseModel):
    """How far the label may be trusted. All fields are additions that older clients can ignore."""

    prediction_status: PredictionStatus
    decision_reasons: List[str] = Field(default_factory=list)
    confidence_margin: Optional[float] = Field(
        None, ge=0.0, le=1.0, allow_inf_nan=False, description="Best minus second-best calibrated confidence.")
    displayable_class: Optional[str] = Field(
        None, description="The class when prediction_status is ACCEPTED, otherwise null.")
    # Only False is allowed. Change this only together with an independently validated crop check.
    crop_identity_checked: Literal[False] = Field(
        False, description="Always false: the service has not verified that the photo shows the selected crop.")

    @computed_field(description="True unless prediction_status is ACCEPTED. False does not mean that the result is "
                                "correct or that the photo shows the selected crop.")
    @property
    def do_not_rely_on_prediction(self) -> bool:
        return self.prediction_status != "ACCEPTED"


class PredictionResponse(DecisionFields):
    model_config = ConfigDict(protected_namespaces=())

    prediction_id: str = Field(..., min_length=1)
    success: Literal[True] = True
    crop: Crop
    predicted_class: str = Field(..., min_length=1)
    confidence: float = Probability
    low_confidence: bool = Field(
        ..., description="True when the confidence is below the limit, the photo has a quality warning or the label is "
                         "unverified. Clients use it to withhold advice.")
    confidence_note: str = (
        "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness."
    )
    top_3: List[TopPrediction]
    model_name: str
    inference_time_ms: float = Milliseconds
    # Additive fields: older consumers can ignore them.
    raw_confidence: Optional[float] = Field(
        None, ge=0.0, le=1.0, allow_inf_nan=False, description="Top-1 softmax before temperature scaling.")
    model_version: Optional[str] = None
    quality_warnings: List[str] = Field(
        default_factory=list,
        description="BLURRY, TOO_DARK or OVEREXPOSED. Any of them holds the label back. Only the centre of the photo "
                    "is checked, so an empty list does not mean that the photo is good."
    )
    requires_expert_review: bool = Field(
        False, description="True when confidence is low, the photo has a quality warning or the label is unverified."
    )
    diagnosis_status: Optional[str] = Field(
        None, description="EXPERT_VERIFICATION_REQUIRED when the predicted label must not be shown as a diagnosis."
    )
    advisory_message: Optional[str] = Field(None, description="Safe text to show in place of the disease name.")

    @model_validator(mode="after")
    def _consistent(self) -> "PredictionResponse":
        check_ranking(self.predicted_class, self.confidence, self.top_3)
        return self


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
