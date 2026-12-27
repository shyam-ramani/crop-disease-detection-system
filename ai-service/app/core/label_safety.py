"""Model classes whose label is not trusted enough to be shown as a diagnosis.

Kept in code, not only in the knowledge base, so the warning still works if those files are missing.
The reasons are in docs/agricultural-intelligence/10_ROSETTE_LABEL_SAFETY.md.
"""

from typing import Any, Dict, Optional

EXPERT_VERIFICATION_REQUIRED = "EXPERT_VERIFICATION_REQUIRED"
UNCERTAIN_SYMPTOMS = (
    "Possible viral symptoms detected. This result is not a confirmed diagnosis for your region. "
    "Do not spray based only on this result. Please consult a qualified agricultural expert."
)
# Remove an entry only after a plant virologist has confirmed the training label.
_UNVERIFIED = {("groundnut", "rosette_virus")}


def diagnosis_status(crop: str, class_name: str) -> Optional[str]:
    return EXPERT_VERIFICATION_REQUIRED if (crop, class_name) in _UNVERIFIED else None


def safety_fields(crop: str, class_name: str) -> Dict[str, Any]:
    """Response fields to override for an unverified class. Empty for every other class.

    low_confidence is set because existing clients already use it to hold back advice.
    """
    status = diagnosis_status(crop, class_name)
    if status is None:
        return {}
    return {"low_confidence": True, "diagnosis_status": status,
            "advisory_message": UNCERTAIN_SYMPTOMS, "confidence_note": UNCERTAIN_SYMPTOMS}
