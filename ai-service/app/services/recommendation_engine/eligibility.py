"""Decides whether advice may be given at all. Every check must pass, and anything unknown counts as a failure."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.core.decision import ACCEPTED, AMBIGUOUS, LOW_CONFIDENCE, REVIEW_REQUIRED, UNKNOWN
from app.core.label_safety import diagnosis_status
from app.services.claims import KNOWN_IN_GUJARAT
from app.services.knowledge import KnowledgeBase, display_blockers
from app.services.recommendation_engine import messages

_CONTENT_GAPS = {"cause", "symptoms", "early_signs", "development_or_spread", "conditions", "crop_stage", "prevention", "management"}


@dataclass
class Decision:
    status: str
    message: str
    reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    entry: Optional[Dict[str, Any]] = None  # set only when the entry passed every check

    @property
    def eligible(self) -> bool:
        return self.entry is not None


def _prediction_problem(status: Optional[str], gate: Optional[str], low_confidence: Optional[bool]) -> Optional[Decision]:
    if gate == "INTERNAL_ERROR":
        return Decision("NOT_ELIGIBLE", messages.FAILED, ["PREDICTION_FAILED"])
    if gate not in (None, ACCEPTED):
        return Decision("NOT_ELIGIBLE", messages.RETAKE, ["PHOTO_REJECTED"])
    if status is None:
        return Decision("NOT_ELIGIBLE", messages.FAILED, ["PREDICTION_STATUS_MISSING"])
    if status == UNKNOWN:
        return Decision("NOT_ELIGIBLE", messages.RETAKE, ["PHOTO_NOT_RECOGNISED"])
    if status in (LOW_CONFIDENCE, AMBIGUOUS, REVIEW_REQUIRED):
        return Decision("REVIEW_REQUIRED", messages.UNCERTAIN, [f"PREDICTION_{status}"])
    if status != ACCEPTED:
        return Decision("NOT_ELIGIBLE", messages.FAILED, ["PREDICTION_STATUS_UNKNOWN"])
    if low_confidence:
        return Decision("REVIEW_REQUIRED", messages.UNCERTAIN, ["PREDICTION_LOW_CONFIDENCE"])
    return None


def entry_blockers(entry: Dict[str, Any]) -> List[str]:
    """Why this entry may not support advice. The first codes are the knowledge base's own display rule."""
    blockers = display_blockers(entry)
    if entry["image_classification"]["status"] == "existing_label_disputed":
        blockers.append("LABEL_DISPUTED")
    if _CONTENT_GAPS & {g["topic"] for g in entry["gaps"]}:
        blockers.append("KNOWLEDGE_INCOMPLETE")
    if entry["geographic_evidence"]["gujarat"] not in KNOWN_IN_GUJARAT:
        blockers.append("GUJARAT_NOT_ESTABLISHED")
    if any(p.get("review_reason") == "conflicting_sources" for p in entry["regional_guidance"]["points"]):
        blockers.append("GUJARAT_EVIDENCE_CONFLICTS")
    if entry["diagnosis"]["confirmation"] == "laboratory_required":
        blockers.append("LABORATORY_CONFIRMATION_REQUIRED")
    return blockers


def _class_warnings(kind: str, entries: List[Dict[str, Any]], disputed: bool) -> List[str]:
    if disputed:
        return ["LABEL_DISPUTED"]
    found = {"broad_class": ["NUTRIENT_NOT_KNOWN"], "combined_class": ["TWO_DISEASES_POSSIBLE"]}.get(kind, [])
    if kind == "mapped":
        for entry in entries:
            if "LABEL_IDENTITY_UNCONFIRMED" in entry["diagnosis"]["labels"]:
                found.append("LABEL_UNCONFIRMED")
            if entry["geographic_evidence"]["gujarat"] not in KNOWN_IN_GUJARAT:
                found.append("GUJARAT_NOT_ESTABLISHED")
            if entry["diagnosis"]["confirmation"] == "laboratory_required":
                found.append("LABORATORY_TEST_NEEDED")
    return found


def check(kb: KnowledgeBase, crop: str, predicted_class: Optional[str], prediction_status: Optional[str],
          gate_status: Optional[str] = None, low_confidence: Optional[bool] = None, state: Optional[str] = None) -> Decision:
    """Prediction first, then the class, then the knowledge entry. A later check never repairs an earlier failure."""
    problem = _prediction_problem(prediction_status, gate_status, low_confidence)
    if problem and problem.status == "NOT_ELIGIBLE":
        return problem

    mapping = kb.index["model_class_map"].get(crop, {}).get(predicted_class)
    if mapping is None:
        return problem or Decision("NOT_ELIGIBLE", messages.UNKNOWN_CLASS, ["UNKNOWN_CLASS"])
    kind = mapping["status"]
    if kind == "healthy_class":
        return problem or Decision("NOT_ELIGIBLE", messages.HEALTHY, ["HEALTHY_CLASS"], ["CROP_NOT_CHECKED"])

    disputed = kind == "label_disputed" or diagnosis_status(crop, predicted_class) is not None
    entries = [kb.entries[i] for i in mapping["disease_ids"] if i in kb.entries]
    warnings = ["NOT_A_DIAGNOSIS", "CROP_NOT_CHECKED", *_class_warnings(kind, entries, disputed)]
    if disputed:
        return Decision("REVIEW_REQUIRED", messages.LABEL_DISPUTED, [*(problem.reasons if problem else []), "LABEL_DISPUTED"], warnings)
    if problem:
        problem.warnings = warnings
        return problem
    if kind == "broad_class":
        return Decision("REVIEW_REQUIRED", messages.NO_GUIDANCE, ["CAUSE_NOT_ESTABLISHED"], warnings)
    if kind == "combined_class":
        return Decision("REVIEW_REQUIRED", messages.NO_GUIDANCE, ["MORE_THAN_ONE_DISEASE"], warnings)
    if kind != "mapped" or len(mapping["disease_ids"]) != 1 or len(entries) != 1:
        return Decision("NOT_ELIGIBLE", messages.UNKNOWN_CLASS, ["KNOWLEDGE_ENTRY_MISSING"], warnings)

    entry = entries[0]
    blockers = entry_blockers(entry)
    if entry["crop"] != crop:
        blockers.append("WRONG_CROP")
    if "LABEL_IDENTITY_UNCONFIRMED" in blockers:
        return Decision("REVIEW_REQUIRED", messages.NO_GUIDANCE, blockers, warnings)
    state = (state or "").strip()
    other_state = state and state.casefold() != kb.index["region"].split(",")[0].casefold()
    if other_state:
        return Decision("NO_APPROVED_GUIDANCE", messages.OTHER_STATE, [*blockers, "STATE_NOT_COVERED"], warnings)
    if not state:
        warnings.append("STATE_NOT_GIVEN")
    if blockers:
        return Decision("NO_APPROVED_GUIDANCE", messages.NO_GUIDANCE, blockers, warnings)
    return Decision("AVAILABLE", messages.AVAILABLE, [], warnings, entry)
