"""What would have to be proven before a product could ever be named. Today nothing passes, because no release is approved.

The orchestrator never offers a product. This file states the rule in a form that can be tested.
"""

from dataclasses import dataclass
from datetime import date
from typing import List, Optional

from app.services.knowledge import LABEL_MAX_AGE_DAYS

RELEASE_APPROVED = False  # changed only by a decision of the project lead together with an agriculture expert
_OFFICIAL_REGISTER = "CIB_AND_RC"  # Central Insecticides Board and Registration Committee


@dataclass(frozen=True)
class ChemicalRecord:
    crop: str
    disease_id: str
    product: Optional[str] = None
    active_ingredient: Optional[str] = None
    label_directions: Optional[str] = None
    label_dose: Optional[str] = None
    registration_status: Optional[str] = None
    method: Optional[str] = None
    precautions: Optional[str] = None
    pre_harvest_interval_days: Optional[int] = None
    region: Optional[str] = None
    register: Optional[str] = None
    checked_on: Optional[date] = None
    expert_reviewer: Optional[str] = None


_REQUIRED = ("product", "active_ingredient", "label_directions", "label_dose", "registration_status", "method", "precautions",
             "pre_harvest_interval_days", "region")


def blockers(record: ChemicalRecord, crop: str, disease_id: str, dose: Optional[str], today: date) -> List[str]:
    """Every reason why this product and dose may not be named. A dose is compared, never worked out."""
    found = [f"MISSING_{name.upper()}" for name in _REQUIRED if getattr(record, name) in (None, "")]
    if record.crop != crop:
        found.append("OTHER_CROP")
    if record.disease_id != disease_id:
        found.append("OTHER_DISEASE")
    if record.register != _OFFICIAL_REGISTER:
        found.append("NOT_FROM_OFFICIAL_REGISTER")
    if record.registration_status != "registered_crop_and_disease":
        found.append("NOT_REGISTERED_FOR_THIS_USE")
    if record.region != "Gujarat":
        found.append("REGION_NOT_CONFIRMED")
    if record.checked_on is None or not 0 <= (today - record.checked_on).days <= LABEL_MAX_AGE_DAYS:
        found.append("LABEL_CHECK_OUT_OF_DATE")
    if dose is None or dose != record.label_dose:
        found.append("DOSE_IS_NOT_THE_LABEL_DOSE")
    if not record.expert_reviewer:
        found.append("NO_EXPERT_APPROVAL")
    if not RELEASE_APPROVED:
        found.append("RELEASE_NOT_APPROVED")
    return found
