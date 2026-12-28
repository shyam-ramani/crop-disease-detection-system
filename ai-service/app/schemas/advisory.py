"""Pydantic schemas for POST /v1/agricultural-advisories. Research only. An advisory is never a diagnosis.

Exact coordinates, a village, names, phone numbers and free text have no field here, so they are refused with 422.
"""

from datetime import date, datetime
from typing import Annotated, List, Literal, Optional

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.environment import CoarseLocation, Identifier
from app.schemas.evidence import GeographicScope
from app.schemas.prediction import Crop, PredictionStatus
from app.schemas.reliability import GateStatus

SCHEMA_VERSION = "2.0"
Language = Literal["en", "gu"]
CropStage = Literal["SOWING", "VEGETATIVE", "FLOWERING", "POD_OR_BOLL_FORMATION", "MATURITY", "HARVEST"]
SoilParameter = Literal["ph", "organic_carbon", "nitrogen", "phosphorus", "potassium", "moisture"]
SoilSource = Literal["LAB_REPORT", "SOIL_HEALTH_CARD", "SENSOR", "SIMULATED", "FARMER_REPORTED", "DISTRICT_ESTIMATE"]
SoilClass = Literal["MEASURED_FARM_DATA", "FARMER_REPORTED", "DISTRICT_ESTIMATE", "MISSING"]
EvidenceState = Literal["VERIFIED_OFFICIAL", "SUPPORTED", "PARTIALLY_SUPPORTED", "CONFLICTING", "UNVERIFIED", "INSUFFICIENT",
                        "EXPERT_REVIEW_REQUIRED"]
