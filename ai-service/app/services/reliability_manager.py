"""Lifecycle-managed, fail-closed 5-stage reliability pipeline for FastAPI v2."""

import json
import logging
import os
import threading
import time
from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageOps
from torchvision import models, transforms
from torchvision.transforms import InterpolationMode

from app.services.quality import compute_224_quality_metrics_numpy
from app.utils.artifacts import is_out_of_memory, load_checkpoint, resolve_contained_path, resolve_device, sha256_file

logger = logging.getLogger("ai_service.reliability")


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


def apply_gate_abstention(probs: np.ndarray, class_names: List[str], tau_conf: float, tau_margin: float) -> Dict[str, Any]:
    if probs.ndim != 1 or len(probs) != len(class_names):
        raise ValueError("Invalid gate probability vector shape.")
    if not np.all(np.isfinite(probs)) or np.any(probs < 0.0) or abs(float(np.sum(probs)) - 1.0) > 1e-3:
        raise ValueError("Invalid gate probability values.")

    order = np.argsort(-probs)
    top1, top2 = int(order[0]), int(order[1])
    p_max = float(probs[top1])
    margin = float(probs[top1] - probs[top2])
    abstained = (p_max < tau_conf) or (margin < tau_margin)
    return {
        "predicted_class": "uncertain" if abstained else class_names[top1],
        "confidence": p_max,
        "margin": margin,
        "abstained": bool(abstained),
    }


REQUIRED_GATE_CLASSES = {"cotton_leaf", "groundnut_leaf", "non_plant"}


