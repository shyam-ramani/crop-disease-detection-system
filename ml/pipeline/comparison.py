"""Compare a candidate with V1 and V2, one at a time, and check the agreed limits (gates).

A comparison counts only on photos that the older model never learned from. The program reports; it never picks a model.
"""

import csv
from collections import Counter

import numpy as np

from ml.pipeline import evaluation, preprocessing
from ml.pipeline.common import ROOT, SERVICE_REGISTRY, V1_DIR, V2_DIR, PipelineError, check_keys, read_json, sha256_file, show_path

COMPATIBLE, SUBSET, INCOMPATIBLE = "COMPATIBLE", "SUBSET_ONLY", "INCOMPATIBLE"
_V2_CONFIG = {"cotton": "cotton_e3a_config.json", "groundnut": "groundnut_e4_config.json"}


def baseline(name: str, crop: str) -> dict:
    """What is on record about V1 or V2. For V2 this is the disease classifier alone, without the crop, blur and unknown-photo checks."""
    if name == "V1":
        entry = read_json(SERVICE_REGISTRY)["models"][crop]
        checkpoint, digest, photos = V1_DIR / entry["checkpoint"], entry["checkpoint_sha256"], ROOT / "ml/datasets/processed" / crop / "metadata.csv"
        version = entry["model_version"]
    elif name == "V2":
        entry = read_json(V2_DIR / "configs" / _V2_CONFIG[crop])
        checkpoint, digest = V2_DIR / entry["checkpoint_relpath"].replace("\\", "/"), entry["checkpoint_sha256"]
        photos, version = ROOT / "ml/experiments/e1/data" / crop / "metadata.csv", entry["experiment"]
    else:
        raise PipelineError("unknown_baseline", "Baselines are 'V1' and 'V2'.")
    p = entry["preprocessing"]
    prep = dict(preprocessing.SQUASH) if p is None else {"method": "center_crop", "resize_short_side": p["resize_short_side"], "crop_size": p["crop_size"]}
    return {"name": name, "model_version": version, "architecture": entry["arch"], "checkpoint": checkpoint, "checkpoint_sha256": digest,
            "class_names": entry["class_names"], "temperature": entry["temperature"], "preprocessing": prep, "learned_photos": photos}


def learned_checksums(path) -> set:
    """Checksums of the original photos in a model's training and tuning lists."""
    if not path.is_file():
        raise PipelineError("baseline_history_missing", f"{show_path(path)} is missing, so a fair comparison cannot be shown.")
    with open(path, encoding="utf-8", newline="") as f:
        return {r["sha256"] for r in csv.DictReader(f) if r["split"] != "test"}


def compatibility(classes: list, test_rows: list, base_classes: list, learned: set) -> dict:
    """May these two models be compared on these test photos?"""
    if list(classes) != list(base_classes):
        return {"status": INCOMPATIBLE, "reason": "The class lists differ.", "clean": []}
    clean = [i for i, r in enumerate(test_rows) if r["sha256"] not in learned]
    seen = len(test_rows) - len(clean)
    if not seen:
        return {"status": COMPATIBLE, "reason": "The baseline learned from none of the test photos (checked by exact checksum).", "clean": clean}
    missing = sorted({r["class_name"] for r in test_rows} - {test_rows[i]["class_name"] for i in clean})
    if missing:
        return {"status": INCOMPATIBLE, "reason": f"The baseline learned from {seen} of {len(test_rows)} test photos. No fair photo is left for {missing}.", "clean": []}
    return {"status": SUBSET, "reason": f"The baseline learned from {seen} of {len(test_rows)} test photos. Only the other {len(clean)} are compared. "
                                        "This is information, not a basis for a gate.", "clean": clean}


def _short(logits, y, classes, temperature, cfg, groups):
    result = evaluation.classification(logits, y, classes, cfg, groups)
    return {**{k: v for k, v in result.items() if k != "confusion_matrix"}, "calibration": evaluation.confidence_measures(logits, y, temperature, cfg)}


