"""Experiment E5-B1: Improved Blur Gate & Source-Aware OOD Evaluation.

Preserves all E0-E4 and E5-A artifacts untouched.
All outputs are isolated under ml/experiments/e5b1/outputs/.
"""

import csv
import json
import os
import sys
from collections import defaultdict
from typing import Dict, List, Tuple

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.train_e1 import build_efficientnet_b0
from ml.experiments.e5.run_e5 import (
    E5_DATA_DIR,
    FROZEN_MODELS,
    assign_group_stratified_folds,
    compute_ood_metrics,
    compute_selective_metrics,
    extract_embeddings_and_logits,
    fit_mahalanobis_params,
    score_energy,
    score_mahalanobis,
    score_msp,
)
from ml.experiments.e5b1.blur_metrics import (
    calibrate_blur_thresholds_val_only,
    compute_quality_metrics_for_paths,
)

E5B1_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b1", "outputs")
LUMA_MIN = 35.0
LUMA_MAX = 225.0


def _robust_stats(arr: np.ndarray) -> Tuple[float, float]:
    med = float(np.median(arr))
    q75, q25 = np.percentile(arr, [75.0, 25.0])
    iqr = max(1e-6, float(q75 - q25))
    return med, iqr


def _zscore_stats(arr: np.ndarray) -> Tuple[float, float]:
    return float(np.mean(arr)), max(1e-6, float(np.std(arr)))


def calibrate_ood_pipeline_val_only(
    val_folds: np.ndarray,
    ood_val_folds: np.ndarray,
    scores_val_energy: np.ndarray,
    scores_val_maha: np.ndarray,
    scores_ood_val_energy: np.ndarray,
    scores_ood_val_maha: np.ndarray,
    norm_mode: str = "zscore",
) -> dict:
    """Calibrate fusion weight w, normalization params, and val95 threshold using ONLY val/ + ood_val/."""
    stat_fn = _zscore_stats if norm_mode == "zscore" else _robust_stats
    cv_aurocs = {}
    for w in (0.25, 0.50, 0.75):
        fold_aucs = []
        for k in range(5):
            tr_m = val_folds != k
            te_m = val_folds == k
            ood_te_m = ood_val_folds == k
            if not ood_te_m.any():
                continue
            e_c, e_s = stat_fn(scores_val_energy[tr_m])
            m_c, m_s = stat_fn(scores_val_maha[tr_m])
            id_c = w * ((scores_val_energy[te_m] - e_c) / e_s) + (1.0 - w) * ((scores_val_maha[te_m] - m_c) / m_s)
            ood_c = w * ((scores_ood_val_energy[ood_te_m] - e_c) / e_s) + (1.0 - w) * ((scores_ood_val_maha[ood_te_m] - m_c) / m_s)
            y_k = np.concatenate([np.zeros(len(id_c)), np.ones(len(ood_c))])
            fold_aucs.append(roc_auc_score(y_k, np.concatenate([id_c, ood_c])))
        cv_aurocs[str(w)] = round(float(np.mean(fold_aucs)), 4)

    best_w = float(max(cv_aurocs.keys(), key=lambda k: cv_aurocs[k]))
    e_c_final = float(np.mean([stat_fn(scores_val_energy[val_folds != k])[0] for k in range(5)]))
    e_s_final = float(np.mean([stat_fn(scores_val_energy[val_folds != k])[1] for k in range(5)]))
    m_c_final = float(np.mean([stat_fn(scores_val_maha[val_folds != k])[0] for k in range(5)]))
    m_s_final = float(np.mean([stat_fn(scores_val_maha[val_folds != k])[1] for k in range(5)]))

    val_combined = best_w * ((scores_val_energy - e_c_final) / e_s_final) + (1.0 - best_w) * ((scores_val_maha - m_c_final) / m_s_final)
    tau_95 = float(np.mean([np.percentile(val_combined[val_folds != k], 95.0) for k in range(5)]))

    return {
        "norm_mode": norm_mode,
        "cv_auroc_by_w": cv_aurocs,
        "selected_w": best_w,
        "e_center": e_c_final,
        "e_scale": e_s_final,
        "m_center": m_c_final,
        "m_scale": m_s_final,
        "threshold_val95": tau_95,
    }


