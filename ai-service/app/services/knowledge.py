"""Read-only access to the disease knowledge base in ml/knowledge_base.

Separate from prediction: nothing here runs a model or changes a prediction.
"""

import copy
import json
import os
from datetime import date
from typing import Any, Dict, List, Optional

from app.core.label_safety import UNCERTAIN_SYMPTOMS, diagnosis_status

CROPS = ("cotton", "groundnut")
CONFIDENCE_MIN = 0.70  # same limit as the V1 low-confidence flag
LABEL_MAX_AGE_DAYS = 365  # a product label checked longer ago than this is treated as out of date
NOT_FOR_FARMERS = "NOT_APPROVED_FOR_FARMER_DISPLAY"
_SYMPTOM_FIELDS = ("early_symptoms", "advanced_symptoms", "disease_development", "favourable_conditions", "lookalikes", "diagnosis")

LOW_CONFIDENCE = "The photo result is not certain. Take a clearer photo or ask a local agriculture expert before treating the crop."
NOT_REVIEWED = "Chemical advice is not shown because an agriculture expert has not approved it. Ask your local agriculture office."
GENERAL_ADVICE = ("General information only. No agriculture expert has approved it. "
                  "Ask a local expert before using any product, including neem or biological products.")
FARMER_HELD_BACK = ("An agriculture expert has not approved this information yet, so it is not shown. "
                    "A photo result is only a possible match. Ask your local agriculture office before treating the crop.")
FARMER_PHOTO_NOTE = "A photo result is only a possible match. Check the signs below, and ask a local agriculture expert before treating the crop."
NO_CHEMICAL = "No chemical advice applies to this problem, or none has been found."


def _read(*parts: str) -> Any:
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return json.load(f)


def expert_approved(entry: Dict[str, Any]) -> bool:
    """Approval needs a named reviewer and a date, not only the word."""
    review = entry["expert_review"]
    return review["status"] == "approved" and bool(review["reviewer"]) and bool(review["reviewed_on"])


def _label_is_current(option: Dict[str, Any]) -> bool:
    try:
        age = (date.today() - date.fromisoformat(option["label_checked_on"])).days
    except (KeyError, TypeError, ValueError):
        return False
    return 0 <= age <= LABEL_MAX_AGE_DAYS


def display_blockers(entry: Dict[str, Any]) -> List[str]:
    """Why a farmer may not see this entry yet. Same codes as ml/knowledge_base/validation/validate_kb.py."""
    blockers = []
    if not expert_approved(entry) or entry["review_status"] != "EXPERT_APPROVED":
        blockers.append("NO_EXPERT_APPROVAL")
    if "LABEL_IDENTITY_UNCONFIRMED" in entry["diagnosis"]["labels"]:
        blockers.append("LABEL_IDENTITY_UNCONFIRMED")
    return blockers


