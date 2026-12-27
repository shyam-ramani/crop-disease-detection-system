"""Pydantic schemas for /v1/environmental-assessments. They describe air and soil. They never speak about a disease.

Only a broken message is refused with 422. A bad reading is accepted and reported with its own status, so that one broken
sensor does not hide the others.
"""

from datetime import datetime, timezone
from typing import Annotated, Any, List, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from app.schemas.evidence import ClaimEvidence, ClaimStrength, GeographicScope
from app.schemas.prediction import Crop

SCHEMA_VERSION = "1.0"
Parameter = Literal["air_temperature", "relative_humidity", "soil_moisture", "soil_temperature", "light_intensity", "leaf_wetness"]
ReadingStatus = Literal["VALID", "SUSPICIOUS", "INVALID", "MISSING", "STALE", "UNCALIBRATED"]
CalibrationStatus = Literal["CALIBRATED", "FACTORY_CALIBRATED", "UNCALIBRATED", "EXPIRED", "UNKNOWN"]
DataOrigin = Literal["SENSOR", "SIMULATED", "MANUAL"]


def parse_utc(value: Any) -> datetime:
    """ISO 8601 text with a time zone. A bare number or a time without a zone could mean several things, so it is refused."""
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and len(value) <= 40 and "T" in value.upper():
        moment = datetime.fromisoformat(value)
    else:
        raise ValueError("Use ISO 8601 text with a date and a time.")
    if moment.tzinfo is None:
        raise ValueError("The time zone is missing. Add Z for UTC.")
    try:
        return moment.astimezone(timezone.utc)
    except OverflowError:
        raise ValueError("The date is out of range.") from None


