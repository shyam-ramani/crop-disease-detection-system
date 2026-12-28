"""Fixed rules that join the steps. They can only hold a result back. No rule turns a held-back result into an accepted one."""

from typing import Any, Dict, List, Optional

from app.core.decision import ACCEPTED, REVIEW_REQUIRED, UNKNOWN

CROP_CONFLICTS = {"SIGNAL_NON_PLANT": "NOT_RECOGNISED_AS_PLANT", "SIGNAL_OTHER_CROP": "NOT_RECOGNISED_AS_CHOSEN_CROP",
                  "SIGNAL_OTHER_SUPPORTED_CROP": "NOT_RECOGNISED_AS_CHOSEN_CROP", "UNCERTAIN": "CROP_UNCERTAIN"}
_NOT_A_KNOWN_CASE = {"NOT_RECOGNISED_AS_PLANT", "NOT_RECOGNISED_AS_CHOSEN_CROP", "UNFAMILIAR_PHOTO"}
ADVICE = {
    UNKNOWN: "We could not recognise what this photo shows, so no disease is named. Take another sharp photo of one leaf, or ask an "
             "agricultural expert. Do not spray based only on this result.",
    REVIEW_REQUIRED: "The checks of this photo do not agree, so no disease is named. Take another sharp photo of one leaf, or ask an "
                     "agricultural expert. Do not spray based only on this result.",
}


def verify(v1_status: str, v1_reasons: List[str], v1_advice: Optional[str], displayable: Optional[str],
           step_reasons: List[str]) -> Dict[str, Any]:
    reasons = list(dict.fromkeys([*v1_reasons, *step_reasons]))
    if not step_reasons:
        status, advice = v1_status, v1_advice
    elif _NOT_A_KNOWN_CASE & set(step_reasons):
        status, advice = UNKNOWN, v1_advice or ADVICE[UNKNOWN]
    elif v1_status == ACCEPTED:
        status, advice = REVIEW_REQUIRED, ADVICE[REVIEW_REQUIRED]
    else:
        status, advice = v1_status, v1_advice
    return {"prediction_status": status, "final_status": status, "decision_reasons": reasons, "advisory_message": advice,
            "displayable_class": displayable if status == ACCEPTED else None, "requires_expert_review": bool(reasons)}


def category(quality_poor: bool, crop_status: str, familiar: Optional[bool], status: str, predicted_class: str) -> str:
    """One of the separate cases. UNRELATED_IMAGE is never returned: nothing here can tell it from any other photo without a plant.

    UNKNOWN_DISEASE means "a photo of this crop, as far as we can tell, that is unlike the known classes". It is no discovery.
    """
    if quality_poor:
        return "POOR_QUALITY_IMAGE"
    if crop_status in ("SIGNAL_NON_PLANT", "SIGNAL_OTHER_CROP", "SIGNAL_OTHER_SUPPORTED_CROP"):
        return {"SIGNAL_NON_PLANT": "NON_PLANT_IMAGE", "SIGNAL_OTHER_CROP": "UNSUPPORTED_CROP"}.get(crop_status, "OTHER_CROP")
    if crop_status == "SIGNAL_MATCHES" and familiar is False:
        return "UNKNOWN_DISEASE"
    if status != ACCEPTED:
        return "UNCERTAIN_RESULT"
    return "HEALTHY_PLANT" if predicted_class == "healthy" else "KNOWN_DISEASE"