def compare(name: str, crop: str, candidate: dict, test_rows: list, roots: dict, cfg: dict, device="cpu") -> dict:
    """`candidate` holds class_names, logits for all test photos, temperature and cost."""
    b = baseline(name, crop)
    out = {"baseline": name, "model_version": b["model_version"], "architecture": b["architecture"], "checkpoint_sha256": b["checkpoint_sha256"],
           "part_measured": "disease classifier only" if name == "V2" else "complete model", "automatic_selection": False}
    fit = compatibility(candidate["class_names"], test_rows, b["class_names"], learned_checksums(b["learned_photos"]))
    out.update(comparison=fit["status"], reason=fit["reason"], images=len(fit["clean"]))
    if fit["status"] == INCOMPATIBLE:
        return out
    if sha256_file(b["checkpoint"]) != b["checkpoint_sha256"]:
        raise PipelineError("baseline_changed", f"The {name} checkpoint does not match its record.")
    rows = [test_rows[i] for i in fit["clean"]]
    y, groups = [b["class_names"].index(r["class_name"]) for r in rows], [r["group_id"] for r in rows]
    model, classes, _ = evaluation.load_model(b["checkpoint"], device)
    if classes != b["class_names"]:
        raise PipelineError("baseline_changed", f"The {name} checkpoint has another class list.")
    logits = evaluation.logits_for(model, rows, roots, classes, b["preprocessing"], device=device)
    ours = candidate["logits"][fit["clean"]]
    out["classes_in_test"] = dict(sorted(Counter(r["class_name"] for r in rows).items()))
    out["baseline_result"] = {**_short(logits, y, classes, b["temperature"], cfg, groups), "cost": evaluation.cost(model, b["preprocessing"], b["checkpoint"])}
    out["candidate_result"] = {**_short(ours, y, classes, candidate["temperature"], cfg, groups), "cost": candidate["cost"]}
    right_a, right_b = ours.argmax(1) == np.array(y), logits.argmax(1) == np.array(y)
    out["same_photos"] = {"both_right": int((right_a & right_b).sum()), "only_candidate_right": int((right_a & ~right_b).sum()),
                          "only_baseline_right": int((~right_a & right_b).sum()), "both_wrong": int((~right_a & ~right_b).sum())}
    out["macro_f1_difference"] = round(out["candidate_result"]["macro_f1"] - out["baseline_result"]["macro_f1"], 4)
    out["limits"] = "Research photos, not Gujarat fields. Near copies of a baseline's training photos are not searched here."
    return out


# ---- Gates. Nobody has agreed on limits yet, so every threshold in the shipped file is empty.

def check_gates(data: dict) -> list:
    gates = check_keys(data, {"gates"}, {"note"}, "gates file")["gates"]
    ids = set()
    for g in gates:
        check_keys(g, {"id", "metric", "rule", "threshold", "agreed_by", "agreed_on"}, {"why"}, "gate")
        if g["rule"] not in ("at_least", "at_most") or g["id"] in ids or not (g["threshold"] is None or type(g["threshold"]) in (int, float)):
            raise PipelineError("invalid_config", f"Gate '{g['id']}' is not valid.")
        ids.add(g["id"])
    if not gates:
        raise PipelineError("invalid_config", "The gates file is empty. A model without any limit cannot be approved.")
    return gates


def evaluate_gates(gates: list, results: dict) -> list:
    """PASS or FAIL only with an agreed limit and a fair measurement. Everything else blocks approval."""
    out = []
    for g in gates:
        value = results
        for step in g["metric"].split("."):
            value = value.get(step) if isinstance(value, dict) else None
        parts = g["metric"].split(".")
        fair = parts[0] != "baselines" or (results.get("baselines", {}).get(parts[1]) or {}).get("comparison") == COMPATIBLE
        if g["threshold"] is None or not g["agreed_by"] or not g["agreed_on"]:
            status = "NOT_CONFIGURED"
        elif type(value) not in (int, float) or not fair:
            status = "NOT_MEASURED"
        else:
            status = "PASS" if (value >= g["threshold"] if g["rule"] == "at_least" else value <= g["threshold"]) else "FAIL"
        out.append({**g, "value": value if type(value) in (int, float) else None, "status": status})
    return out