def _envelope_time(value: Any) -> datetime:
    try:
        return parse_utc(value)
    except ValueError:  # the text of the original error can repeat what was sent
        raise ValueError("Use ISO 8601 text with a date, a time and a time zone, such as 2026-01-31T06:30:00Z.") from None


Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")]
UtcTime = Annotated[datetime, BeforeValidator(_envelope_time)]
_Place = Annotated[str, Field(pattern=r"^\p{L}[\p{L}\p{M} .'()&-]*$", max_length=64)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CoarseLocation(_Strict):
    """State and district only. Exact coordinates are refused, because nothing here needs them."""

    state: Optional[_Place] = None
    district: Optional[_Place] = None


class QualityMetadata(_Strict):
    error_flag: bool = Field(False, description="True if the sensor or the device reports a fault.")
    error_code: Optional[str] = Field(None, pattern=r"^[A-Za-z0-9_.-]{1,32}$")


class SensorReading(_Strict):
    parameter: str = Field(..., pattern=r"^[a-z][a-z0-9_]{0,39}$", description="One of the six names, such as soil_temperature.")
    value: Any = Field(None, description="A number. Null means that the sensor gave no value.")
    unit: Optional[str] = Field(None, pattern=r"^[A-Za-z0-9%/_.°µ^-]{1,24}$")
    measurement_type: Optional[str] = Field(None, pattern=r"^[A-Z][A-Z0-9_]{0,39}$")
    sensor_id: Identifier
    sensor_model: Optional[str] = Field(None, pattern=r"^[A-Za-z0-9][A-Za-z0-9 ._/+-]{0,63}$")
    calibration_status: CalibrationStatus = "UNKNOWN"
    quality: QualityMetadata = Field(default_factory=QualityMetadata)
    measured_at: Any = Field(None, description="ISO 8601 with a time zone. Without it the time of the message is used, with a note.")


class EnvironmentalAssessmentRequest(_Strict):
    schema_version: Literal["1.0"]
    device_id: Identifier
    farm_id: Identifier
    field_id: Optional[Identifier] = None
    crop: Crop
    crop_stage: Optional[str] = Field(None, pattern=r"^[a-z][a-z0-9_-]{0,39}$", description="Recorded only. No rule uses it yet.")
    data_origin: DataOrigin = Field(..., description="Required, so that simulated values can never pass as real ones.")
    timestamp: UtcTime = Field(..., description="When the device made this message.")
    received_at: Optional[UtcTime] = Field(None, description="When the platform received it.")
    location: Optional[CoarseLocation] = None
    readings: List[SensorReading] = Field(..., max_length=100)


class Notice(BaseModel):
    code: str
    message: str


class ReadingIssue(Notice):
    status: Optional[ReadingStatus] = Field(None, description="The status this issue leads to. Null for a note that changes nothing.")


class ReadingRecord(BaseModel):
    reading_index: int = Field(..., description="Position in the request, from 0.")
    parameter: str
    value: Optional[float] = Field(None, description="Null if what was sent is not a finite number.")
    unit: Optional[str] = None
    measurement_type: Optional[str] = None
    sensor_id: str
    sensor_model: Optional[str] = None
    calibration_status: CalibrationStatus
    measured_at: Optional[datetime] = None


class ReadingQuality(BaseModel):
    reading_index: int
    parameter: str
    sensor_id: str
    status: ReadingStatus = Field(..., description="The most serious issue decides.")
    issues: List[ReadingIssue]
    is_current: bool = Field(..., description="True for the newest reading of this sensor and parameter.")
    usable_for_interpretation: bool
    seconds_since_measurement: Optional[int] = None
    seconds_since_ingestion: Optional[int] = None
    reporting_delay_seconds: Optional[int] = None
    maximum_age_seconds: Optional[int] = None


class Interpretation(BaseModel):
    parameters: List[Parameter]
    sensor_id: Optional[str] = None
    observed_value: Optional[float] = None
    unit: Optional[str] = None
    crop: Crop
    status: Literal["DESCRIBED", "INSUFFICIENT_EVIDENCE", "NOT_ASSESSED"]
    condition: Optional[str] = Field(None, description="Set only if the status is DESCRIBED.")
    interpretation: str
    reasons: List[str] = Field(..., description="Why nothing was described. Empty if the status is DESCRIBED.")
    rule_id: Optional[str] = None
    evidence_claim_ids: List[str] = []
    source_ids: List[str] = []
    geographic_scope: Optional[GeographicScope] = None
    evidence_status: Optional[ClaimStrength] = None
    verification_status: Optional[Literal["NOT_EXPERT_APPROVED"]] = None
    limitations: List[str] = []


class EnvironmentalAssessmentResponse(BaseModel):
    assessment_id: str = Field(..., description="The same input, result and versions always give the same id.")
    schema_version: Literal["1.0"] = "1.0"
    device_id: str
    farm_id: str
    field_id: Optional[str] = None
    crop: Crop
    crop_stage: Optional[str] = None
    data_origin: DataOrigin
    location: Optional[CoarseLocation] = None
    message_timestamp: datetime
    received_at: Optional[datetime] = None
    assessment_timestamp: datetime
    data_quality_status: Literal["COMPLETE", "PARTIAL", "NOT_USABLE"] = Field(
        ..., description="COMPLETE: every current reading of all six parameters is valid. NOT_USABLE: no valid reading at all.")
    interpretation_possible: bool = Field(..., description="True if at least one value could be described.")
    interpretation_blockers: List[str]
    sensor_readings: List[ReadingRecord]
    sensor_quality: List[ReadingQuality]
    missing_parameters: List[Parameter]
    stale_parameters: List[Parameter]
    suspicious_parameters: List[Parameter]
    invalid_parameters: List[Parameter]
    uncalibrated_parameters: List[Parameter]
    unsupported_parameters: List[str]
    environmental_interpretation: List[Interpretation]
    evidence: List[ClaimEvidence]
    warnings: List[Notice]
    limitations: List[str]
    approved_for_farmer_display: Literal[False] = False
    knowledge_base_version: Optional[str] = None
    engine_version: str