def apply_fusion_params(energy_scores: np.ndarray, maha_scores: np.ndarray, params: dict) -> np.ndarray:
    w = params["selected_w"]
    return w * ((energy_scores - params["e_center"]) / params["e_scale"]) + (1.0 - w) * (
        (maha_scores - params["m_center"]) / params["m_scale"]
    )


def compute_group_breakdowns(
    id_scores: np.ndarray,
    ood_scores: np.ndarray,
    ood_rows: List[dict],
    group_key: str,
    threshold: float,
) -> Dict[str, dict]:
    """Compute OOD metrics grouped by crop or source_dataset."""
    idx_by_grp: Dict[str, List[int]] = defaultdict(list)
    for i, r in enumerate(ood_rows):
        idx_by_grp[r[group_key]].append(i)

    out = {}
    for gname in sorted(idx_by_grp.keys()):
        idxs = idx_by_grp[gname]
        m = compute_ood_metrics(id_scores, ood_scores[idxs], threshold)
        m["n_ood"] = len(idxs)
        out[gname] = m
    return out


def evaluate_quality_gate_part_a(
    val_rows: List[dict],
    test_rows: List[dict],
    pq_val_rows: List[dict],
    pq_test_rows: List[dict],
) -> dict:
    """Calibrate 224x224 float64 blur metrics on val/ only; evaluate once on test/ + pq_test."""
    val_m = compute_quality_metrics_for_paths([os.path.join(_REPO_ROOT, r["original_image_path"]) for r in val_rows])
    pq_val_m = compute_quality_metrics_for_paths([os.path.join(_REPO_ROOT, r["image_path"]) for r in pq_val_rows])
    test_m = compute_quality_metrics_for_paths([os.path.join(_REPO_ROOT, r["original_image_path"]) for r in test_rows])
    pq_test_m = compute_quality_metrics_for_paths([os.path.join(_REPO_ROOT, r["image_path"]) for r in pq_test_rows])

    blur_val_idx = [i for i, r in enumerate(pq_val_rows) if r["degradation_type"] == "blur"]
    blur_test_idx = [i for i, r in enumerate(pq_test_rows) if r["degradation_type"] == "blur"]
    dark_test_idx = [i for i, r in enumerate(pq_test_rows) if r["degradation_type"] == "dark"]
    over_test_idx = [i for i, r in enumerate(pq_test_rows) if r["degradation_type"] == "overexposed"]

    luma_clean_test_fail = (test_m["mean_luma"] < LUMA_MIN) | (test_m["mean_luma"] > LUMA_MAX)
    luma_pq_test_fail = (pq_test_m["mean_luma"] < LUMA_MIN) | (pq_test_m["mean_luma"] > LUMA_MAX)

    metrics_report = {}
    best_metric_val = None
    best_val_blur_dr = -1.0

    for mname in ("laplacian_var", "tenengrad", "fft_hf_ratio"):
        # Higher = sharper; negate for ROC AUROC of blur detection
        y_blur = np.concatenate([np.zeros(len(test_rows)), np.ones(len(blur_test_idx))])
        s_blur = np.concatenate([-test_m[mname], -pq_test_m[mname][blur_test_idx]])
        blur_auroc = round(float(roc_auc_score(y_blur, s_blur)), 4)

        val_taus = calibrate_blur_thresholds_val_only(val_m[mname])
        val_p2_blur_dr = float((pq_val_m[mname][blur_val_idx] < val_taus["val_p2"]).mean())
        if val_p2_blur_dr > best_val_blur_dr:
            best_val_blur_dr = val_p2_blur_dr
            best_metric_val = mname

        op_points = {}
        for op_name, tau in val_taus.items():
            clean_blur_frr = float((test_m[mname] < tau).mean())
            pq_blur_rr = float((pq_test_m[mname][blur_test_idx] < tau).mean())
            comb_clean_frr = float(((test_m[mname] < tau) | luma_clean_test_fail).mean())
            comb_pq_rr = float(((pq_test_m[mname] < tau) | luma_pq_test_fail).mean())
            comb_dark_rr = float(((pq_test_m[mname][dark_test_idx] < tau) | luma_pq_test_fail[dark_test_idx]).mean())
            comb_over_rr = float(((pq_test_m[mname][over_test_idx] < tau) | luma_pq_test_fail[over_test_idx]).mean())
            op_points[op_name] = {
                "threshold": round(tau, 6),
                "clean_id_blur_frr": round(clean_blur_frr, 4),
                "blur_rejection_rate": round(pq_blur_rr, 4),
                "combined_gate_clean_id_frr": round(comb_clean_frr, 4),
                "combined_gate_pq_rejection_rate": round(comb_pq_rr, 4),
                "dark_rejection_rate": round(comb_dark_rr, 4),
                "overexposed_rejection_rate": round(comb_over_rr, 4),
            }

        metrics_report[mname] = {
            "val_p2_blur_rejection_rate": round(val_p2_blur_dr, 4),
            "test_blur_vs_clean_auroc": blur_auroc,
            "operating_points": op_points,
        }

    return {
        "resolution": "224x224",
        "luma_bounds": [LUMA_MIN, LUMA_MAX],
        "val_selected_best_blur_metric_at_p2": best_metric_val,
        "clean_test_samples": len(test_rows),
        "poor_quality_test_samples": len(pq_test_rows),
        "metrics": metrics_report,
    }


