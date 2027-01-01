"""Schemas for /v1/observation-comparisons: two photos of one plant on two days. Off by default, not approved for farmers."""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.environment import Identifier, UtcTime
from app.schemas.image_analysis import Milliseconds, QualityStatus
from app.schemas.prediction import Crop

ReviewStatus = Literal["NOT_REVIEWED", "IN_REVIEW", "REVIEWED"]
ComparisonStatus = Literal["NO_PREVIOUS_OBSERVATION", "COMPARISON_RELIABLE", "COMPARISON_UNRELIABLE"]
ChangeStatus = Literal["POSSIBLE_PROGRESSION", "POSSIBLE_IMPROVEMENT", "NO_SIGNIFICANT_VISIBLE_CHANGE"]


class Observation(BaseModel):
    """What the backend knows about one photo. The ids are the backend's own. Place, name and phone number are refused."""

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    observation_id: Identifier
    plant_id: Identifier
    farm_id: Identifier
    crop: Crop
    observed_at: UtcTime
    image_reference: Optional[Identifier] = None
    prediction_reference: Optional[Identifier] = None
    image_quality: Optional[QualityStatus] = Field(None, description="Of an earlier analysis. The service checks the photo itself again.")
    model_version: Optional[str] = Field(None, pattern=r"^[A-Za-z0-9][A-Za-z0-9._@+-]{0,63}$")
    expert_review_status: ReviewStatus = "NOT_REVIEWED"


class ObservationComparisonResponse(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    comparison_id: str
    current_observation_id: str
    previous_observation_id: Optional[str] = None
    comparison_status: ComparisonStatus
    change_status: Optional[ChangeStatus] = Field(None, description="Null unless comparison_status is COMPARISON_RELIABLE.")
    reasons: List[str] = Field(..., description="Why the photos cannot be compared, and notes.")
    similarity: Optional[float] = Field(None, ge=-1, le=1, description="After lining up both photos. 1 is the same picture.")
    shared_share: Optional[float] = Field(None, ge=0, le=1, description="Share of the current photo that both photos show.")
    discoloured_share_before: Optional[float] = Field(None, ge=0, le=1, description="Share of leaf-coloured pixels that are not green.")
    discoloured_share_now: Optional[float] = Field(None, ge=0, le=1)
    limit_status: Literal["NOT_APPROVED"] = "NOT_APPROVED"
    limitations: List[str]
    confirmed_by_expert: Literal[False] = False
    approved_for_farmer_display: Literal[False] = False
    duration_ms: float = Milliseconds
