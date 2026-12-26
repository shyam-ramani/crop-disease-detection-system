"""Isolated, fail-closed 5-stage Crop Health Reliability Pipeline (E5-B5.5).

Exclusively under ml/experiments/e5b2/; does not modify FastAPI, backend,
frontend, Member 2 code, or original checkpoints/configs.
"""

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional, Union

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageOps
from torchvision import models, transforms
from torchvision.transforms import InterpolationMode

from ml.experiments.e5b1.blur_metrics import compute_all_quality_metrics_from_image
from ml.experiments.e5b2.calibrate_gate_abstention import apply_abstention_policy

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DEFAULT_ARTIFACTS_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")
DEFAULT_GATE_CONFIG_REL = os.path.join("configs", "crop_gate_e5b2_calibrated_v2_config.json")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _build_eval_transform(prep: dict) -> transforms.Compose:
    interp = InterpolationMode.BILINEAR if prep.get("interpolation", "BILINEAR") == "BILINEAR" else InterpolationMode.BICUBIC
    return transforms.Compose([
        transforms.Resize(int(prep["resize_short_side"]), interpolation=interp),
        transforms.CenterCrop(int(prep["crop_size"])),
        transforms.ToTensor(),
        transforms.Normalize(mean=prep["normalize_mean"], std=prep["normalize_std"]),
    ])


def _build_efficientnet_b0(num_classes: int) -> nn.Module:
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
    return model


def _build_mobilenet_v3_small(num_classes: int) -> nn.Module:
    model = models.mobilenet_v3_small(weights=None)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, num_classes)
    return model