def evaluate_crop(crop: str, device: torch.device, unsup_rows: List[dict], pq_rows: List[dict]) -> dict:
    cfg_info = FROZEN_MODELS[crop]
    ckpt = torch.load(cfg_info["ckpt"], map_location=device, weights_only=False)
    with open(cfg_info["eval_json"], "r", encoding="utf-8") as f:
        temp_val = float(json.load(f)["temperature"])
    class_names = ckpt["class_names"]

    model = build_efficientnet_b0(len(class_names)).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    meta_path = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
    with open(meta_path, "r", encoding="utf-8") as f:
        id_rows = list(csv.DictReader(f))
    cls_to_idx = {c: i for i, c in enumerate(class_names)}

    train_rows = [r for r in id_rows if r["split"] == "train"]
    val_rows = [r for r in id_rows if r["split"] == "val"]
    test_rows = [r for r in id_rows if r["split"] == "test"]
    val_folds = assign_group_stratified_folds(val_rows, n_folds=5)

    ood_val_rows = [r for r in unsup_rows if r["ood_split"] == "ood_val"]
    ood_test_rows = [r for r in unsup_rows if r["ood_split"] == "ood_test"]
    pq_val_rows = [r for r in pq_rows if r["source_id_crop"] == crop and r["ood_split"] == "ood_val"]
    pq_test_rows = [r for r in pq_rows if r["source_id_crop"] == crop and r["ood_split"] == "ood_test"]

    # Part A: Quality Gate
    quality_gate_224 = evaluate_quality_gate_part_a(val_rows, test_rows, pq_val_rows, pq_test_rows)

    # Part B: OOD Features & Logits
    tr_feats, _ = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in train_rows], device)
    tr_labels = np.array([cls_to_idx[r["unified_class"]] for r in train_rows])
    val_feats, val_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in val_rows], device)
    test_feats, test_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in test_rows], device)
    test_labels = np.array([cls_to_idx[r["unified_class"]] for r in test_rows])
    test_preds = test_logits.argmax(axis=1)

    ood_val_feats, ood_val_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["image_path"]) for r in ood_val_rows], device)
    ood_test_feats, ood_test_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["image_path"]) for r in ood_test_rows], device)

    maha_params = fit_mahalanobis_params(tr_feats, tr_labels, len(class_names))
    ood_val_folds = np.array([int(r["cv_fold"]) for r in ood_val_rows])

    prec_candidates = {"ledoit_wolf": maha_params["prec_lw"], **maha_params["precs_diag"]}
    prec_cv_aurocs = {}
    for pname, pmat in prec_candidates.items():
        id_s = score_mahalanobis(val_feats, maha_params["means"], pmat)
        ood_s = score_mahalanobis(ood_val_feats, maha_params["means"], pmat)
        fold_aucs = [
            roc_auc_score(
                np.concatenate([np.zeros((val_folds == k).sum()), np.ones((ood_val_folds == k).sum())]),
                np.concatenate([id_s[val_folds == k], ood_s[ood_val_folds == k]]),
            )
            for k in range(5)
        ]
        prec_cv_aurocs[pname] = round(float(np.mean(fold_aucs)), 4)
    best_prec_name = max(prec_cv_aurocs.keys(), key=lambda k: prec_cv_aurocs[k])
    best_prec = prec_candidates[best_prec_name]

    val_msp = score_msp(val_logits, temp_val)
    val_et = score_energy(val_logits, temp_val)
    val_maha = score_mahalanobis(val_feats, maha_params["means"], best_prec)
    ood_val_et = score_energy(ood_val_logits, temp_val)
    ood_val_maha = score_mahalanobis(ood_val_feats, maha_params["means"], best_prec)

    test_msp = score_msp(test_logits, temp_val)
    test_et = score_energy(test_logits, temp_val)
    test_maha = score_mahalanobis(test_feats, maha_params["means"], best_prec)
    ood_test_msp = score_msp(ood_test_logits, temp_val)
    ood_test_et = score_energy(ood_test_logits, temp_val)
    ood_test_maha = score_mahalanobis(ood_test_feats, maha_params["means"], best_prec)

    # Compare E5-A ZScore vs E5-B1 Robust normalization
    z_params = calibrate_ood_pipeline_val_only(val_folds, ood_val_folds, val_et, val_maha, ood_val_et, ood_val_maha, "zscore")
    r_params = calibrate_ood_pipeline_val_only(val_folds, ood_val_folds, val_et, val_maha, ood_val_et, ood_val_maha, "robust")

    test_comb_z = apply_fusion_params(test_et, test_maha, z_params)
    ood_test_comb_z = apply_fusion_params(ood_test_et, ood_test_maha, z_params)
    test_comb_r = apply_fusion_params(test_et, test_maha, r_params)
    ood_test_comb_r = apply_fusion_params(ood_test_et, ood_test_maha, r_params)

    tau_msp = float(np.mean([np.percentile(val_msp[val_folds != k], 95.0) for k in range(5)]))
    tau_et = float(np.mean([np.percentile(val_et[val_folds != k], 95.0) for k in range(5)]))
    tau_maha = float(np.mean([np.percentile(val_maha[val_folds != k], 95.0) for k in range(5)]))

    detectors = {}
    for dname, ts, os_arr, tau in [
        ("MSP", test_msp, ood_test_msp, tau_msp),
        ("Energy_T", test_et, ood_test_et, tau_et),
        ("Mahalanobis", test_maha, ood_test_maha, tau_maha),
        ("Combined_ZScore", test_comb_z, ood_test_comb_z, z_params["threshold_val95"]),
        ("Combined_Robust", test_comb_r, ood_test_comb_r, r_params["threshold_val95"]),
    ]:
        detectors[dname] = {
            "threshold_val95": round(tau, 4),
            "overall": compute_ood_metrics(ts, os_arr, tau),
            "selective_id": compute_selective_metrics(test_labels, test_preds, ts, tau),
            "by_crop": compute_group_breakdowns(ts, os_arr, ood_test_rows, "ood_crop", tau),
            "by_source": compute_group_breakdowns(ts, os_arr, ood_test_rows, "source_dataset", tau),
        }

    # Source-aware Leave-One-Source-Out (LOSO) validation (zero held-out source images in calibration)
    loso_results = {}
    all_sources = sorted({r["source_dataset"] for r in unsup_rows})
    for held_src in all_sources:
        keep_mask = np.array([r["source_dataset"] != held_src for r in ood_val_rows])
        loso_z = calibrate_ood_pipeline_val_only(
            val_folds,
            ood_val_folds[keep_mask],
            val_et,
            val_maha,
            ood_val_et[keep_mask],
            ood_val_maha[keep_mask],
            "zscore",
        )
        loso_r = calibrate_ood_pipeline_val_only(
            val_folds,
            ood_val_folds[keep_mask],
            val_et,
            val_maha,
            ood_val_et[keep_mask],
            ood_val_maha[keep_mask],
            "robust",
        )
        # Held-out test split for this source
        src_test_idx = [i for i, r in enumerate(ood_test_rows) if r["source_dataset"] == held_src]
        # Full unseen source (ood_val + ood_test for held_src, since zero held_src images were calibrated on)
        all_held_et = np.concatenate([ood_val_et[[i for i, r in enumerate(ood_val_rows) if r["source_dataset"] == held_src]], ood_test_et[src_test_idx]])
        all_held_maha = np.concatenate([ood_val_maha[[i for i, r in enumerate(ood_val_rows) if r["source_dataset"] == held_src]], ood_test_maha[src_test_idx]])

        loso_results[held_src] = {
            "n_ood_test_split": len(src_test_idx),
            "n_total_unseen_source": len(all_held_et),
            "zscore": {
                "selected_w": loso_z["selected_w"],
                "ood_test_split": compute_ood_metrics(apply_fusion_params(test_et, test_maha, loso_z), apply_fusion_params(ood_test_et[src_test_idx], ood_test_maha[src_test_idx], loso_z), loso_z["threshold_val95"]),
                "all_unseen_source": compute_ood_metrics(apply_fusion_params(test_et, test_maha, loso_z), apply_fusion_params(all_held_et, all_held_maha, loso_z), loso_z["threshold_val95"]),
            },
            "robust": {
                "selected_w": loso_r["selected_w"],
                "ood_test_split": compute_ood_metrics(apply_fusion_params(test_et, test_maha, loso_r), apply_fusion_params(ood_test_et[src_test_idx], ood_test_maha[src_test_idx], loso_r), loso_r["threshold_val95"]),
                "all_unseen_source": compute_ood_metrics(apply_fusion_params(test_et, test_maha, loso_r), apply_fusion_params(all_held_et, all_held_maha, loso_r), loso_r["threshold_val95"]),
            },
        }

    return {
        "crop": crop,
        "selected_covariance": best_prec_name,
        "quality_gate_224": quality_gate_224,
        "fusion_calibration": {"zscore": z_params, "robust": r_params},
        "detectors": detectors,
        "leave_one_source_out": loso_results,
        "other_ood_categories": {
            "non_plant": {"n": 0, "status": "INSUFFICIENT_DATA_ON_DISK"},
            "unknown_disease": {"n": 0, "status": "INSUFFICIENT_DATA_ON_DISK"},
        },
    }


