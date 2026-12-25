"""Experiment E5-A: Post-Hoc OOD Detection & Image Quality Gate Evaluation.

Uses frozen Cotton E3-A and Groundnut E4 checkpoints without retraining.
Implements 5-fold Group-Stratified CV on val/ + ood_val/ for calibration,
and evaluates once on untouched test/ + ood_test/.
"""

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from sklearn.covariance import LedoitWolf
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader, Dataset

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_blur_score
from ml.experiments.e1.train_e1 import build_efficientnet_b0, load_e1_splits
from ml.experiments.e1.transforms import get_e1_eval_transform, load_rgb_exif

E5_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5", "data")
E5_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5", "outputs")

FROZEN_MODELS = {
    "cotton": {
        "ckpt": os.path.join(_REPO_ROOT, "ml", "experiments", "e3", "outputs", "e3a_label_smoothing", "cotton", "cotton_efficientnet_b0_e3a_best.pt"),
        "eval_json": os.path.join(_REPO_ROOT, "ml", "experiments", "e3", "outputs", "e3a_label_smoothing", "cotton", "evaluation.json"),
    },
    "groundnut": {
        "ckpt": os.path.join(_REPO_ROOT, "ml", "experiments", "e4", "outputs", "groundnut", "groundnut_efficientnet_b0_e4_best.pt"),
        "eval_json": os.path.join(_REPO_ROOT, "ml", "experiments", "e4", "outputs", "groundnut", "evaluation.json"),
    },
}


class PathListDataset(Dataset):
    def __init__(self, paths: List[str], transform) -> None:
        self.paths = paths
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int):
        img = load_rgb_exif(self.paths[idx])
        return self.transform(img)


def extract_embeddings_and_logits(model, paths: List[str], device: torch.device) -> Tuple[np.ndarray, np.ndarray]:
    ds = PathListDataset(paths, transform=get_e1_eval_transform())
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=2)
    feats, logits_list = [], []
    model.eval()
    with torch.no_grad():
        for imgs in loader:
            imgs = imgs.to(device)
            emb = model.avgpool(model.features(imgs)).flatten(1)
            logits = model.classifier(emb)
            feats.append(emb.cpu().numpy())
            logits_list.append(logits.cpu().numpy())
    return np.concatenate(feats, axis=0), np.concatenate(logits_list, axis=0)


def compute_quality_metrics(paths: List[str]) -> Tuple[np.ndarray, np.ndarray]:
    blurs, lumas = [], []
    for p in paths:
        img = load_rgb_exif(p)
        blurs.append(compute_blur_score(img))
        gray = img.convert("L")
        gray.thumbnail((128, 128), Image.Resampling.BILINEAR)
        px = list(gray.getdata())
        lumas.append(sum(px) / max(1, len(px)))
    return np.array(blurs, dtype=np.float64), np.array(lumas, dtype=np.float64)


def assign_group_stratified_folds(val_rows: List[dict], n_folds: int = 5) -> np.ndarray:
    """Assign 5-fold Group-Stratified CV folds on val/ respecting dup_group_id."""
    by_class_grp: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: defaultdict(list))
    for idx, r in enumerate(val_rows):
        by_class_grp[r["unified_class"]][r["dup_group_id"]].append(idx)

    folds = np.zeros(len(val_rows), dtype=int)
    fold_cls_counts = [[0] * n_folds for _ in range(len(by_class_grp))]
    for c_idx, cls_name in enumerate(sorted(by_class_grp.keys())):
        grp_items = sorted(by_class_grp[cls_name].items(), key=lambda kv: (-len(kv[1]), kv[0]))
        for _, idxs in grp_items:
            target_fold = int(np.argmin(fold_cls_counts[c_idx]))
            fold_cls_counts[c_idx][target_fold] += len(idxs)
            for i in idxs:
                folds[i] = target_fold
    return folds


def fit_mahalanobis_params(train_feats: np.ndarray, train_labels: np.ndarray, num_classes: int) -> dict:
    means = np.zeros((num_classes, train_feats.shape[1]), dtype=np.float64)
    residuals = np.zeros_like(train_feats, dtype=np.float64)
    for c in range(num_classes):
        mask = train_labels == c
        means[c] = train_feats[mask].mean(axis=0)
        residuals[mask] = train_feats[mask] - means[c]

    lw = LedoitWolf(assume_centered=True).fit(residuals)
    prec_lw = np.linalg.pinv(lw.covariance_, hermitian=True)

    emp_cov = (residuals.T @ residuals) / len(residuals)
    tr_avg = np.trace(emp_cov) / emp_cov.shape[0]
    precs_diag = {}
    for lam in (0.01, 0.05, 0.10, 0.25):
        reg = (1.0 - lam) * emp_cov + lam * tr_avg * np.eye(emp_cov.shape[0])
        precs_diag[f"diag_{lam}"] = np.linalg.pinv(reg, hermitian=True)

    return {"means": means, "lw_shrinkage": float(lw.shrinkage_), "prec_lw": prec_lw, "precs_diag": precs_diag}


