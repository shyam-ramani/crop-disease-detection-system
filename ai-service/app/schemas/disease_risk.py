"""Pydantic schemas for /v1/disease-risk-assessments.

There is no risk level and no probability, because no source and no validated model supports one. Two fields are fixed for that reason:
risk_category is always NOT_AVAILABLE and diagnosis_confirmed is always false.
"""

from datetime import datetime
from typing import Annotated, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.environment import (
    CoarseLocation, DataOrigin, EnvironmentalAssessmentRequest, Notice, Parameter,
)
from app.schemas.evidence import ClaimEvidence, ClaimStrength, GeographicScope
from app.schemas.prediction import Crop

RiskStatus = Literal[
    "ASSESSMENT_AVAILABLE", "REVIEW_REQUIRED", "CONFLICTING_EVIDENCE", "INSUFFICIENT_EVIDENCE", "INSUFFICIENT_DATA",
    "STALE_ENVIRONMENTAL_DATA", "INVALID_ENVIRONMENTAL_DATA", "GEOGRAPHIC_SCOPE_MISMATCH", "UNSUPPORTED_DISEASE",
]
EvidenceClass = Literal[
    "USABLE_FOR_EXPERIMENTAL_RULE", "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE", "GEOGRAPHICALLY_LIMITED", "NOT_DISEASE_SPECIFIC",
    "UNVERIFIED",
]


class DiseaseRiskRequest(BaseModel):
    """Send the sensor message itself, not a finished environmental assessment: the service checks the readings again.

    So nobody can hand in a reading that is marked as valid but is not, and an old result cannot pass as a current one.
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    environmental_message: EnvironmentalAssessmentRequest = Field(
        ..., description="The same message as for POST /v1/environmental-assessments. It holds the crop, the state and the readings.")
    environmental_assessment_id: Optional[str] = Field(
        None, pattern=r"^[0-9a-f]{32}$", description="If given, it must be the id that the message has right now. Otherwise 409.")
    disease_ids: Optional[List[Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,63}$")]]] = Field(
        None, min_length=1, max_length=40,
        description="Knowledge base ids. Without it, every disease of the crop that has a rule. Naming a disease never means that it is present.")


class ConditionResult(BaseModel):
    parameter: Parameter
    measurement_type: str
    unit: str
    documented_lowest: float
    documented_highest: Optional[float] = None
    lowest_included: bool
    result: Literal["INSIDE_DOCUMENTED_RANGE", "OUTSIDE_DOCUMENTED_RANGE", "NOT_COMPARED"]
    reading_indexes: List[int] = Field(..., description="The readings that were compared, as numbered in the message.")
    observed_values: List[float]
    reasons: List[str] = Field(..., description="Why nothing was compared.")
    evidence_claim_id: str


class DiseaseAssessment(BaseModel):
    disease_id: str
    status: RiskStatus
    reasons: List[Notice]
    explanation: str
    evidence_class: Optional[EvidenceClass] = None
    environmental_match: Optional[Literal["ALL_DOCUMENTED_CONDITIONS_PRESENT", "NOT_ALL_DOCUMENTED_CONDITIONS_PRESENT"]] = Field(
        None, description="Set only if the status is ASSESSMENT_AVAILABLE. Neither value is a risk level.")
    rule_id: Optional[str] = None
    rule_version: Optional[str] = None
    conditions: List[ConditionResult] = []
    open_conditions: List[Notice] = Field([], description="What the sources name but nobody can check with the readings.")
    evidence_claim_ids: List[str] = []
    source_ids: List[str] = []
    geographic_scope: Optional[GeographicScope] = None
    evidence_status: Optional[ClaimStrength] = None
    verification_status: Optional[Literal["NOT_EXPERT_APPROVED", "EXPERT_APPROVED"]] = None
    limitations: List[str] = []


class DiseaseWithoutRule(BaseModel):
    disease_id: str
    evidence_class: EvidenceClass
    reason: str


class DiseaseRiskResponse(BaseModel):
    assessment_id: str = Field(..., description="The same input, result and versions always give the same id.")
    schema_version: Literal["1.0"] = "1.0"
    environmental_assessment_id: str
    device_id: str
    farm_id: str
    crop: Crop
    crop_stage: Optional[str] = None
    location: Optional[CoarseLocation] = None
    data_origin: DataOrigin
    assessment_timestamp: datetime
    assessment_status: RiskStatus = Field(..., description="The status of the disease for which the assessment got furthest.")
    risk_category: Literal["NOT_AVAILABLE"] = "NOT_AVAILABLE"
    diagnosis_confirmed: Literal[False] = False
    statement: str
    data_quality_status: Literal["COMPLETE", "PARTIAL", "NOT_USABLE"]
    missing_parameters: List[Parameter]
    stale_parameters: List[Parameter]
    suspicious_parameters: List[Parameter]
    invalid_parameters: List[Parameter]
    uncalibrated_parameters: List[Parameter]
    diseases: List[DiseaseAssessment]
    diseases_without_rule: List[DiseaseWithoutRule]
    evidence: List[ClaimEvidence]
    warnings: List[Notice]
    limitations: List[str]
    approved_for_farmer_display: Literal[False] = False
    knowledge_base_version: str
    environmental_engine_version: str
    rule_registry_version: str
    engine_version: str
