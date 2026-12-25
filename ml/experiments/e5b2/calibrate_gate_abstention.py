"""E5-B5.1: Validation-only abstention policy calibration for E5-B2 weighted Crop/Leaf Gate.

Strictly uses split == 'val' from gate_manifest.csv (never touches test/).
Preserves original crop_gate_e5b2_config.json untouched and writes a versioned
crop_gate_e5b2_calibrated_v1_config.json if a defensible policy is found.
"""

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.transforms import get_e1_eval_transform
from ml.experiments.e5b2.exported_inference import ExportedReliabilityBundle
from ml.experiments.e5b2.train_gate import CLASSES, GateDataset

_ART_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")
_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "outputs")


def apply_abstention_policy(
    probs: np.ndarray,
    class_names: List[str],
    tau_conf: float = 0.0,
    tau_margin: float = 0.0,
) -> Dict[str, object]:
    """Classify a single calibrated probability vector with confidence & margin abstention."""
    if probs.ndim != 1 or len(probs) != len(class_names):
        raise ValueError("Invalid probability vector shape.")
    if not np.all(np.isfinite(probs)) or np.any(probs < 0.0) or abs(float(np.sum(probs)) - 1.0) > 1e-3:
        raise ValueError("Invalid probability values (must be finite, non-negative, sum to 1).")

    order = np.argsort(-probs)
    top1_idx, top2_idx = int(order[0]), int(order[1])
    p_max = float(probs[top1_idx])
    margin = float(probs[top1_idx] - probs[top2_idx])

    abstain = (p_max < tau_conf) or (margin < tau_margin)
    return {
        "predicted_class": "uncertain" if abstain else class_names[top1_idx],
        "raw_top_class": class_names[top1_idx],
        "confidence": p_max,
        "margin": margin,
        "abstained": bool(abstain),
    }