SourceClass = Literal["A_OFFICIAL", "B_PEER_REVIEWED", "C_UNIVERSITY_OR_TECHNICAL", "D_EXTENSION", "E_COMMERCIAL_OR_NEWS", "F_UNVERIFIED"]
AdvisoryStatus = Literal["AVAILABLE", "DRAFT_FOR_EXPERT_REVIEW", "INSUFFICIENT_EVIDENCE", "EXPERT_REVIEW_REQUIRED", "NOT_ELIGIBLE"]
ContextQuality = Literal["GOOD", "PARTIAL", "MISSING"]
ToolName = Literal["knowledge_base", "soil", "weather", "research", "source_check"]
_Label = Annotated[str, StringConstraints(pattern=r"^\p{L}[\p{L}\p{M}\p{N} .'()/&-]*$", max_length=64)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Request ---------------------------------------------------------------------------------------------------------

class PredictionRecord(_Strict):
    """Read by the backend from its own database, never copied from the browser. The signature of the request vouches for it."""

    prediction_id: str = Field(..., pattern=r"^[A-Za-z0-9_-]{1,64}$")
    farmer_id: Identifier = Field(..., description="Owner of the prediction, as an opaque id. Never a name or a phone number.")
    farm_id: Optional[Identifier] = Field(None, description="Farm of the prediction. Without it there is no advice.")
    predicted_at: AwareDatetime = Field(..., description="When the prediction was made, with a time zone. An old one gives no advice.")
    crop: Crop
    disease: Optional[str] = Field(..., pattern=r"^[a-z0-9_]{1,64}$", description="The stored model class.")
    confidence: Optional[float] = Field(..., ge=0, le=1, strict=True, allow_inf_nan=False)
    status: Optional[PredictionStatus]
    gate_status: Optional[GateStatus] = None
    low_confidence: bool
    requires_expert_review: bool
    invalidated: bool = Field(..., description="True if the record failed or was withdrawn.")
    inference_source: Literal["FASTAPI", "MOCK"]
    model_version: Optional[str] = Field(..., pattern=r"^[A-Za-z0-9._@+-]{1,64}$")


class Requester(_Strict):
    farmer_id: Identifier = Field(..., description="The signed-in farmer, as an opaque id.")


class SoilMeasurement(_Strict):
    parameter: SoilParameter
    value: float = Field(..., strict=True, allow_inf_nan=False)
    unit: Literal["ph", "percent", "kg_per_ha"]
    source: SoilSource
    measured_on: Optional[date] = None


class FarmContext(CoarseLocation):
    farm_id: Identifier
    farmer_id: Identifier = Field(..., description="Owner of the farm.")
    crop_stage: Optional[CropStage] = None
    sowing_date: Optional[date] = None
    variety: Optional[_Label] = None
    irrigation_method: Optional[_Label] = None
    soil_type: Optional[_Label] = Field(None, description="As reported by the farmer.")
    soil_measurements: List[SoilMeasurement] = Field(default_factory=list, max_length=30)


class Preferences(_Strict):
    language: Language = "en"
    include_prevention: bool = True
    include_monitoring: bool = True
    include_chemical_information: bool = False


class Consent(_Strict):
    district_weather: bool = Field(False, description="The farmer agreed that weather is looked up for the district.")


class AdvisoryRequest(_Strict):
    prediction: PredictionRecord
    requester: Requester
    farm_context: FarmContext
    preferences: Preferences = Preferences()
    consent: Consent = Consent()


# --- Response --------------------------------------------------------------------------------------------------------

class Note(BaseModel):
    code: str
    message: str


class Action(BaseModel):
    claim_id: str
    action: str = Field(..., description="The exact text of the knowledge base claim, or its draft translation.")
    original_text: str = Field(..., description="Always the English claim, word for word.")
    translation: Literal["ORIGINAL", "DRAFT_NOT_REVIEWED", "NOT_TRANSLATED"]
    category: str
    why_it_matters: str
    applicability: GeographicScope
    evidence_state: EvidenceState
    source_ids: List[str] = Field(..., min_length=1)
    conditions: List[Note]
    time_relevance: Literal["NOW", "ANOTHER_STAGE", "STAGE_NOT_KNOWN"]
    requires_expert_review: bool


class SourcedStatement(BaseModel):
    claim_id: str
    text: str
    applicability: GeographicScope
    evidence_state: EvidenceState
    source_ids: List[str] = Field(..., min_length=1)


class SoilValue(BaseModel):
    parameter: SoilParameter
    data_class: SoilClass
    value: Optional[float] = None
    unit: Optional[str] = None
    source: Optional[SoilSource] = None
    measured_on: Optional[date] = None
    usable: bool = Field(..., description="Measured on the farm, recent enough, and not contradicted.")
    problems: List[Literal["MISSING", "STALE", "DATE_MISSING", "DATE_IN_FUTURE", "OUT_OF_RANGE", "WRONG_UNIT", "CONFLICTING", "SIMULATED",
                           "NOT_MEASURED_ON_FARM"]]


class SoilReport(BaseModel):
    soil_type: Optional[str] = Field(None, description="Farmer-reported. Never derived from the district.")
    values: List[SoilValue]


class WeatherValue(BaseModel):
    name: Literal["air_temperature", "relative_humidity", "rain_now", "wind_speed", "cloud_cover", "rain_last_7_days", "rain_next_3_days"]
    value: float
    unit: Literal["celsius", "percent", "mm", "km_per_h"]


class WeatherReport(BaseModel):
    provider: str
    kind: Literal["WEATHER_MODEL"] = "WEATHER_MODEL"
    data_origin: Literal["LIVE", "CACHED"]
    district: str
    location_precision: Literal["DISTRICT_TOWN"] = "DISTRICT_TOWN"
    valid_at: datetime
    retrieved_at: datetime
    forecast_until: Optional[date]
    values: List[WeatherValue]
    missing: List[str]
    official_warnings: Literal["NOT_AVAILABLE"] = Field("NOT_AVAILABLE", description="No source of official warnings is connected.")
    attribution: str


class WeatherSection(BaseModel):
    status: Literal["AVAILABLE", "NOT_AVAILABLE"]
    reason: Optional[str] = None
    report: Optional[WeatherReport] = None
    documented_conditions: List[SourcedStatement] = Field(
        default_factory=list, description="Weather that sources name for this disease. Shown beside the weather, never as a risk level.")


class MonitoringPlan(BaseModel):
    signs_to_look_for: List[SourcedStatement]
    documented_stage: List[SourcedStatement]
    how_often: Literal["NOT_ESTABLISHED", "SEE_ACTIONS"]
    get_help_when: List[str]


class TreatmentInformation(BaseModel):
    """Always empty in this version. The type allows no product and no dose."""

    status: Literal["NOT_REQUESTED", "CHEMICAL_VERIFICATION_REQUIRED"]
    items: List[Annotated[str, Field(max_length=0)]] = Field(default_factory=list, max_length=0)
    message: str


class Source(BaseModel):
    source_id: str
    title: str
    organisation: str
    url: str
    published: Optional[str]
    read_on: str = Field(..., description="The day on which the team opened the source.")
    source_class: SourceClass
    crop: str
    region: str
    limitations: str
    link_now: Literal["NOT_CHECKED", "OPENS", "NOT_FOUND", "NOT_REACHED"]


class ResearchCandidate(BaseModel):
    """A paper for the expert to read. Only its abstract was checked, so it never supports advice."""

    title: str
    url: str
    published_year: Optional[int]
    retrieved_at: datetime
    source_class: Literal["B_PEER_REVIEWED"] = "B_PEER_REVIEWED"
    names_crop: bool
    names_disease: bool
    region: Literal["GUJARAT", "INDIA", "NOT_STATED"]
    evidence_state: Literal["UNVERIFIED", "INSUFFICIENT"]
    limitations: List[Literal["ABSTRACT_ONLY", "NO_ABSTRACT", "OLD", "DATE_MISSING", "OTHER_CROP", "OTHER_DISEASE", "REGION_NOT_STATED"]]
    used_for_advice: Literal[False] = False


class ContextReport(BaseModel):
    weather: ContextQuality
    soil: ContextQuality
    regional_evidence: ContextQuality
    missing: List[str] = Field(..., description="Fields that were not given. Nothing is assumed for them.")


class WithheldClaim(BaseModel):
    claim_id: str
    reason: str


class RegionalContext(BaseModel):
    state: Optional[str]
    district: Optional[str]
    district_evidence: Literal["NOT_AVAILABLE"] = Field("NOT_AVAILABLE", description="No source here is specific to one district.")


class ToolStep(BaseModel):
    tool: ToolName
    status: Literal["DONE", "SKIPPED", "FAILED"]
    reason: Optional[str] = None
    duration_ms: float


class AdvisoryResponse(BaseModel):
    schema_version: Literal["2.0"] = SCHEMA_VERSION
    advisory_id: str
    prediction_id: str
    status: AdvisoryStatus
    reasons: List[str]
    message: str
    crop: Crop
    disease: Optional[str] = Field(..., description="The stored model class, unchanged. Not a diagnosis. Null when the photo result may not be shown.")
    model_version: Optional[str] = Field(..., description="Copied from the request. It says which model made the prediction.")
    disease_name: Optional[str] = Field(None, description="Set only when steps are listed.")
    language: Language
    regional_context: RegionalContext
    context_quality: ContextReport
    immediate_actions: List[Action]
    prevention_steps: List[Action]
    soil_management: List[Action]
    soil: SoilReport
    weather_precautions: WeatherSection
    monitoring_plan: Optional[MonitoringPlan]
    treatment_information: TreatmentInformation
    warnings: List[Note]
    sources: List[Source]
    research_candidates: List[ResearchCandidate]
    withheld_claims: List[WithheldClaim]
    expert_review_required: bool
    farmer_release_approved: Literal[False] = Field(False, description="Always false in this version. Do not show the advisory to farmers.")
    diagnosis_confirmed: Literal[False] = False
    model_prediction_unchanged: Literal[True] = True
    planner: Literal["RULES", "LLM"]
    tool_steps: List[ToolStep]
    knowledge_base_version: str
    engine_version: str
    generated_at: datetime