def main() -> None:
    os.makedirs(E5B1_OUT_DIR, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with open(os.path.join(E5_DATA_DIR, "unsupported_crop_manifest.csv"), "r", encoding="utf-8") as f:
        unsup_rows = list(csv.DictReader(f))
    with open(os.path.join(E5_DATA_DIR, "poor_quality_manifest.csv"), "r", encoding="utf-8") as f:
        pq_rows = list(csv.DictReader(f))

    summary = {}
    for crop in ("cotton", "groundnut"):
        res = evaluate_crop(crop, device, unsup_rows, pq_rows)
        summary[crop] = res
        qg = res["quality_gate_224"]
        best_m = qg["val_selected_best_blur_metric_at_p2"]
        print(f"=== {crop.upper()} E5-B1 ===", flush=True)
        print(f"  QUALITY_GATE_224 (best_val_p2={best_m}):", qg["metrics"][best_m]["operating_points"]["val_p2"], "AUROC=", qg["metrics"][best_m]["test_blur_vs_clean_auroc"], flush=True)
        for d in ("Combined_ZScore", "Combined_Robust"):
            print(f"  {d:16s} |", res["detectors"][d]["overall"], flush=True)

    with open(os.path.join(E5B1_OUT_DIR, "e5b1_evaluation_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("E5B1_EVALUATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