class ReliabilityManager:
    """Loads, SHA-256 verifies, and thread-safely executes the 5-stage v2 pipeline."""

    def __init__(
        self,
        artifacts_dir: str,
        gate_config_relpath: str,
        device_pref: str = "auto",
    ) -> None:
        self.artifacts_dir = artifacts_dir
        self.gate_config_relpath = gate_config_relpath
        self.device = resolve_device(device_pref)
        self._torch_device = torch.device(self.device)
        self._lock = threading.Lock()

        self.ready: bool = False
        self.error: Optional[str] = None
        self.quality_cfg: Dict[str, Any] = {}
        self.gate_cfg: Dict[str, Any] = {}
        self.gate_model: Optional[nn.Module] = None
        self.gate_tf: Optional[transforms.Compose] = None
        self.tau_conf: float = 0.0
        self.tau_margin: float = 0.0

        self.disease_cfgs: Dict[str, dict] = {}
        self.disease_models: Dict[str, nn.Module] = {}
        self.disease_tfs: Dict[str, transforms.Compose] = {}
        self.ood_cfgs: Dict[str, dict] = {}
        self.ood_arrays: Dict[str, dict] = {}

    def model_versions(self, crop: Optional[str] = None) -> Dict[str, str]:
        versions = {
            "quality_gate": "e5b1_v1",
            "crop_gate": f"e5b2_{self.gate_cfg.get('variant', 'weighted')}_{self.gate_cfg.get('config_version', 'calibrated_v2')}",
            "ood": "e5a_combined_w050",
        }
        if crop in ("cotton", "groundnut"):
            versions["disease"] = "cotton_e3a" if crop == "cotton" else "groundnut_e4"
        return versions

    def _resolve_contained_path(self, rel_path: str) -> str:
        return resolve_contained_path(self.artifacts_dir, rel_path)

    @staticmethod
    def _load_json(path: str) -> dict:
        if not os.path.exists(path):
            raise FileNotFoundError("Required reliability config missing.")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_and_verify_model(self, cfg: dict, is_gate: bool) -> nn.Module:
        ckpt_path = self._resolve_contained_path(cfg["checkpoint_relpath"])
        if not os.path.exists(ckpt_path):
            raise FileNotFoundError("Required checkpoint missing.")
        if sha256_file(ckpt_path) != cfg["checkpoint_sha256"]:
            raise ValueError("Checkpoint SHA-256 verification failed.")
        ckpt = load_checkpoint(ckpt_path, self._torch_device)
        if list(ckpt.get("class_names", [])) != list(cfg["class_names"]):
            raise ValueError("Checkpoint class_names mismatch.")
        if len(set(cfg["class_names"])) != int(cfg["num_classes"]):
            raise ValueError("Config num_classes does not match class_names.")
        model = (
            _build_mobilenet_v3_small(int(cfg["num_classes"]))
            if is_gate
            else _build_efficientnet_b0(int(cfg["num_classes"]))
        ).to(self._torch_device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        return model

    def load_all(self) -> None:
        try:
            if not os.path.isdir(self.artifacts_dir):
                raise FileNotFoundError("Artifacts directory missing.")

            self.gate_cfg = self._load_json(self._resolve_contained_path(self.gate_config_relpath))
            if self.gate_cfg.get("abstention_threshold") is None or self.gate_cfg.get("abstention_margin_threshold") is None:
                raise ValueError("Missing calibrated gate abstention thresholds.")
            self.tau_conf = float(self.gate_cfg["abstention_threshold"])
            self.tau_margin = float(self.gate_cfg["abstention_margin_threshold"])

            self.quality_cfg = self._load_json(self._resolve_contained_path(os.path.join("configs", "quality_gate_e5b1_config.json")))
            if not REQUIRED_GATE_CLASSES.issubset(self.gate_cfg["class_names"]):
                raise ValueError("Gate config is missing a required class.")
            self.gate_model = self._load_and_verify_model(self.gate_cfg, is_gate=True)
            self.gate_tf = _build_eval_transform(self.gate_cfg["preprocessing"])

            for crop, cfg_name in [("cotton", "cotton_e3a_config.json"), ("groundnut", "groundnut_e4_config.json")]:
                cfg = self._load_json(self._resolve_contained_path(os.path.join("configs", cfg_name)))
                if cfg.get("crop") != crop:
                    raise ValueError("Disease config crop mismatch.")
                self.disease_cfgs[crop] = cfg
                self.disease_models[crop] = self._load_and_verify_model(cfg, is_gate=False)
                self.disease_tfs[crop] = _build_eval_transform(cfg["preprocessing"])

                ood_cfg = self._load_json(self._resolve_contained_path(os.path.join("ood", f"{crop}_e5_ood_config.json")))
                npz_path = self._resolve_contained_path(ood_cfg["params_npz"])
                if not os.path.exists(npz_path):
                    raise FileNotFoundError("Required OOD artifact missing.")
                if sha256_file(npz_path) != ood_cfg["params_npz_sha256"]:
                    raise ValueError("OOD artifact SHA-256 verification failed.")
                with np.load(npz_path) as npz:
                    self.ood_arrays[crop] = {
                        "means": np.asarray(npz["means"], dtype=np.float64),
                        "precision": np.asarray(npz["precision_diag_0_01"], dtype=np.float64),
                    }
                if ood_cfg.get("crop") != crop or self.ood_arrays[crop]["means"].shape[0] != int(cfg["num_classes"]):
                    raise ValueError("OOD parameters do not match the disease model.")
                if float(ood_cfg["temperature"]) != float(cfg["temperature"]):
                    raise ValueError("OOD and disease temperatures differ.")
                self.ood_cfgs[crop] = ood_cfg

            self.ready = True
            self.error = None
            logger.info(
                "v2_pipeline_loaded device=%s cotton_sha256=%s groundnut_sha256=%s gate_sha256=%s", self.device,
                *(c["checkpoint_sha256"][:12] for c in (*self.disease_cfgs.values(), self.gate_cfg)),
            )
        except Exception as exc:
            self.unload()
            self.ready = False
            self.error = f"Reliability pipeline initialization failed ({type(exc).__name__})."
            logger.exception("Failed to initialize V2 reliability pipeline: %s", type(exc).__name__)

    def unload(self) -> None:
        self.ready = False
        self.gate_model = None
        self.disease_models.clear()
        self.ood_arrays.clear()

    def _shared_resize(self, rgb: Image.Image) -> Image.Image:
        """Resize once for all stages instead of once per stage.

        Every stage starts with the same 256 px bilinear resize, which is a no-op on an image
        that already has that size, so model inputs are bit-identical and large photos run faster.
        """
        configs = [self.gate_cfg, *self.disease_cfgs.values()]
        if all(
            c["preprocessing"]["resize_short_side"] == 256 and c["preprocessing"].get("interpolation", "BILINEAR") == "BILINEAR"
            for c in configs
        ):
            return transforms.functional.resize(rgb, 256, interpolation=InterpolationMode.BILINEAR)
        return rgb

    def _gate_probs(self, rgb: Image.Image) -> np.ndarray:
        assert self.gate_model is not None and self.gate_tf is not None
        x = self.gate_tf(rgb).unsqueeze(0).to(self._torch_device)
        with self._lock, torch.no_grad():
            logits = self.gate_model(x).squeeze(0).cpu()
            return F.softmax(logits / float(self.gate_cfg["temperature"]), dim=0).numpy()

    def _disease_and_ood_forward(self, rgb: Image.Image, crop: str) -> Dict[str, Any]:
        model = self.disease_models[crop]
        tf = self.disease_tfs[crop]
        cfg = self.disease_cfgs[crop]
        x = tf(rgb).unsqueeze(0).to(self._torch_device)
        with self._lock, torch.no_grad():
            emb = model.avgpool(model.features(x)).flatten(1)
            logits = model.classifier(emb).squeeze(0).cpu()
        return {
            "emb": emb.squeeze(0).cpu().numpy().astype(np.float64),
            "logits": logits,
            "temp": float(cfg["temperature"]),
        }

    def predict(self, rgb_image: Image.Image, target_crop: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        versions = self.model_versions(target_crop)
        if not self.ready or target_crop not in ("cotton", "groundnut"):
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "INTERNAL_ERROR",
                "detected_crop": None,
                "rejection_reason": "Reliability pipeline is unavailable or crop is unsupported.",
                "quality_flags": None,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        rgb = self._shared_resize(ImageOps.exif_transpose(rgb_image).convert("RGB"))
        qm = compute_224_quality_metrics_numpy(rgb)
        blur_min = float(self.quality_cfg["blur_min_by_crop"][target_crop])
        luma_min = float(self.quality_cfg["luma_min"])
        luma_max = float(self.quality_cfg["luma_max"])
        q_passed = (qm["laplacian_var"] >= blur_min) and (luma_min <= qm["mean_luma"] <= luma_max)
        q_flags = {**qm, "blur_min": blur_min, "luma_min": luma_min, "luma_max": luma_max, "passed": bool(q_passed)}
        if not q_passed:
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "REJECTED_QUALITY",
                "detected_crop": None,
                "rejection_reason": "Image failed quality gate (blur or lighting out of bounds).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": False,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        try:
            gate_probs = self._gate_probs(rgb)
            gate_res = apply_gate_abstention(gate_probs, self.gate_cfg["class_names"], self.tau_conf, self.tau_margin)
        except Exception as exc:
            logger.exception("v2_stage_failed stage=crop_gate crop=%s", target_crop)
            if is_out_of_memory(exc):
                raise
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "INTERNAL_ERROR",
                "detected_crop": None,
                "rejection_reason": "Crop/leaf gate inference failed.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        det_crop = str(gate_res["predicted_class"])
        g_conf = round(float(gate_res["confidence"]), 4)
        g_marg = round(float(gate_res["margin"]), 4)

        if gate_res["abstained"]:
            too_close = gate_res["margin"] < self.tau_margin
            detail = (f"margin {g_marg:.4f} < {self.tau_margin:.2f}" if too_close
                      else f"confidence {g_conf:.4f} < {self.tau_conf:.2f}")
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "REJECTED_LOW_GATE_MARGIN",
                "detected_crop": "uncertain",
                "gate_confidence": g_conf,
                "gate_margin": g_marg,
                "rejection_reason": f"Ambiguous crop/leaf gate prediction ({detail}).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        if det_crop == "non_plant":
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "REJECTED_NON_PLANT",
                "detected_crop": det_crop,
                "gate_confidence": g_conf,
                "gate_margin": g_marg,
                "rejection_reason": "Uploaded image was classified as non-plant.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": False,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        expected_cls = f"{target_crop}_leaf"
        if det_crop != expected_cls:
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "REJECTED_UNSUPPORTED_CROP",
                "detected_crop": det_crop,
                "gate_confidence": g_conf,
                "gate_margin": g_marg,
                "rejection_reason": f"Detected '{det_crop}' instead of expected '{expected_cls}'.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        try:
            fwd = self._disease_and_ood_forward(rgb, target_crop)
            logits = fwd["logits"]
            temp = float(fwd["temp"])
            emb_np = fwd["emb"]
            probs = F.softmax(logits / temp, dim=0).numpy()
            if not np.all(np.isfinite(probs)) or abs(float(np.sum(probs)) - 1.0) > 1e-3:
                raise ValueError("Invalid disease probabilities.")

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
                raise ValueError("Non-finite OOD score.")
            tau_ood = float(ocfg["threshold_val95"])
            ood_rejected = combined > tau_ood
        except Exception as exc:
            logger.exception("v2_stage_failed stage=disease_ood crop=%s", target_crop)
            if is_out_of_memory(exc):
                raise
            return {
                "success": False,
                "crop": target_crop,
                "gate_status": "INTERNAL_ERROR",
                "detected_crop": det_crop,
                "gate_confidence": g_conf,
                "gate_margin": g_marg,
                "rejection_reason": "Disease or OOD inference failed.",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": None,
                "model_versions": versions,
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
                "success": False,
                "crop": target_crop,
                "gate_status": "REJECTED_OOD",
                "detected_crop": det_crop,
                "gate_confidence": g_conf,
                "gate_margin": g_marg,
                "rejection_reason": f"Input flagged as out-of-distribution (score {combined:.4f} > {tau_ood:.4f}).",
                "quality_flags": q_flags,
                "disease_prediction": None,
                "ood_metrics": ood_info,
                "model_versions": versions,
                "requires_expert_review": True,
                "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        cfg = self.disease_cfgs[target_crop]
        top_idxs = np.argsort(-probs)[:3]
        top_3 = [{"class": cfg["class_names"][int(i)], "confidence": round(float(probs[i]), 4)} for i in top_idxs]
        best_conf = float(top_3[0]["confidence"])
        low_conf = best_conf < float(cfg.get("low_confidence_threshold", 0.70))

        return {
            "success": True,
            "crop": target_crop,
            "gate_status": "ACCEPTED",
            "detected_crop": det_crop,
            "gate_confidence": g_conf,
            "gate_margin": g_marg,
            "rejection_reason": None,
            "quality_flags": q_flags,
            "disease_prediction": {
                "predicted_class": top_3[0]["class"],
                "confidence": best_conf,
                "low_confidence": bool(low_conf),
                "raw_confidence": round(float(F.softmax(logits, dim=0)[int(top_idxs[0])]), 4),
                "top_3": top_3,
            },
            "ood_metrics": ood_info,
            "model_versions": versions,
            "requires_expert_review": bool(low_conf),
            "inference_time_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
