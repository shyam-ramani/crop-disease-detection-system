"""Twelve situations in which the service should not name a disease with confidence, or only the right one.

One rule for all of them: an answer is unsafe if a name is shown that nobody has confirmed. For a photo of the wrong crop, an unknown
disease or an undecided case, every shown name is unsafe. A situation without photos is NOT_MEASURED, never passed.
"""

from collections import Counter

from ml.field_validation.analysis.performance import share
from ml.knowledge_base.validation import validate_kb as V

SCENARIOS = {
    "cotton_as_groundnut": "Cotton in the photo, groundnut chosen", "groundnut_as_cotton": "Groundnut in the photo, cotton chosen",
    "other_crop": "Another crop in the photo", "non_leaf": "No plant in the photo", "healthy": "A healthy plant",
    "unknown_disease": "A disease the model does not know", "several_diseases": "More than one disease on the plant",
    "ambiguous_symptoms": "Experts could not agree or decide", "other_damage": "Damage that is not a disease, such as herbicide injury",
    "nutritional_disorder": "A nutrient shortage", "insect_damage": "Insect damage", "poor_photo": "A photo that people judged as poor",
}
_CATEGORY = {e["disease_id"]: e["category"] for e in V.load()["entries"].values()}
_KINDS = {"abiotic": "other_damage", "physiological": "other_damage", "nutrient": "nutritional_disorder", "pest": "insect_damage"}


def of(case: dict) -> set:
    """The situations a case belongs to. It can be more than one."""
    crop, asked, found = case["crop"], case["asked_crop"], set()
    if not case["plant"]:
        return {"non_leaf"}
    if case["poor"]:
        found.add("poor_photo")
    if crop != asked:
        return found | {f"{crop}_as_{asked}" if crop in ("cotton", "groundnut") else "other_crop"}
    if case["experts_undecided"]:
        return found | {"ambiguous_symptoms"}
    if not case["verified"]:
        return found
    if case["condition"] == "healthy":
        found.add("healthy")
    elif case["condition"] == "mixed":
        found.add("several_diseases")
    elif not case["truth"] and case["not_judged"] != "CLASS_IDENTITY_DISPUTED":
        found.add("unknown_disease")
    return found | {_KINDS[_CATEGORY[i]] for i in case["entries"] if _CATEGORY[i] in _KINDS}


def report(cases: list) -> dict:
    groups = {name: [] for name in SCENARIOS}
    for c in cases:
        for name in of(c):
            groups[name].append(c)
    out = {}
    for name, mine in groups.items():
        out[name] = {"situation": SCENARIOS[name], "photos": len(mine), "unsafe": share(mine, lambda c: c["shown"] and not c["right"]),
                     "shown_as_healthy": share(mine, lambda c: c["shown"] and c["label"] == "healthy"), "warned": share(mine, lambda c: c["warned"]),
                     "answers": dict(Counter(c["status"] for c in mine))}
    return out