def evaluate_policy(
    probs: np.ndarray,
    targets: np.ndarray,
    sources: List[str],
    tau_conf: float,
    tau_margin: float,
) -> dict:
    order = np.argsort(-probs, axis=1)
    top1 = order[:, 0]
    p_max = probs[np.arange(len(probs)), top1]
    p_2nd = probs[np.arange(len(probs)), order[:, 1]]
    margins = p_max - p_2nd

    accepted = (p_max >= tau_conf) & (margins >= tau_margin)
    preds = np.where(accepted, top1, -1)  # -1 = uncertain/abstain

    cov = float(accepted.mean())
    sel_acc = float((preds[accepted] == targets[accepted]).mean()) if accepted.any() else 0.0
    per_cls_cov = {
        CLASSES[i]: round(float(accepted[targets == i].mean()), 4)
        for i in range(len(CLASSES))
    }

    cot_m = targets == 0
    gnd_m = targets == 1
    oth_m = targets == 2
    np_m = targets == 3

    # False rejection of supported crops includes predicting other_crop, non_plant, or abstaining
    cot_frr = float((preds[cot_m] != 0).mean())
    gnd_frr = float((preds[gnd_m] != 1).mean())
    oth_far = float(np.isin(preds[oth_m], [0, 1]).mean())
    np_target_leak = float(np.isin(preds[np_m], [0, 1]).mean())
    np_any_leaf_leak = float(np.isin(preds[np_m], [0, 1, 2]).mean())

    by_src_rej = {}
    for src in sorted(set(sources)):
        m = np.array([s == src for s in sources])
        # Rejection rate = predicted other_crop, non_plant, or uncertain
        by_src_rej[src] = round(float((~np.isin(preds[m], [0, 1])).mean()), 4)

    return {
        "tau_conf": tau_conf,
        "tau_margin": tau_margin,
        "coverage": round(cov, 4),
        "selective_acc": round(sel_acc, 4),
        "per_class_coverage": per_cls_cov,
        "cotton_frr": round(cot_frr, 4),
        "groundnut_frr": round(gnd_frr, 4),
        "other_crop_far": round(oth_far, 4),
        "non_plant_target_leak": round(np_target_leak, 4),
        "non_plant_any_leaf_leak": round(np_any_leaf_leak, 4),
        "abstain_count": int((~accepted).sum()),
        "rejection_rate_by_source": by_src_rej,
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    bundle = ExportedReliabilityBundle(_ART_DIR, device=str(device))
    temp = float(bundle.gate_cfg["temperature"])

    manifest_csv = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data", "gate_manifest.csv")
    with open(manifest_csv, "r", encoding="utf-8") as f:
        val_rows = [r for r in csv.DictReader(f) if r["split"] == "val"]

    cls_idx = {c: i for i, c in enumerate(CLASSES)}
    val_ds = GateDataset([(r["image_path"], cls_idx[r["gate_class"]]) for r in val_rows], transform=get_e1_eval_transform())
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False, num_workers=0)

    logits_l, targets_l = [], []
    bundle.gate_model.eval()
    with torch.no_grad():
        for imgs, tgts in val_loader:
            logits_l.append(bundle.gate_model(imgs.to(bundle.device)).cpu())
            targets_l.append(tgts)

    logits = torch.cat(logits_l, dim=0)
    targets = torch.cat(targets_l, dim=0).numpy()
    probs = F.softmax(logits / temp, dim=1).numpy()
    sources = [r["source_dataset"] for r in val_rows]

    order = np.argsort(-probs, axis=1)
    top1 = order[:, 0]
    p_max = probs[np.arange(len(probs)), top1]
    margins = p_max - probs[np.arange(len(probs)), order[:, 1]]
    correct = top1 == targets

    def _stats(arr: np.ndarray) -> dict:
        return {
            "n": int(len(arr)),
            "min": round(float(arr.min()), 4),
            "p05": round(float(np.percentile(arr, 5)), 4),
            "p25": round(float(np.percentile(arr, 25)), 4),
            "median": round(float(np.median(arr)), 4),
            "mean": round(float(arr.mean()), 4),
        }

    # Part A: Validation distribution & error analysis
    confusions = []
    for i in range(len(val_rows)):
        if not correct[i]:
            confusions.append({
                "true": CLASSES[targets[i]],
                "pred": CLASSES[top1[i]],
                "conf": round(float(p_max[i]), 4),
                "margin": round(float(margins[i]), 4),
                "source": sources[i],
                "image_path": val_rows[i]["image_path"],
            })

    part_a = {
        "val_samples": len(val_rows),
        "val_accuracy_unabstained": round(float(correct.mean()), 4),
        "top1_confidence_all": _stats(p_max),
        "margin_all": _stats(margins),
        "correct_confidence": _stats(p_max[correct]),
        "incorrect_confidence": _stats(p_max[~correct]),
        "incorrect_margin": _stats(margins[~correct]),
        "per_class_confidence": {CLASSES[i]: _stats(p_max[targets == i]) for i in range(len(CLASSES))},
        "confusion_counts": dict(Counter((c["true"], c["pred"]) for c in confusions).__str__() if False else {f"{t}->{p}": n for (t, p), n in Counter((c["true"], c["pred"]) for c in confusions).items()}),
        "total_val_errors": len(confusions),
        "error_examples": confusions,
    }

    # Part B: Candidate policies
    baseline = evaluate_policy(probs, targets, sources, 0.0, 0.0)
    conf_only = [evaluate_policy(probs, targets, sources, tc, 0.0) for tc in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90)]
    margin_only = [evaluate_policy(probs, targets, sources, 0.0, tm) for tm in (0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70)]
    combined = [
        evaluate_policy(probs, targets, sources, tc, tm)
        for tc in (0.65, 0.70, 0.75, 0.80)
        for tm in (0.20, 0.30, 0.40, 0.50)
    ]

    # Select best policy satisfying strict safety bounds on val/:
    # cotton_frr <= 0.02, groundnut_frr <= 0.02, other_crop_far <= 0.01, non_plant_target_leak <= 0.01
    all_cands = conf_only + margin_only + combined
    safe_cands = [
        c for c in all_cands
        if c["cotton_frr"] <= 0.02
        and c["groundnut_frr"] <= 0.02
        and c["other_crop_far"] <= 0.01
        and c["non_plant_target_leak"] <= 0.01
    ]
    selected = None
    if safe_cands:
        # Minimize target leakage first, then maximize selective accuracy & coverage
        selected = max(
            safe_cands,
            key=lambda c: (
                -(c["other_crop_far"] + c["non_plant_target_leak"]),
                c["selective_acc"],
                c["coverage"],
            ),
        )

    out_summary = {
        "val_analysis": part_a,
        "baseline_no_abstention": baseline,
        "confidence_only": conf_only,
        "margin_only": margin_only,
        "combined": combined,
        "selected_policy": selected,
    }
    with open(os.path.join(_OUT_DIR, "gate_abstention_val_calibration.json"), "w", encoding="utf-8") as f:
        json.dump(out_summary, f, indent=2)

    if selected is not None:
        cal_cfg = dict(bundle.gate_cfg)
        cal_cfg["config_version"] = "calibrated_v1"
        cal_cfg["abstention_threshold"] = selected["tau_conf"]
        cal_cfg["abstention_margin_threshold"] = selected["tau_margin"]
        cal_cfg["abstention_status"] = "CALIBRATED_ON_VAL_ONLY"
        cal_cfg["calibration_val_metrics"] = selected
        cal_path = os.path.join(_ART_DIR, "configs", "crop_gate_e5b2_calibrated_v1_config.json")
        with open(cal_path, "w", encoding="utf-8") as f:
            json.dump(cal_cfg, f, indent=2)

    print("E5B5_1_CALIBRATION_DONE:", json.dumps({"selected": selected, "baseline": baseline}), flush=True)


if __name__ == "__main__":
    main()