class ReliabilityPipeline:
    """Unified fail-closed Quality -> Crop/Leaf Gate -> Disease -> OOD pipeline."""

    def __init__(
        self,
        artifacts_dir: str = DEFAULT_ARTIFACTS_DIR,
        gate_config_relpath: str = DEFAULT_GATE_CONFIG_REL,
        device: str = "cpu",
    ) -> None:
        if not os.path.isdir(artifacts_dir):
            raise FileNotFoundError(f"Artifacts directory not found: {artifacts_dir}")
        self.artifacts_dir = artifacts_dir
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")

        # Fail closed if calibrated_v2 gate config is missing or has null abstention thresholds
        gate_cfg_path = os.path.join(artifacts_dir, gate_config_relpath)
        self.gate_cfg = self._load_json(gate_cfg_path)
        if self.gate_cfg.get("abstention_threshold") is None or self.gate_cfg.get("abstention_margin_threshold") is None:
            raise ValueError("Gate config is missing calibrated abstention thresholds; refusing null fallback.")
        self.tau_conf = float(self.gate_cfg["abstention_threshold"])
        self.tau_margin = float(self.gate_cfg["abstention_margin_threshold"])

        self.quality_cfg = self._load_json(os.path.join(artifacts_dir, "configs", "quality_gate_e5b1_config.json"))
        self.gate_model = self._load_and_verify_model(self.gate_cfg, is_gate=True)
        self.gate_tf = _build_eval_transform(self.gate_cfg["preprocessing"])

        self.disease_cfgs: Dict[str, dict] = {}
        self.disease_models: Dict[str, nn.Module] = {}
        self.disease_tfs: Dict[str, transforms.Compose] = {}
        self.ood_cfgs: Dict[str, dict] = {}
        self.ood_arrays: Dict[str, dict] = {}

        for crop, cfg_name in [("cotton", "cotton_e3a_config.json"), ("groundnut", "groundnut_e4_config.json")]:
            cfg = self._load_json(os.path.join(artifacts_dir, "configs", cfg_name))
            self.disease_cfgs[crop] = cfg
            self.disease_models[crop] = self._load_and_verify_model(cfg, is_gate=False)
            self.disease_tfs[crop] = _build_eval_transform(cfg["preprocessing"])

            ood_cfg = self._load_json(os.path.join(artifacts_dir, "ood", f"{crop}_e5_ood_config.json"))
            npz_path = os.path.join(artifacts_dir, ood_cfg["params_npz"])
            if not os.path.exists(npz_path):
                raise FileNotFoundError(f"Missing OOD artifact: {npz_path}")
            if _sha256_file(npz_path) != ood_cfg["params_npz_sha256"]:
                raise ValueError(f"SHA-256 mismatch on OOD artifact: {npz_path}")

            npz = np.load(npz_path)
            self.ood_cfgs[crop] = ood_cfg
            self.ood_arrays[crop] = {
                "means": np.asarray(npz["means"], dtype=np.float64),
                "precision": np.asarray(npz["precision_diag_0_01"], dtype=np.float64),
            }

    @staticmethod
    def _load_json(path: str) -> dict:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing required config: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_and_verify_model(self, cfg: dict, is_gate: bool) -> nn.Module:
        ckpt_path = os.path.join(self.artifacts_dir, cfg["checkpoint_relpath"])
        if not os.path.exists(ckpt_path):
            raise FileNotFoundError(f"Missing checkpoint: {ckpt_path}")
        if _sha256_file(ckpt_path) != cfg["checkpoint_sha256"]:
            raise ValueError(f"Checkpoint SHA-256 verification failed: {ckpt_path}")

        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        if list(ckpt.get("class_names", [])) != list(cfg["class_names"]):
            raise ValueError(f"Class order mismatch for {cfg.get('name') or cfg.get('crop')}")

        model = (
            _build_mobilenet_v3_small(int(cfg["num_classes"]))
            if is_gate
            else _build_efficientnet_b0(int(cfg["num_classes"]))
        ).to(self.device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        return model

    def _load_rgb(self, image_or_path: Union[str, Path, Image.Image]) -> Image.Image:
        if isinstance(image_or_path, (str, Path)):
            with Image.open(image_or_path) as im:
                im.verify()
            with Image.open(image_or_path) as im:
                im.load()
                return ImageOps.exif_transpose(im).convert("RGB")
        if isinstance(image_or_path, Image.Image):
            return ImageOps.exif_transpose(image_or_path).convert("RGB")
        raise TypeError("Expected PIL.Image.Image or file path.")

    def _gate_probs(self, rgb: Image.Image) -> np.ndarray:
        x = self.gate_tf(rgb).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = self.gate_model(x).squeeze(0).cpu()
            return F.softmax(logits / float(self.gate_cfg["temperature"]), dim=0).numpy()

    def _disease_and_ood_forward(self, rgb: Image.Image, crop: str) -> Dict[str, Any]:
        cfg = self.disease_cfgs[crop]
        model = self.disease_models[crop]
        x = self.disease_tfs[crop](rgb).unsqueeze(0).to(self.device)
        with torch.no_grad():
            emb = model.avgpool(model.features(x)).flatten(1)
            logits = model.classifier(emb).squeeze(0).cpu()
        return {
            "emb": emb.squeeze(0).cpu().numpy().astype(np.float64),
            "logits": logits,
            "temp": float(cfg["temperature"]),
        }

    def predict(self, image_or_path: Union[str, Path, Image.Image], target_crop: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        if target_crop not in ("cotton", "groundnut"):
            return {
                "status": "INTERNAL_ERROR",
                "target_crop": target_crop,
                "detected_crop": None,
                "rejection_reason": f"Unsupported target_crop '{target_crop}'.",
                "quality_flags": None,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        try:
            rgb = self._load_rgb(image_or_path)
        except Exception as exc:
            return {
                "status": "INTERNAL_ERROR",
                "target_crop": target_crop,
                "detected_crop": None,
                "rejection_reason": f"Invalid or corrupted image: {type(exc).__name__}",
                "quality_flags": None,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        # Stage 1: Image Quality Gate
        qm = compute_all_quality_metrics_from_image(rgb)
        blur_min = float(self.quality_cfg["blur_min_by_crop"][target_crop])
        luma_min = float(self.quality_cfg["luma_min"])
        luma_max = float(self.quality_cfg["luma_max"])
        q_passed = (qm["laplacian_var"] >= blur_min) and (luma_min <= qm["mean_luma"] <= luma_max)
        q_flags = {**qm, "blur_min": blur_min, "luma_min": luma_min, "luma_max": luma_max, "passed": bool(q_passed)}
        if not q_passed:
            return {
                "status": "REJECTED_QUALITY",
                "target_crop": target_crop,
                "detected_crop": None,
                "rejection_reason": "Image failed quality gate (blur or lighting out of bounds).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": False,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        # Stage 2: Calibrated Crop/Leaf Gate
        try:
            gate_probs = self._gate_probs(rgb)
            gate_res = apply_abstention_policy(gate_probs, self.gate_cfg["class_names"], self.tau_conf, self.tau_margin)
        except Exception as exc:
            return {
                "status": "INTERNAL_ERROR",
                "target_crop": target_crop,
                "detected_crop": None,
                "rejection_reason": f"Gate inference failure: {exc}",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        det_crop = str(gate_res["predicted_class"])
        if gate_res["abstained"]:
            return {
                "status": "REJECTED_LOW_GATE_MARGIN",
                "target_crop": target_crop,
                "detected_crop": "uncertain",
                "gate_confidence": round(float(gate_res["confidence"]), 4),
                "gate_margin": round(float(gate_res["margin"]), 4),
                "rejection_reason": f"Ambiguous crop/leaf gate prediction (margin {gate_res['margin']:.4f} < {self.tau_margin:.2f}).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        if det_crop == "non_plant":
            return {
                "status": "REJECTED_NON_PLANT",
                "target_crop": target_crop,
                "detected_crop": det_crop,
                "gate_confidence": round(float(gate_res["confidence"]), 4),
                "gate_margin": round(float(gate_res["margin"]), 4),
                "rejection_reason": "Uploaded image was classified as non-plant.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": False,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        expected_gate_cls = f"{target_crop}_leaf"
        if det_crop != expected_gate_cls:
            return {
                "status": "REJECTED_UNSUPPORTED_CROP",
                "target_crop": target_crop,
                "detected_crop": det_crop,
                "gate_confidence": round(float(gate_res["confidence"]), 4),
                "gate_margin": round(float(gate_res["margin"]), 4),
                "rejection_reason": f"Detected '{det_crop}' instead of expected '{expected_gate_cls}'.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        # Stage 3 & 4: Disease Classification + Combined Energy_T + Mahalanobis OOD
        try:
            fwd = self._disease_and_ood_forward(rgb, target_crop)
            logits = fwd["logits"]
            temp = float(fwd["temp"])
            emb_np = fwd["emb"]
            probs = F.softmax(logits / temp, dim=0).numpy()
            if not np.all(np.isfinite(probs)) or abs(float(np.sum(probs)) - 1.0) > 1e-3:
                raise ValueError("Invalid disease classifier probabilities.")

            energy_t = float((-temp * torch.logsumexp(logits / temp, dim=0)).item())
            means = self.ood_arrays[target_crop]["means"]
            prec = self.ood_arrays[target_crop]["precision"]
            maha = min(float((emb_np - means[c]) @ prec @ (emb_np - means[c])) for c in range(means.shape[0]))

            ocfg = self.ood_cfgs[target_crop]
            w = float(ocfg["selected_w"])
            combined = w * ((energy_t - ocfg["e_center"]) / ocfg["e_scale"]) + (1.0 - w) * (
                (maha - ocfg["m_center"]) / ocfg["m_scale"]
            )
            if not (np.isfinite(energy_t) and np.isfinite(maha) and np.isfinite(combined)):
                raise ValueError("Non-finite OOD score computed.")
            tau_ood = float(ocfg["threshold_val95"])
            ood_rejected = combined > tau_ood
        except Exception as exc:
            return {
                "status": "INTERNAL_ERROR",
                "target_crop": target_crop,
                "detected_crop": det_crop,
                "rejection_reason": f"Disease/OOD inference failure: {exc}",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        ood_info = {
            "energy_t": round(energy_t, 4),
            "mahalanobis": round(maha, 4),
            "combined_score": round(float(combined), 4),
            "threshold": round(tau_ood, 4),
            "rejected": bool(ood_rejected),
        }

        if ood_rejected:
            return {
                "status": "REJECTED_OOD",
                "target_crop": target_crop,
                "detected_crop": det_crop,
                "gate_confidence": round(float(gate_res["confidence"]), 4),
                "gate_margin": round(float(gate_res["margin"]), 4),
                "rejection_reason": f"Input flagged as out-of-distribution (score {combined:.4f} > {tau_ood:.4f}).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": ood_info,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        cfg = self.disease_cfgs[target_crop]
        top_idxs = np.argsort(-probs)[:3]
        top_3 = [{"class": cfg["class_names"][int(i)], "confidence": round(float(probs[i]), 4)} for i in top_idxs]
        best_conf = float(top_3[0]["confidence"])
        low_conf = best_conf < float(cfg.get("low_confidence_threshold", 0.70))

        return {
            "status": "ACCEPTED",
            "target_crop": target_crop,
            "detected_crop": det_crop,
            "gate_confidence": round(float(gate_res["confidence"]), 4),
            "gate_margin": round(float(gate_res["margin"]), 4),
            "rejection_reason": None,
            "quality_flags": q_flags,
            "disease_prediction": {
                "predicted_class": top_3[0]["class"],
                "confidence": best_conf,
                "low_confidence": bool(low_conf),
                "top_3": top_3,
                "confidence_note": "Calibrated model confidence (temperature-scaled); not disease severity or guaranteed correctness.",
            },
            "ood_metrics": ood_info,
            "requires_expert_review": bool(low_conf),
            "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
