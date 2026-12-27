"""Are test photos independent of the photos a model learned from, and may somebody speak of new farms?"""

import csv
from collections import defaultdict

from ml.pipeline.common import CROPS, ROOT, PipelineError

GROUPS = ("plant_id", "visit_id", "farm_id", "farm_group")
_LEARNED = {"V1": ROOT / "ml" / "datasets" / "processed", "V2": ROOT / "ml" / "experiments" / "e1" / "data"}


def shared_groups(rows: list, columns=GROUPS) -> dict:
    """Plants, visits or farms that stand in more than one part. Every one of them makes a test easier than the field."""
    out = {}
    for column in columns:
        parts = defaultdict(set)
        for r in rows:
            parts[r[column]].add(r["part"])
        out[column] = sorted(value for value, found in parts.items() if value and len(found) > 1)
    return out


def training_farms(model: str, crop: str):
    """The farms behind V1 or V2, or None if their photo list does not record farms."""
    if model not in _LEARNED or crop not in CROPS:
        raise PipelineError("unknown_baseline", "Known models are V1 and V2, for cotton and groundnut.")
    with open(_LEARNED[model] / crop / "metadata.csv", encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        return {r["farm_id"] for r in rows} if "farm_id" in rows.fieldnames else None


def new_farm_claim(learned, tested: set) -> dict:
    """May a result be called a result on new farms? Only if both lists of farms are known and nothing is in both."""
    if not tested:
        return {"allowed": False, "reason": "NO_TEST_FARMS"}
    if learned is None or "" in learned:
        return {"allowed": False, "reason": "TRAINING_FARMS_NOT_RECORDED"}
    both = sorted(learned & tested)
    return {"allowed": False, "reason": "FARMS_IN_BOTH", "farms": both} if both else {"allowed": True, "reason": ""}