def score_mahalanobis(feats: np.ndarray, means: np.ndarray, precision: np.ndarray) -> np.ndarray:
    dists = []
    for c in range(means.shape[0]):
        diff = feats - means[c]
        d = np.einsum("ni,ij,nj->n", diff, precision, diff)
        dists.append(d)
    return np.min(np.stack(dists, axis=1), axis=1)


def score_msp(logits: np.ndarray, temp: float) -> np.ndarray:
    t_logits = torch.from_numpy(logits / temp)
    probs = F.softmax(t_logits, dim=1).numpy()
    return 1.0 - probs.max(axis=1)


def score_energy(logits: np.ndarray, temp: float) -> np.ndarray:
    t_logits = torch.from_numpy(logits / temp)
    return (-temp * torch.logsumexp(t_logits, dim=1)).numpy()


def compute_ood_metrics(id_scores: np.ndarray, ood_scores: np.ndarray, threshold: float) -> dict:
    y_true = np.concatenate([np.zeros(len(id_scores)), np.ones(len(ood_scores))])
    y_score = np.concatenate([id_scores, ood_scores])

    auroc = float(roc_auc_score(y_true, y_score))
    aupr = float(average_precision_score(y_true, y_score))

    # FPR@95TPR (OOD FPR when 95% of ID is retained -> 95th percentile of ID scores;
    # and standard OOD-positive FPR when 95% of OOD is detected)
    tau_95id = float(np.percentile(id_scores, 95.0))
    ood_det_at_95id = float((ood_scores > tau_95id).mean())
    tau_95ood = float(np.percentile(ood_scores, 5.0))
    fpr_at_95tpr_ood = float((id_scores > tau_95ood).mean())

    id_frr = float((id_scores > threshold).mean())
    ood_dr = float((ood_scores > threshold).mean())

    return {
        "auroc": round(auroc, 4),
        "aupr_ood": round(aupr, 4),
        "fpr_at_95tpr": round(fpr_at_95tpr_ood, 4),
        "ood_det_at_95id_ret": round(ood_det_at_95id, 4),
        "id_false_rejection_rate": round(id_frr, 4),
        "ood_detection_rate": round(ood_dr, 4),
    }


def compute_selective_metrics(id_targets: np.ndarray, id_preds: np.ndarray, id_scores: np.ndarray, threshold: float) -> dict:
    unfiltered_acc = float(accuracy_score(id_targets, id_preds))
    unfiltered_f1 = float(f1_score(id_targets, id_preds, average="macro", zero_division=0))

    accepted = id_scores <= threshold
    coverage = float(accepted.mean())
    if accepted.any():
        sel_acc = float(accuracy_score(id_targets[accepted], id_preds[accepted]))
        sel_f1 = float(f1_score(id_targets[accepted], id_preds[accepted], average="macro", zero_division=0))
    else:
        sel_acc, sel_f1 = 0.0, 0.0

    # AURC: sort ID samples by ascending anomaly score (most confident/in-dist first)
    order = np.argsort(id_scores)
    errors = (id_preds[order] != id_targets[order]).astype(np.float64)
    cum_risks = np.cumsum(errors) / np.arange(1, len(errors) + 1)
    aurc = float(cum_risks.mean())

    return {
        "unfiltered_acc": round(unfiltered_acc, 4),
        "unfiltered_macro_f1": round(unfiltered_f1, 4),
        "coverage": round(coverage, 4),
        "selective_acc": round(sel_acc, 4),
        "selective_macro_f1": round(sel_f1, 4),
        "aurc": round(aurc, 4),
    }


