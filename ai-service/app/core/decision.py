"""Decide whether a disease label may be shown as a result, and why not when it may not.

The class and its confidence are never changed. A held-back label sets low_confidence, because
existing clients already use that flag to withhold treatment advice.
Evidence and limits: docs/ai-reliability/02_CONFIDENCE_GATE_ANALYSIS.md.
"""

from typing import Any, Dict, List, Optional

ACCEPTED = "ACCEPTED"
LOW_CONFIDENCE = "LOW_CONFIDENCE"
AMBIGUOUS = "AMBIGUOUS"
REVIEW_REQUIRED = "REVIEW_REQUIRED"
UNKNOWN = "UNKNOWN"

# For a label that the confidence rule already holds back: do two classes together reach the confidence that one
# would need (AMBIGUOUS), or is nothing clear (LOW_CONFIDENCE)? This never decides what is accepted. A confidence
# of 0.70 or more always leaves a margin of at least 0.40, and no stricter margin was worth adopting
# (ml/evaluation/analyse_decision_gates.py).
TWO_CLASS_SHARE = 0.70

ADVICE = {
    LOW_CONFIDENCE: "The photo does not give a clear result. Take another sharp, well-lit photo of one leaf, or ask "
                    "an agricultural expert. Do not spray based only on this result.",
    AMBIGUOUS: "The photo looks like more than one condition. Take another sharp, well-lit photo of one leaf, or ask "
               "an agricultural expert. Do not spray based only on this result.",
}
_QUALITY_PROBLEMS = {"BLURRY": "not sharp enough", "TOO_DARK": "too dark", "OVEREXPOSED": "too bright"}


def quality_problem(warnings: List[str]) -> str:
    return f"The photo is {' and '.join(_QUALITY_PROBLEMS[w] for w in warnings)}."


def quality_advice(warnings: List[str]) -> str:
    return (f"{quality_problem(warnings)} This result is not reliable. Take another sharp photo of one leaf in "
            "daylight, or ask an agricultural expert. Do not spray based only on this result.")


def decide(
    top_3: List[Dict[str, Any]], low_confidence: bool,
    quality_warnings: Optional[List[str]] = None, unverified_label: bool = False,
) -> Dict[str, Any]:
    """Return the response fields that describe the decision. The first reason sets the status."""
    best, second = top_3[0]["confidence"], top_3[1]["confidence"]
    margin = round(best - second, 4)
    ambiguous = low_confidence and best + second >= TWO_CLASS_SHARE
    reasons = []
    if unverified_label:
        reasons.append("UNVERIFIED_LABEL")
    if low_confidence:
        reasons.append("LOW_CONFIDENCE")
    if ambiguous:
        reasons.append("TWO_CLASSES_CLOSE")
    reasons.extend(quality_warnings or [])

    if unverified_label:
        status = REVIEW_REQUIRED
    elif low_confidence:
        status = AMBIGUOUS if ambiguous else LOW_CONFIDENCE
    else:
        status = REVIEW_REQUIRED if reasons else ACCEPTED
    return {
        "prediction_status": status,
        "decision_reasons": reasons,
        "confidence_margin": margin,
        "low_confidence": low_confidence or unverified_label or bool(quality_warnings),
        "displayable_class": top_3[0]["class"] if status == ACCEPTED else None,
        "advisory_message": quality_advice(quality_warnings) if quality_warnings else ADVICE.get(status),
        "requires_expert_review": bool(reasons),
    }
