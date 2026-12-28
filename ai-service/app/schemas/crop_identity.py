"""The internal record of the crop identity shadow. No address returns it, and V1's answer never depends on it."""

from typing import Literal, Optional, Tuple

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, computed_field

# What the check itself can answer. It has no name for any other crop, so it can never say "tomato".
Answer = Literal["COTTON", "GROUNDNUT", "OTHER_CROP", "NON_LEAF", "UNCERTAIN"]
ShadowStatus = Literal["COTTON", "GROUNDNUT", "OTHER_CROP", "NON_LEAF", "UNCERTAIN", "POOR_IMAGE", "NOT_SUPPORTED", "ERROR"]
CropMatch = Literal["MATCH", "MISMATCH", "UNSUPPORTED_CROP", "NOT_DETERMINED"]
Share = Field(None, ge=0.0, le=1.0, strict=True, allow_inf_nan=False)
SUPPORTED_CROPS = ("cotton", "groundnut")


class CropIdentityRecord(BaseModel):
    """One evaluation. It holds no photo, file name, person, farm or place."""

    model_config = ConfigDict(frozen=True, extra="forbid", protected_namespaces=())

    authoritative: Literal[False] = False  # V1 decides, never this record
    selected_crop: Optional[str] = Field(None, max_length=40)
    shadow_status: ShadowStatus
    # The answer without the photo quality step: also known for a poor photo, but then not used.
    shadow_model_answer: Optional[Answer] = None
    shadow_confidence: Optional[float] = Share
    shadow_margin: Optional[float] = Share
    quality_warnings: Tuple[str, ...] = ()
    v1_prediction_reference: Optional[str] = None
    v1_prediction_status: Optional[str] = None
    v1_predicted_class: Optional[str] = None
    v1_confidence: Optional[float] = Share
    shadow_model_version: str
    preprocessing_version: str
    duration_ms: float = Field(..., ge=0.0, allow_inf_nan=False)
    evaluation_timestamp: AwareDatetime
    error: Optional[str] = None  # the kind of failure, never its text

    @computed_field
    @property
    def shadow_predicted_crop(self) -> Optional[Literal["cotton", "groundnut"]]:
        return {"COTTON": "cotton", "GROUNDNUT": "groundnut"}.get(self.shadow_status)

    @computed_field
    @property
    def crop_match(self) -> CropMatch:
        if self.selected_crop not in SUPPORTED_CROPS:
            return "NOT_DETERMINED"
        if self.shadow_predicted_crop is not None:
            return "MATCH" if self.shadow_predicted_crop == self.selected_crop else "MISMATCH"
        return "UNSUPPORTED_CROP" if self.shadow_status == "OTHER_CROP" else "NOT_DETERMINED"
