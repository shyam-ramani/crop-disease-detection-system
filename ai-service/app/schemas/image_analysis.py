"""Schemas for /v1/image-analyses. The address is off by default and not approved for farmers.

Every step says how far it can be trusted. NOT_VALIDATED means: the step runs, but nobody has shown that it is right in the field.
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.prediction import Crop, DecisionFields, Milliseconds, PredictionStatus, TopPrediction

SCHEMA_VERSION = "1.0"
Validation = Literal["NOT_VALIDATED", "REGRESSION_TESTED_ONLY"]
IndicatorStatus = Literal["OK", "WARNING", "NOTE", "NOT_MEASURED"]
QualityStatus = Literal["ACCEPTABLE", "RECAPTURE_REQUIRED"]
ImageType = Literal["PLANT", "LEAF", "STEM", "FRUIT", "SOIL", "OTHER_CROP", "HUMAN", "ANIMAL", "VEHICLE", "BUILDING",
                    "NON_PLANT_OBJECT", "UNKNOWN"]
CropStatus = Literal["NOT_CHECKED", "UNCERTAIN", "SIGNAL_MATCHES", "SIGNAL_OTHER_SUPPORTED_CROP", "SIGNAL_OTHER_CROP", "SIGNAL_NON_PLANT"]
UnknownCategory = Literal["UNRELATED_IMAGE", "NON_PLANT_IMAGE", "OTHER_CROP", "UNSUPPORTED_CROP", "HEALTHY_PLANT", "UNKNOWN_DISEASE",
                          "POOR_QUALITY_IMAGE", "KNOWN_DISEASE", "UNCERTAIN_RESULT"]
OpinionStatus = Literal["AGREES", "DISAGREES", "SECOND_MODEL_UNSURE", "NOT_AVAILABLE"]
StepStatus = Literal["COMPLETED", "SKIPPED", "NOT_AVAILABLE", "FAILED"]


class _Model(BaseModel):
    model_config = ConfigDict(protected_namespaces=())


class QualityIndicator(_Model):
    name: str
    status: IndicatorStatus
    value: Optional[float] = None
    limit: Optional[str] = None
    limit_status: Literal["IN_USE", "NOT_APPROVED", "NONE"] = "NONE"
    meaning: str


class ImageAnalysis(_Model):
    image_type: ImageType = Field("UNKNOWN", description="UNKNOWN unless a step can tell. People, animals and vehicles are not recognised.")
    image_type_validation: Validation = "NOT_VALIDATED"
    quality_status: QualityStatus
    quality_indicators: List[QualityIndicator]
    enhancement_applied: bool
    enhancement_steps: List[str] = Field(default_factory=list)
    enhanced_result: Literal["NOT_NEEDED", "SAME_RESULT", "DIFFERENT_RESULT", "NOT_AVAILABLE"]


class CropIdentification(_Model):
    crop: Crop = Field(..., description="The crop that the user chose. The service does not confirm it.")
    status: CropStatus
    confirmed: Literal[False] = False
    signal_confidence: Optional[float] = Field(None, ge=0, le=1, allow_inf_nan=False)
    validation: Validation = "NOT_VALIDATED"


class Region(_Model):
    """A box as shares of the photo, from the top left corner."""

    left: float = Field(..., ge=0, le=1)
    top: float = Field(..., ge=0, le=1)
    right: float = Field(..., ge=0, le=1)
    bottom: float = Field(..., ge=0, le=1)

    @model_validator(mode="after")
    def _has_an_area(self) -> "Region":
        if self.right <= self.left or self.bottom <= self.top:
            raise ValueError("a region needs an area")
        return self


class Localization(_Model):
    class_name: str
    method: Literal["GRAD_CAM"] = "GRAD_CAM"
    model_version: str
    grid: List[int] = Field(..., min_length=2, max_length=2, description="Rows and columns. The map has no finer detail.")
    regions: List[Region]
    region_meaning: Literal["AREA_USED_BY_THE_MODEL"] = "AREA_USED_BY_THE_MODEL"
    evidence_quality: Validation = "NOT_VALIDATED"


class DiseaseCandidate(TopPrediction):
    model_config = ConfigDict(populate_by_name=True, protected_namespaces=())
    evidence: Literal["SHARE_OF_ONE_CHOICE"] = Field(
        "SHARE_OF_ONE_CHOICE", description="The model must choose one class. This is no separate probability of each disease.")


class MultiDisease(_Model):
    status: Literal["NOT_SUPPORTED_BY_MODEL"] = "NOT_SUPPORTED_BY_MODEL"
    more_than_one_possible: bool = Field(..., description="Two classes are close. This does not mean that both are present.")
    same_region: Optional[float] = Field(None, ge=0, le=1, description="How far the areas used for the two best classes overlap.")
    confirmed_diseases: List[str] = Field(default_factory=list, max_length=0, description="Always empty.")


class UnknownAnalysis(_Model):
    category: UnknownCategory
    familiarity: Literal["LIKE_TRAINING_PHOTOS", "UNLIKE_TRAINING_PHOTOS", "NOT_AVAILABLE"]
    score: Optional[float] = None
    limit: Optional[float] = None
    limit_status: Literal["NOT_APPROVED"] = "NOT_APPROVED"


class DiseaseAnalysis(_Model):
    predicted_class: str
    candidates: List[DiseaseCandidate]
    localization: List[Localization]
    multi_disease: MultiDisease
    unknown: UnknownAnalysis


class EnvironmentalContext(_Model):
    status: Literal["NOT_PROVIDED", "AVAILABLE", "INVALID", "NOT_AVAILABLE"]
    source: Optional[Literal["SENSOR", "SIMULATED", "MANUAL"]] = None
    assessment: Optional[Dict[str, Any]] = Field(None, description="Answer of /v1/environmental-assessments, unchanged.")
    weather_provider: Literal["NOT_AVAILABLE"] = "NOT_AVAILABLE"
    rainfall: Literal["NOT_AVAILABLE"] = "NOT_AVAILABLE"
    used_for_diagnosis: Literal[False] = False


class SecondOpinion(_Model):
    status: OpinionStatus
    predicted_class: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0, le=1, allow_inf_nan=False)
    model_version: Optional[str] = None
    independence: Literal["SAME_TRAINING_SOURCES"] = "SAME_TRAINING_SOURCES"
    can_confirm: Literal[False] = False


class TraceStep(_Model):
    step: str
    status: StepStatus
    reasons: List[str] = Field(default_factory=list, description="Reasons that this step gave for holding the result back.")
    duration_ms: float = Milliseconds


class ResearchCase(_Model):
    """A record for the backend to store, if the farmer agrees. The AI service stores nothing."""

    case_id: str
    created_at: datetime
    crop: Crop
    category: UnknownCategory
    reasons: List[str]
    crop_status: CropStatus
    quality_status: QualityStatus
    model_outputs: Dict[str, Any]
    consent_status: Literal["NOT_RECORDED"] = "NOT_RECORDED"
    expert_review_status: Literal["NOT_REVIEWED"] = "NOT_REVIEWED"
    label_history: List[Dict[str, Any]] = Field(default_factory=list, max_length=0)
    may_be_used_for_training: Literal[False] = False
    is_a_new_disease: Literal[False] = False


class Pictures(_Model):
    """Small JPEG pictures as base64 text, without camera data. Only if the caller asked for them."""

    enhanced: Optional[str] = None
    heat_map: Optional[str] = None


class ImageAnalysisResponse(DecisionFields):
    model_config = ConfigDict(protected_namespaces=())

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    analysis_id: str
    prediction_id: str = Field(..., description="Id of the V1 prediction inside this answer.")
    final_status: PredictionStatus = Field(..., description="Same value as prediction_status.")
    requires_expert_review: bool
    advisory_message: Optional[str] = None
    image_analysis: ImageAnalysis
    crop_identification: CropIdentification
    disease_analysis: DiseaseAnalysis
    environmental_context: EnvironmentalContext
    second_opinion: SecondOpinion
    research_case: Optional[ResearchCase] = None
    pictures: Optional[Pictures] = None
    model_versions: Dict[str, str]
    limitations: List[str]
    trace: List[TraceStep]
    inference_time_ms: float = Milliseconds
    diagnosis_confirmed: Literal[False] = False
    approved_for_farmer_display: Literal[False] = False

    @model_validator(mode="after")
    def _consistent(self) -> "ImageAnalysisResponse":
        accepted = self.prediction_status == "ACCEPTED"
        if self.final_status != self.prediction_status or accepted != (self.displayable_class is not None):
            raise ValueError("status and displayable class do not fit together")
        if accepted == bool(self.decision_reasons):
            raise ValueError("an accepted result has no reasons, a held-back one has at least one")
        return self
