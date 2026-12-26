"""Standalone inference wrapper reading exclusively from E5-B5 exported artifacts.

Does not modify or depend on ml/inference/predictor.py or FastAPI routes.
"""

import json
import os
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageOps
from torchvision import models, transforms
from torchvision.transforms import InterpolationMode

from ml.experiments.e5b1.blur_metrics import compute_all_quality_metrics_from_image


def build_eval_transform(prep: dict) -> transforms.Compose:
    interp = InterpolationMode.BILINEAR if prep.get("interpolation", "BILINEAR") == "BILINEAR" else InterpolationMode.BICUBIC
    return transforms.Compose([
        transforms.Resize(int(prep["resize_short_side"]), interpolation=interp),
        transforms.CenterCrop(int(prep["crop_size"])),
        transforms.ToTensor(),
        transforms.Normalize(mean=prep["normalize_mean"], std=prep["normalize_std"]),
    ])


def _build_efficientnet_b0(num_classes: int) -> nn.Module:
    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, num_classes)
    return model


def _build_mobilenet_v3_small(num_classes: int) -> nn.Module:
    model = models.mobilenet_v3_small(weights=None)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)
    return model


class ExportedReliabilityBundle:
    """Loads frozen E5-B5 exported artifacts and runs CPU/GPU parity inference."""

    def __init__(self, artifacts_dir: str, device: str = "cpu") -> None:
        if not os.path.isdir(artifacts_dir):
            raise FileNotFoundError(f"Artifacts directory not found: {artifacts_dir}")
        self.artifacts_dir = artifacts_dir
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")

        self.quality_cfg = self._load_json(os.path.join(artifacts_dir, "configs", "quality_gate_e5b1_config.json"))
        self.gate_cfg = self._load_json(os.path.join(artifacts_dir, "configs", "crop_gate_e5b2_config.json"))
        self.gate_model = self._load_model(self.gate_cfg, is_gate=True)
        self.gate_tf = build_eval_transform(self.gate_cfg["preprocessing"])

        self.disease_cfgs: Dict[str, dict] = {}
        self.disease_models: Dict[str, nn.Module] = {}
        self.disease_tfs: Dict[str, transforms.Compose] = {}
        self.ood_cfgs: Dict[str, dict] = {}
        self.ood_arrays: Dict[str, dict] = {}

        for crop, cfg_name in [("cotton", "cotton_e3a_config.json"), ("groundnut", "groundnut_e4_config.json")]:
            cfg = self._load_json(os.path.join(artifacts_dir, "configs", cfg_name))
            self.disease_cfgs[crop] = cfg
            self.disease_models[crop] = self._load_model(cfg, is_gate=False)
            self.disease_tfs[crop] = build_eval_transform(cfg["preprocessing"])

            ood_cfg = self._load_json(os.path.join(artifacts_dir, "ood", f"{crop}_e5_ood_config.json"))
            npz_path = os.path.join(artifacts_dir, ood_cfg["params_npz"])
            if not os.path.exists(npz_path):
                raise FileNotFoundError(f"Missing OOD params file: {npz_path}")
            npz = np.load(npz_path)
            self.ood_cfgs[crop] = ood_cfg
            self.ood_arrays[crop] = {
                "means": np.asarray(npz["means"], dtype=np.float64),
                "precision": np.asarray(npz["precision_diag_0_01"], dtype=np.float64),
            }

    @staticmethod
    def _load_json(path: str) -> dict:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing config file: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_model(self, cfg: dict, is_gate: bool) -> nn.Module:
        ckpt_path = os.path.join(self.artifacts_dir, cfg["checkpoint_relpath"])
        if not os.path.exists(ckpt_path):
            raise FileNotFoundError(f"Missing checkpoint: {ckpt_path}")
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        if list(ckpt.get("class_names", [])) != list(cfg["class_names"]):
            raise ValueError("Checkpoint class_names mismatch with config.")
        model = (
            _build_mobilenet_v3_small(cfg["num_classes"])
            if is_gate
            else _build_efficientnet_b0(cfg["num_classes"])
        ).to(self.device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        return model

    def check_quality(self, rgb_image: Image.Image, target_crop: str) -> dict:
        rgb = ImageOps.exif_transpose(rgb_image).convert("RGB")
        qm = compute_all_quality_metrics_from_image(rgb)
        blur_min = float(self.quality_cfg["blur_min_by_crop"][target_crop])
        luma_min = float(self.quality_cfg["luma_min"])
        luma_max = float(self.quality_cfg["luma_max"])
        passed = (qm["laplacian_var"] >= blur_min) and (luma_min <= qm["mean_luma"] <= luma_max)
        return {**qm, "blur_min": blur_min, "passed": bool(passed)}

    def predict_gate(self, rgb_image: Image.Image) -> dict:
        rgb = ImageOps.exif_transpose(rgb_image).convert("RGB")
        x = self.gate_tf(rgb).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = self.gate_model(x).squeeze(0).cpu()
            probs = F.softmax(logits / float(self.gate_cfg["temperature"]), dim=0).numpy()
        idx = int(np.argmax(probs))
        return {
            "predicted_class": self.gate_cfg["class_names"][idx],
            "confidence": float(probs[idx]),
            "probs": probs,
            "logits": logits.numpy(),
        }

    def predict_disease_and_ood(self, rgb_image: Image.Image, crop: str) -> dict:
        rgb = ImageOps.exif_transpose(rgb_image).convert("RGB")
        cfg = self.disease_cfgs[crop]
        model = self.disease_models[crop]
        x = self.disease_tfs[crop](rgb).unsqueeze(0).to(self.device)
        with torch.no_grad():
            emb = model.avgpool(model.features(x)).flatten(1)
            logits = model.classifier(emb).squeeze(0).cpu()
            temp = float(cfg["temperature"])
            probs = F.softmax(logits / temp, dim=0).numpy()

        emb_np = emb.squeeze(0).cpu().numpy().astype(np.float64)
        logits_np = logits.numpy().astype(np.float64)

        # Energy_T
        energy_t = float((-temp * torch.logsumexp(logits / temp, dim=0)).item())

        # Mahalanobis (diag_0.01)
        means = self.ood_arrays[crop]["means"]
        prec = self.ood_arrays[crop]["precision"]
        dists = []
        for c in range(means.shape[0]):
            diff = emb_np - means[c]
            dists.append(float(diff @ prec @ diff))
        maha = min(dists)

        ocfg = self.ood_cfgs[crop]
        w = float(ocfg["selected_w"])
        combined = w * ((energy_t - ocfg["e_center"]) / ocfg["e_scale"]) + (1.0 - w) * (
            (maha - ocfg["m_center"]) / ocfg["m_scale"]
        )
        ood_reject = combined > float(ocfg["threshold_val95"])

        idx = int(np.argmax(probs))
        return {
            "predicted_class": cfg["class_names"][idx],
            "confidence": float(probs[idx]),
            "probs": probs,
            "logits": logits_np,
            "embedding": emb_np,
            "energy_t": energy_t,
            "mahalanobis": maha,
            "combined_ood_score": float(combined),
            "ood_rejected": bool(ood_reject),
        }