class KnowledgeBase:
    """Loads every entry once. Raises OSError, ValueError or KeyError if the files are damaged."""

    def __init__(self, kb_dir: str) -> None:
        self.index = _read(kb_dir, "index.json")
        register = _read(kb_dir, "sources", "sources.json")
        if register["kb_version"] != self.index["kb_version"]:
            raise ValueError("knowledge base files have different versions")
        self.sources = {s["source_id"]: s for s in register["sources"] if s["used"]}
        self.entries: Dict[str, Dict[str, Any]] = {}
        for crop in CROPS:
            for disease_id in self.index["entries"][crop]:
                entry = _read(kb_dir, crop, f"{disease_id.lower()}.json")
                if entry["disease_id"] != disease_id or entry["crop"] != crop:
                    raise ValueError(f"knowledge base entry {disease_id} does not match the index")
                display_blockers(entry), entry["geographic_evidence"]  # KeyError now, not on a request, if the files are too old
                self.entries[disease_id] = entry
        if any(r not in self.sources for e in self.entries.values() for r in e["references"]):
            raise ValueError("knowledge base entry uses an unknown source")

    def _meta(self) -> Dict[str, Any]:
        return {"kb_version": self.index["kb_version"], "expert_review_status": self.index["expert_review_status"]}

    @staticmethod
    def _summary(entry: Dict[str, Any]) -> Dict[str, Any]:
        keys = ("disease_id", "crop", "display_name", "scientific_name", "category", "classification_decision",
                "evidence_level", "review_status", "last_reviewed", "image_classification")
        return {**{k: entry[k] for k in keys}, "expert_review_status": entry["expert_review"]["status"],
                "regional_relevance": entry["regional_guidance"]["relevance"], "geographic_evidence": entry["geographic_evidence"],
                "diagnosis_labels": entry["diagnosis"]["labels"], "farmer_display_blockers": display_blockers(entry)}

    def overview(self) -> Dict[str, Any]:
        return {**self._meta(), "schema_version": self.index["schema_version"], "released": self.index["released"],
                "region": self.index["region"], "entry_counts": {c: len(self.index["entries"][c]) for c in CROPS}}

    def list_crop(self, crop: str) -> Dict[str, Any]:
        return {**self._meta(), "crop": crop,
                "diseases": [self._summary(self.entries[i]) for i in self.index["entries"][crop]]}

    def treatment(self, entry: Dict[str, Any], confidence: Optional[float]) -> Dict[str, Any]:
        """Non-chemical steps, plus a chemical only when it is approved and the photo result is confident.

        A disease whose model label is disputed never gets a chemical, even after approval.
        """
        disputed = entry["image_classification"]["status"] == "existing_label_disputed"
        management = copy.deepcopy(entry["management"])
        options = [o for o in management["chemical"]["options"]
                   if not disputed and o["show_to_farmer"] is True and o["registration_status"] == "registered_crop_and_disease"
                   and expert_approved(entry) and _label_is_current(o)]
        certain = confidence is not None and confidence >= CONFIDENCE_MIN
        if disputed:
            message = UNCERTAIN_SYMPTOMS
        elif not certain:
            message = LOW_CONFIDENCE
        elif options:
            message = None
        else:
            message = NOT_REVIEWED if management["chemical"]["options"] else NO_CHEMICAL
        shown = options if certain else []
        management["chemical"] = {"status": management["chemical"]["status"], "options": shown, "message": message,
                                  "farmer_display": "APPROVED" if shown else NOT_FOR_FARMERS}
        management["safety_notice"] = None if expert_approved(entry) else GENERAL_ADVICE
        return management

    @staticmethod
    def farmer_view(entry: Dict[str, Any]) -> Dict[str, Any]:
        """The only view meant to be shown as it is. Everything is held back until an expert has approved the entry.

        It never holds a chemical, biological or neem product, an internal note, or a point that still has an open question.
        """
        blockers = display_blockers(entry)
        body: Dict[str, Any] = {"display_name": entry["display_name"], "eligible": not blockers, "status": "APPROVED" if not blockers else NOT_FOR_FARMERS,
                                "blockers": blockers, "message": FARMER_HELD_BACK if blockers else FARMER_PHOTO_NOTE, "content": None}
        if not blockers:
            def text(points: List[Dict[str, Any]]) -> List[str]:
                return [p["text"] for p in points if "review_note" not in p]
            body["content"] = {
                "signs": [t for part in entry["symptoms"].values() for t in text(part["points"])],
                "early_signs": text(entry["early_symptoms"]["points"]),
                "check_first": text(entry["diagnosis"]["extra_checks"]),
                "similar_problems": text([x["how_to_tell"] for x in entry["lookalikes"]]),
                "prevention": text(entry["prevention"]["points"]),
                "field_care": text(entry["management"]["cultural"]["points"])}
        return body

    def detail(self, disease_id: str, confidence: Optional[float] = None) -> Optional[Dict[str, Any]]:
        entry = self.entries.get(disease_id)
        if entry is None:
            return None
        return {**self._meta(), "disease": {**entry, "management": self.treatment(entry, confidence)}}

    def section(self, disease_id: str, name: str, confidence: Optional[float] = None) -> Optional[Dict[str, Any]]:
        entry = self.entries.get(disease_id)
        if entry is None:
            return None
        if name == "symptoms":
            body: Any = {"by_part": entry["symptoms"], **{k: entry[k] for k in _SYMPTOM_FIELDS}}
        elif name == "prevention":
            body = entry["prevention"]
        elif name == "treatment":
            body = self.treatment(entry, confidence)
        elif name == "farmer":
            body = self.farmer_view(entry)
        else:
            body = [self.sources[r] for r in entry["references"]]
        return {**self._meta(), "disease_id": disease_id, name: body}

    def model_class(self, crop: str, class_name: str) -> Optional[Dict[str, Any]]:
        """Which entries a predicted class refers to. One class can match several entries, or none."""
        mapping = self.index["model_class_map"][crop].get(class_name)
        if mapping is None:
            return None
        status = diagnosis_status(crop, class_name) or mapping.get("diagnosis_status")
        return {**self._meta(), "crop": crop, "class_name": class_name, "mapping_status": mapping["status"],
                "note": mapping["note"], "diagnosis_status": status,
                "advisory_message": UNCERTAIN_SYMPTOMS if status else None, "diseases": [self._summary(self.entries[i]) for i in mapping["disease_ids"]]}
