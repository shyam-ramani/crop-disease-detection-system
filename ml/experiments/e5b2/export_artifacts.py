"""Export standalone, reproducible frozen inference artifacts for E5-B5.

Copies frozen checkpoints without modifying originals and exports verified
configurations, class mappings, preprocessing specs, OOD Mahalanobis/Energy
parameters, and E5-B1 Quality Gate thresholds under:
  ml/experiments/e5b2/inference_artifacts/
"""

import csv
import hashlib
import json
import os
import shutil
import sys

import numpy as np
import torch

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.train_e1 import build_efficientnet_b0
from ml.experiments.e5.run_e5 import extract_embeddings_and_logits, fit_mahalanobis_params

ARTIFACTS_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")

PREPROCESSING_SPEC = {
    "exif_transpose": True,
    "color_mode": "RGB",
    "crop_strategy": "CenterCrop",
    "resize_short_side": 256,
    "interpolation": "BILINEAR",
    "crop_size": 224,
    "normalize_mean": [0.485, 0.456, 0.406],
    "normalize_std": [0.229, 0.224, 0.225],
}

SOURCE_CHECKPOINTS = {
    "cotton_e3a": os.path.join(
        _REPO_ROOT, "ml", "experiments", "e3", "outputs", "e3a_label_smoothing", "cotton", "cotton_efficientnet_b0_e3a_best.pt"
    ),
    "groundnut_e4": os.path.join(
        _REPO_ROOT, "ml", "experiments", "e4", "outputs", "groundnut", "groundnut_efficientnet_b0_e4_best.pt"
    ),
    "crop_gate_e5b2_weighted": os.path.join(
        _REPO_ROOT, "ml", "experiments", "e5b2", "outputs", "weighted", "mobilenet_v3_small_gate_weighted_best.pt"
    ),
}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def export_all() -> dict:
    ckpt_out_dir = os.path.join(ARTIFACTS_DIR, "checkpoints")
    cfg_out_dir = os.path.join(ARTIFACTS_DIR, "configs")
    ood_out_dir = os.path.join(ARTIFACTS_DIR, "ood")
    os.makedirs(ckpt_out_dir, exist_ok=True)
    os.makedirs(cfg_out_dir, exist_ok=True)
    os.makedirs(ood_out_dir, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load verified experiment summaries
    with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e3", "outputs", "e3a_label_smoothing", "cotton", "evaluation.json"), "r", encoding="utf-8") as f:
        e3a_eval = json.load(f)
    with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e4", "outputs", "groundnut", "evaluation.json"), "r", encoding="utf-8") as f:
        e4_eval = json.load(f)
    with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "outputs", "e5b2_gate_comparison.json"), "r", encoding="utf-8") as f:
        gate_eval = json.load(f)
    with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e5b1", "outputs", "e5b1_evaluation_summary.json"), "r", encoding="utf-8") as f:
        e5b1_eval = json.load(f)

    # Copy frozen checkpoints safely & record hashes
    exported_ckpts = {}
    for key, src in SOURCE_CHECKPOINTS.items():
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing source checkpoint: {src}")
        dst = os.path.join(ckpt_out_dir, os.path.basename(src))
        shutil.copy2(src, dst)
        src_sha = sha256_file(src)
        dst_sha = sha256_file(dst)
        if src_sha != dst_sha:
            raise RuntimeError(f"SHA-256 mismatch copying {key}")
        exported_ckpts[key] = {
            "source_path": os.path.relpath(src, _REPO_ROOT),
            "exported_path": os.path.relpath(dst, _REPO_ROOT),
            "sha256": dst_sha,
        }

    # Verify temperatures against expected values
    cot_T = float(e3a_eval["temperature"])
    gnd_T = float(e4_eval["temperature"])
    gate_T = float(gate_eval["weighted"]["temperature_val_only"])
    assert abs(cot_T - 0.6496) < 1e-6, f"Unexpected Cotton E3-A T={cot_T}"
    assert abs(gnd_T - 0.8007) < 1e-6, f"Unexpected Groundnut E4 T={gnd_T}"
    assert abs(gate_T - 1.6212) < 1e-6, f"Unexpected Gate T={gate_T}"

    # Export classifier configs
    cot_ckpt = torch.load(SOURCE_CHECKPOINTS["cotton_e3a"], map_location="cpu", weights_only=False)
    gnd_ckpt = torch.load(SOURCE_CHECKPOINTS["groundnut_e4"], map_location="cpu", weights_only=False)
    gate_ckpt = torch.load(SOURCE_CHECKPOINTS["crop_gate_e5b2_weighted"], map_location="cpu", weights_only=False)

    cot_cfg = {
        "crop": "cotton",
        "experiment": "E3-A",
        "arch": "efficientnet_b0",
        "num_classes": len(cot_ckpt["class_names"]),
        "class_names": list(cot_ckpt["class_names"]),
        "temperature": cot_T,
        "low_confidence_threshold": 0.70,
        "checkpoint_relpath": os.path.join("checkpoints", os.path.basename(SOURCE_CHECKPOINTS["cotton_e3a"])),
        "checkpoint_sha256": exported_ckpts["cotton_e3a"]["sha256"],
        "preprocessing": PREPROCESSING_SPEC,
    }
    gnd_cfg = {
        "crop": "groundnut",
        "experiment": "E4",
        "arch": "efficientnet_b0",
        "num_classes": len(gnd_ckpt["class_names"]),
        "class_names": list(gnd_ckpt["class_names"]),
        "temperature": gnd_T,
        "low_confidence_threshold": 0.70,
        "checkpoint_relpath": os.path.join("checkpoints", os.path.basename(SOURCE_CHECKPOINTS["groundnut_e4"])),
        "checkpoint_sha256": exported_ckpts["groundnut_e4"]["sha256"],
        "preprocessing": PREPROCESSING_SPEC,
    }
    gate_cfg = {
        "name": "crop_leaf_gate",
        "experiment": "E5-B2",
        "variant": "weighted",
        "arch": "mobilenet_v3_small",
        "num_classes": len(gate_ckpt["class_names"]),
        "class_names": list(gate_ckpt["class_names"]),
        "temperature": gate_T,
        "abstention_threshold": None,
        "abstention_status": "NOT_CALIBRATED_IN_E5B2_BLOCKER_FOR_ABSTENTION",
        "checkpoint_relpath": os.path.join("checkpoints", os.path.basename(SOURCE_CHECKPOINTS["crop_gate_e5b2_weighted"])),
        "checkpoint_sha256": exported_ckpts["crop_gate_e5b2_weighted"]["sha256"],
        "preprocessing": PREPROCESSING_SPEC,
    }

    qg_cfg = {
        "name": "image_quality_gate",
        "experiment": "E5-B1",
        "resolution": "224x224",
        "blur_metric": "laplacian_var_float64",
        "operating_point": "val_p2",
        "luma_min": 35.0,
        "luma_max": 225.0,
        "blur_min_by_crop": {
            "cotton": float(e5b1_eval["cotton"]["quality_gate_224"]["metrics"]["laplacian_var"]["operating_points"]["val_p2"]["threshold"]),
            "groundnut": float(e5b1_eval["groundnut"]["quality_gate_224"]["metrics"]["laplacian_var"]["operating_points"]["val_p2"]["threshold"]),
        },
        "preprocessing": PREPROCESSING_SPEC,
    }

    for fname, obj in [
        ("cotton_e3a_config.json", cot_cfg),
        ("groundnut_e4_config.json", gnd_cfg),
        ("crop_gate_e5b2_config.json", gate_cfg),
        ("quality_gate_e5b1_config.json", qg_cfg),
    ]:
        with open(os.path.join(cfg_out_dir, fname), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2)

    # Export Mahalanobis + Energy_T OOD artifacts (fit on train/ only, exact E5-A/E5-B1 params)
    for crop, ckpt_key, temp_v in [("cotton", "cotton_e3a", cot_T), ("groundnut", "groundnut_e4", gnd_T)]:
        ckpt = torch.load(SOURCE_CHECKPOINTS[ckpt_key], map_location=device, weights_only=False)
        cls_names = list(ckpt["class_names"])
        cls_to_idx = {c: i for i, c in enumerate(cls_names)}
        model = build_efficientnet_b0(len(cls_names)).to(device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        meta_csv = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
        with open(meta_csv, "r", encoding="utf-8") as f:
            tr_rows = [r for r in csv.DictReader(f) if r["split"] == "train"]
        tr_paths = [os.path.join(_REPO_ROOT, r["original_image_path"]) for r in tr_rows]
        tr_labels = np.array([cls_to_idx[r["unified_class"]] for r in tr_rows])

        tr_feats, _ = extract_embeddings_and_logits(model, tr_paths, device)
        maha_params = fit_mahalanobis_params(tr_feats, tr_labels, len(cls_names))

        npz_path = os.path.join(ood_out_dir, f"{crop}_e5_ood_params.npz")
        np.savez(
            npz_path,
            means=maha_params["means"],
            precision_diag_0_01=maha_params["precs_diag"]["diag_0.01"],
        )

        fusion_cal = e5b1_eval[crop]["fusion_calibration"]["zscore"]
        ood_cfg = {
            "crop": crop,
            "method": "Combined_Energy_T_Mahalanobis_ZScore",
            "selected_covariance": "diag_0.01",
            "temperature": temp_v,
            "selected_w": float(fusion_cal["selected_w"]),
            "e_center": float(fusion_cal["e_center"]),
            "e_scale": float(fusion_cal["e_scale"]),
            "m_center": float(fusion_cal["m_center"]),
            "m_scale": float(fusion_cal["m_scale"]),
            "threshold_val95": float(fusion_cal["threshold_val95"]),
            "params_npz": os.path.relpath(npz_path, ARTIFACTS_DIR),
            "params_npz_sha256": sha256_file(npz_path),
            "train_samples_used": len(tr_rows),
        }
        with open(os.path.join(ood_out_dir, f"{crop}_e5_ood_config.json"), "w", encoding="utf-8") as f:
            json.dump(ood_cfg, f, indent=2)

    # Master manifest with SHA-256 of every exported file
    all_files = []
    for dp, _, fns in os.walk(ARTIFACTS_DIR):
        for fn in sorted(fns):
            if fn == "manifest.json":
                continue
            fp = os.path.join(dp, fn)
            all_files.append({
                "relpath": os.path.relpath(fp, ARTIFACTS_DIR).replace("\\", "/"),
                "bytes": os.path.getsize(fp),
                "sha256": sha256_file(fp),
            })

    manifest = {
        "experiment": "E5-B5",
        "source_checkpoints": exported_ckpts,
        "exported_files": all_files,
    }
    with open(os.path.join(ARTIFACTS_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"E5B5_EXPORT_COMPLETE: {len(all_files)} artifacts exported.", flush=True)
    return manifest


if __name__ == "__main__":
    export_all()