def evaluate_crop(crop: str, device: torch.device, unsup_rows: List[dict], pq_rows: List[dict]) -> dict:
    cfg_info = FROZEN_MODELS[crop]
    ckpt = torch.load(cfg_info["ckpt"], map_location=device, weights_only=False)
    with open(cfg_info["eval_json"], "r", encoding="utf-8") as f:
        eval_meta = json.load(f)
    temp_val = float(eval_meta["temperature"])
    class_names = ckpt["class_names"]

    model = build_efficientnet_b0(len(class_names)).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    # Load E1 manifest rows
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
    pq_test_rows = [r for r in pq_rows if r["source_id_crop"] == crop and r["ood_split"] == "ood_test"]

    # Extract embeddings & logits
    tr_feats, _ = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in train_rows], device)
    tr_labels = np.array([cls_to_idx[r["unified_class"]] for r in train_rows])

    val_feats, val_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in val_rows], device)
    test_feats, test_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in test_rows], device)
    test_labels = np.array([cls_to_idx[r["unified_class"]] for r in test_rows])
    test_preds = test_logits.argmax(axis=1)

    ood_val_feats, ood_val_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["image_path"]) for r in ood_val_rows], device)
    ood_test_feats, ood_test_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["image_path"]) for r in ood_test_rows], device)
    pq_test_feats, pq_test_logits = extract_embeddings_and_logits(model, [os.path.join(_REPO_ROOT, r["image_path"]) for r in pq_test_rows], device)

    # Fit Mahalanobis parameters on train/ ONLY
    maha_params = fit_mahalanobis_params(tr_feats, tr_labels, len(class_names))

    # Compare Ledoit-Wolf vs diagonal shrinkage on 5-fold CV (val + ood_val)
    ood_val_folds = np.array([int(r["cv_fold"]) for r in ood_val_rows])
    prec_candidates = {"ledoit_wolf": maha_params["prec_lw"], **maha_params["precs_diag"]}
    prec_cv_aurocs = {}
    for pname, pmat in prec_candidates.items():
        id_s = score_mahalanobis(val_feats, maha_params["means"], pmat)
        ood_s = score_mahalanobis(ood_val_feats, maha_params["means"], pmat)
        fold_aucs = []
        for k in range(5):
            y_k = np.concatenate([np.zeros((val_folds == k).sum()), np.ones((ood_val_folds == k).sum())])
            s_k = np.concatenate([id_s[val_folds == k], ood_s[ood_val_folds == k]])
            fold_aucs.append(roc_auc_score(y_k, s_k))
        prec_cv_aurocs[pname] = round(float(np.mean(fold_aucs)), 4)

    best_prec_name = max(prec_cv_aurocs.keys(), key=lambda k: prec_cv_aurocs[k])
    best_prec = prec_candidates[best_prec_name]

    # Raw scores on val/ and ood_val/
    scores_val = {
        "MSP": score_msp(val_logits, temp_val),
        "Energy_Raw": score_energy(val_logits, 1.0),
        "Energy_T": score_energy(val_logits, temp_val),
        "Mahalanobis": score_mahalanobis(val_feats, maha_params["means"], best_prec),
    }
    scores_ood_val = {
        "MSP": score_msp(ood_val_logits, temp_val),
        "Energy_Raw": score_energy(ood_val_logits, 1.0),
        "Energy_T": score_energy(ood_val_logits, temp_val),
        "Mahalanobis": score_mahalanobis(ood_val_feats, maha_params["means"], best_prec),
    }

    # 5-Fold OOF calibration for individual detectors + Energy variant selection + Fusion w
    energy_cv = {}
    for ename in ("Energy_Raw", "Energy_T"):
        fold_aucs = [
            roc_auc_score(
                np.concatenate([np.zeros((val_folds == k).sum()), np.ones((ood_val_folds == k).sum())]),
                np.concatenate([scores_val[ename][val_folds == k], scores_ood_val[ename][ood_val_folds == k]]),
            )
            for k in range(5)
        ]
        energy_cv[ename] = round(float(np.mean(fold_aucs)), 4)
    best_energy_name = max(energy_cv.keys(), key=lambda k: energy_cv[k])

    # Out-of-fold z-score normalization & fusion weight w selection
    fusion_cv = {}
    for w in (0.25, 0.50, 0.75):
        fold_aucs = []
        for k in range(5):
            tr_m = val_folds != k
            te_m = val_folds == k
            e_mu, e_sd = scores_val[best_energy_name][tr_m].mean(), max(1e-6, scores_val[best_energy_name][tr_m].std())
            m_mu, m_sd = scores_val["Mahalanobis"][tr_m].mean(), max(1e-6, scores_val["Mahalanobis"][tr_m].std())
            id_c = w * ((scores_val[best_energy_name][te_m] - e_mu) / e_sd) + (1.0 - w) * ((scores_val["Mahalanobis"][te_m] - m_mu) / m_sd)
            ood_c = w * ((scores_ood_val[best_energy_name][ood_val_folds == k] - e_mu) / e_sd) + (1.0 - w) * ((scores_ood_val["Mahalanobis"][ood_val_folds == k] - m_mu) / m_sd)
            y_k = np.concatenate([np.zeros(len(id_c)), np.ones(len(ood_c))])
            fold_aucs.append(roc_auc_score(y_k, np.concatenate([id_c, ood_c])))
        fusion_cv[str(w)] = round(float(np.mean(fold_aucs)), 4)
    best_w = float(max(fusion_cv.keys(), key=lambda k: fusion_cv[k]))

    # Compute final calibration parameters (mean across 5 training-fold estimates)
    e_mu_final = float(np.mean([scores_val[best_energy_name][val_folds != k].mean() for k in range(5)]))
    e_sd_final = float(np.mean([max(1e-6, scores_val[best_energy_name][val_folds != k].std()) for k in range(5)]))
    m_mu_final = float(np.mean([scores_val["Mahalanobis"][val_folds != k].mean() for k in range(5)]))
    m_sd_final = float(np.mean([max(1e-6, scores_val["Mahalanobis"][val_folds != k].std()) for k in range(5)]))

    scores_val["Combined"] = best_w * ((scores_val[best_energy_name] - e_mu_final) / e_sd_final) + (1.0 - best_w) * ((scores_val["Mahalanobis"] - m_mu_final) / m_sd_final)

    thresholds_95 = {}
    for det_name, arr in scores_val.items():
        thresholds_95[det_name] = float(np.mean([np.percentile(arr[val_folds != k], 95.0) for k in range(5)]))

    # Single-pass evaluation on untouched test/ + ood_test/
    scores_test = {
        "MSP": score_msp(test_logits, temp_val),
        "Energy_Raw": score_energy(test_logits, 1.0),
        "Energy_T": score_energy(test_logits, temp_val),
        "Mahalanobis": score_mahalanobis(test_feats, maha_params["means"], best_prec),
    }
    scores_test["Combined"] = best_w * ((scores_test[best_energy_name] - e_mu_final) / e_sd_final) + (1.0 - best_w) * ((scores_test["Mahalanobis"] - m_mu_final) / m_sd_final)

    scores_ood_test = {
        "MSP": score_msp(ood_test_logits, temp_val),
        "Energy_Raw": score_energy(ood_test_logits, 1.0),
        "Energy_T": score_energy(ood_test_logits, temp_val),
        "Mahalanobis": score_mahalanobis(ood_test_feats, maha_params["means"], best_prec),
    }
    scores_ood_test["Combined"] = best_w * ((scores_ood_test[best_energy_name] - e_mu_final) / e_sd_final) + (1.0 - best_w) * ((scores_ood_test["Mahalanobis"] - m_mu_final) / m_sd_final)

    scores_pq_test = {
        "MSP": score_msp(pq_test_logits, temp_val),
        "Energy_Raw": score_energy(pq_test_logits, 1.0),
        "Energy_T": score_energy(pq_test_logits, temp_val),
        "Mahalanobis": score_mahalanobis(pq_test_feats, maha_params["means"], best_prec),
    }
    scores_pq_test["Combined"] = best_w * ((scores_pq_test[best_energy_name] - e_mu_final) / e_sd_final) + (1.0 - best_w) * ((scores_pq_test["Mahalanobis"] - m_mu_final) / m_sd_final)

    detector_results = {}
    for det_name in ("MSP", "Energy_Raw", "Energy_T", "Mahalanobis", "Combined"):
        tau = thresholds_95[det_name]
        unsup_m = compute_ood_metrics(scores_test[det_name], scores_ood_test[det_name], tau)
        sel_m = compute_selective_metrics(test_labels, test_preds, scores_test[det_name], tau)
        pq_m = compute_ood_metrics(scores_test[det_name], scores_pq_test[det_name], tau)

        # Sensitivity at 99%, 95%, 90% val/ ID retention
        sens = {}
        for pct in (99, 95, 90):
            t_p = float(np.mean([np.percentile(scores_val[det_name][val_folds != k], pct) for k in range(5)]))
            sens[f"id_ret_{pct}"] = {
                "id_frr": round(float((scores_test[det_name] > t_p).mean()), 4),
                "ood_det_rate": round(float((scores_ood_test[det_name] > t_p).mean()), 4),
            }

        detector_results[det_name] = {
            "threshold_val95": round(tau, 4),
            "unsupported_crop": unsup_m,
            "selective_id": sel_m,
            "poor_quality_ood_only": pq_m,
            "sensitivity": sens,
        }

    # Separate Image Quality Gate evaluation on test/ vs poor_quality ood_test/
    id_blurs, id_lumas = compute_quality_metrics([os.path.join(_REPO_ROOT, r["original_image_path"]) for r in test_rows])
    pq_blurs, pq_lumas = compute_quality_metrics([os.path.join(_REPO_ROOT, r["image_path"]) for r in pq_test_rows])
    id_q_fail = (id_blurs < 35.0) | (id_lumas < 35.0) | (id_lumas > 225.0)
    pq_q_fail = (pq_blurs < 35.0) | (pq_lumas < 35.0) | (pq_lumas > 225.0)
    quality_gate = {
        "thresholds": {"blur_min": 35.0, "luma_min": 35.0, "luma_max": 225.0},
        "poor_quality_rejection_rate": round(float(pq_q_fail.mean()), 4),
        "clean_id_false_rejection_rate": round(float(id_q_fail.mean()), 4),
        "by_degradation": {
            deg: round(float(pq_q_fail[[i for i, r in enumerate(pq_test_rows) if r["degradation_type"] == deg]].mean()), 4)
            for deg in ("blur", "dark", "overexposed")
        },
    }

    # Plots
    crop_out = os.path.join(E5_OUT_DIR, crop)
    os.makedirs(crop_out, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 6))
    y_bin = np.concatenate([np.zeros(len(test_rows)), np.ones(len(ood_test_rows))])
    for det_name in ("MSP", "Energy_Raw", "Energy_T", "Mahalanobis", "Combined"):
        s_bin = np.concatenate([scores_test[det_name], scores_ood_test[det_name]])
        fpr, tpr, _ = roc_curve(y_bin, s_bin)
        auc_v = detector_results[det_name]["unsupported_crop"]["auroc"]
        ax.plot(fpr, tpr, label=f"{det_name} (AUROC={auc_v:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax.set_xlabel("False Positive Rate (Clean ID Rejected)")
    ax.set_ylabel("True Positive Rate (Unsupported Crop Detected)")
    ax.set_title(f"{crop.title()} — OOD ROC Curve (Unsupported Crops)")
    ax.legend(loc="lower right", fontsize=8)
    plt.tight_layout()
    fig.savefig(os.path.join(crop_out, "ood_roc_unsupported_crop.png"), dpi=150)
    plt.close(fig)

    return {
        "crop": crop,
        "frozen_checkpoint": os.path.relpath(cfg_info["ckpt"], _REPO_ROOT),
        "temperature": temp_val,
        "train_samples": len(train_rows),
        "val_samples": len(val_rows),
        "val_fold_counts": [int((val_folds == k).sum()) for k in range(5)],
        "test_samples": len(test_rows),
        "ood_val_unsupported_samples": len(ood_val_rows),
        "ood_test_unsupported_samples": len(ood_test_rows),
        "ood_test_poor_quality_samples": len(pq_test_rows),
        "mahalanobis_lw_shrinkage": round(maha_params["lw_shrinkage"], 4),
        "mahalanobis_cv_auroc_by_cov": prec_cv_aurocs,
        "selected_covariance": best_prec_name,
        "energy_cv_auroc": energy_cv,
        "selected_energy_for_fusion": best_energy_name,
        "fusion_cv_auroc_by_w": fusion_cv,
        "selected_fusion_w": best_w,
        "detectors": detector_results,
        "quality_gate": quality_gate,
    }


def main() -> None:
    os.makedirs(E5_OUT_DIR, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with open(os.path.join(E5_DATA_DIR, "unsupported_crop_manifest.csv"), "r", encoding="utf-8") as f:
        unsup_rows = list(csv.DictReader(f))
    with open(os.path.join(E5_DATA_DIR, "poor_quality_manifest.csv"), "r", encoding="utf-8") as f:
        pq_rows = list(csv.DictReader(f))

    summary = {}
    for crop in ("cotton", "groundnut"):
        res = evaluate_crop(crop, device, unsup_rows, pq_rows)
        summary[crop] = res
        print(f"=== {crop.upper()} E5-A ===", flush=True)
        for det in ("MSP", "Energy_Raw", "Energy_T", "Mahalanobis", "Combined"):
            u = res["detectors"][det]["unsupported_crop"]
            s = res["detectors"][det]["selective_id"]
            print(f"  {det:12s} | AUROC={u['auroc']:.4f} AUPR={u['aupr_ood']:.4f} FPR@95={u['fpr_at_95tpr']:.4f} ID_FRR={u['id_false_rejection_rate']:.4f} OOD_DR={u['ood_detection_rate']:.4f} | SelAcc={s['selective_acc']:.4f} Cov={s['coverage']:.4f} AURC={s['aurc']:.4f}", flush=True)
        print("  QUALITY_GATE:", res["quality_gate"], flush=True)

    with open(os.path.join(E5_OUT_DIR, "e5_evaluation_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("E5_EVALUATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
