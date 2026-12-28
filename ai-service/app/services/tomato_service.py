"""Isolated experimental Tomato Leaf Disease predictor & conservative safety gate.

Never modifies Cotton/Groundnut predictors or ai-service/model_registry.json.
Loads ONLY the selected best_val_loss.pt checkpoint verified by SHA-256.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from typing import Any, Dict, List, Optional

import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms

from app.utils.artifacts import resolve_device, sha256_file

logger = logging.getLogger("ai_service.tomato")

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DEFAULT_TOMATO_REGISTRY = os.path.join(_REPO_ROOT, "ai-service", "tomato_registry.json")

# Separate Tomato prediction statuses (strictly isolated from Cotton/Groundnut V1).
STATUS_PROVISIONAL = "PREDICTED_PROVISIONAL"
STATUS_REVIEW = "REQUIRES_EXPERT_REVIEW"
STATUS_UNCERTAIN = "UNCERTAIN"
STATUS_UNSUPPORTED = "UNSUPPORTED_OR_UNKNOWN"

UNCERTAIN_MESSAGE = "AI prediction is uncertain. Please request expert verification."
EXPERIMENTAL_DISCLAIMER = (
    "Experimental research model (Tomato v0.1.0-experimental). "
    "Unknown-disease and non-tomato rejection are not yet validated. "
    "Do not apply pesticide or treatment based only on this result; verify with an agricultural expert."
)

PROVISIONAL_CLASSES = frozenset({"yellow_leaf_curl_virus", "septoria_leaf_spot"})
REVIEW_GATED_CLASSES = frozenset({"early_blight", "late_blight", "healthy"})
EXPERT_REVIEW_ONLY_CLASSES = frozenset({"bacterial_spot", "leaf_mold", "mosaic_virus"})


def classify_tomato_tier(class_name: str) -> str:
    if class_name in PROVISIONAL_CLASSES:
        return "provisional"
    if class_name in REVIEW_GATED_CLASSES:
        return "review_gated"
    if class_name in EXPERT_REVIEW_ONLY_CLASSES:
        return "expert_review_only"
    return "unsupported"


def apply_tomato_safety_gate(
    top_3: List[Dict[str, Any]],
    threshold: float = 0.70,
    quality_warnings: Optional[List[str]] = None,
    force_unsupported: bool = False,
) -> Dict[str, Any]:
    """Apply conservative Tomato-only prediction safety policy.

    Never returns a confirmed production diagnosis.
    """
    warnings = list(quality_warnings or [])
    if force_unsupported or not top_3:
        return {
            "prediction_status": STATUS_UNSUPPORTED,
            "class_tier": "unsupported",
            "displayable_class": None,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": (
                "This image could not be reliably matched to a supported tomato disease class. "
                "Please request expert verification."
            ),
            "decision_reasons": ["UNSUPPORTED_OR_UNKNOWN", *warnings],
            "treatment_recommendation_allowed": False,
        }

    best = top_3[0]
    best_cls = str(best["class"])
    best_conf = float(best["confidence"])
    tier = classify_tomato_tier(best_cls)
    reasons: List[str] = ["EXPERIMENTAL_MODEL", "OOD_NOT_VALIDATED"]
    if warnings:
        reasons.extend(warnings)

    if tier == "unsupported":
        return {
            "prediction_status": STATUS_UNSUPPORTED,
            "class_tier": tier,
            "displayable_class": None,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": (
                "The predicted class is not in the supported experimental Tomato class list. "
                "Please request expert verification."
            ),
            "decision_reasons": ["UNSUPPORTED_CLASS", *reasons],
            "treatment_recommendation_allowed": False,
        }

    if best_conf < threshold:
        reasons.insert(0, "LOW_CONFIDENCE")
        return {
            "prediction_status": STATUS_UNCERTAIN,
            "class_tier": tier,
            "displayable_class": None,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": UNCERTAIN_MESSAGE,
            "decision_reasons": reasons,
            "treatment_recommendation_allowed": False,
        }

    if warnings:
        return {
            "prediction_status": STATUS_REVIEW,
            "class_tier": tier,
            "displayable_class": None,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": UNCERTAIN_MESSAGE,
            "decision_reasons": ["IMAGE_QUALITY_WARNING", *reasons],
            "treatment_recommendation_allowed": False,
        }

    if tier == "expert_review_only":
        return {
            "prediction_status": STATUS_REVIEW,
            "class_tier": tier,
            "displayable_class": None,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": UNCERTAIN_MESSAGE,
            "decision_reasons": ["EXPERT_REVIEW_ONLY_CLASS", *reasons],
            "treatment_recommendation_allowed": False,
        }

    if tier == "review_gated":
        return {
            "prediction_status": STATUS_REVIEW,
            "class_tier": tier,
            "displayable_class": best_cls,
            "low_confidence": True,
            "requires_expert_review": True,
            "advisory_message": (
                "Review-gated experimental Tomato prediction. "
                "Please verify with an agricultural expert before taking action."
            ),
            "decision_reasons": ["REVIEW_GATED_CLASS", *reasons],
            "treatment_recommendation_allowed": False,
        }

    # tier == "provisional" and confidence >= threshold and no quality warnings
    return {
        "prediction_status": STATUS_PROVISIONAL,
        "class_tier": tier,
        "displayable_class": best_cls,
        "low_confidence": False,
        "requires_expert_review": True,
        "advisory_message": (
            "Provisional experimental Tomato prediction (not a confirmed diagnosis). "
            "Verify with an agricultural expert before applying any treatment."
        ),
        "decision_reasons": ["PROVISIONAL_EXPERIMENTAL_PREDICTION", *reasons],
        "treatment_recommendation_allowed": False,
    }


def _build_efficientnet_b0(num_classes: int) -> nn.Module:
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
    return model


class TomatoPredictor:
    """Isolated EfficientNet-B0 experimental predictor for Tomato leaf diseases."""

    def __init__(self, registry_path: str = DEFAULT_TOMATO_REGISTRY, device_pref: str = "auto") -> None:
        self.registry_path = registry_path
        self.device = torch.device(resolve_device(device_pref))
        self.registry: Dict[str, Any] = {}
        self.class_names: List[str] = []
        self.temperature: float = 1.0
        self.threshold: float = 0.70
        self.model: Optional[nn.Module] = None
        self.transform: Optional[transforms.Compose] = None
        self.error: Optional[str] = None
        self._lock = threading.Lock()

    def load(self) -> bool:
        with self._lock:
            self.error = None
            try:
                with open(self.registry_path, "r", encoding="utf-8") as f:
                    reg = json.load(f)
                if reg.get("crop") != "tomato" or reg.get("arch") != "efficientnet_b0":
                    raise ValueError("Tomato registry crop/arch mismatch.")
                ckpt_path = reg["checkpoint"]
                if not os.path.isfile(ckpt_path):
                    raise FileNotFoundError(f"Tomato checkpoint not found: {ckpt_path}")
                if sha256_file(ckpt_path) != reg["checkpoint_sha256"]:
                    raise ValueError("Tomato checkpoint SHA-256 mismatch.")

                ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
                if ckpt.get("architecture") != "efficientnet_b0":
                    raise ValueError("Checkpoint architecture mismatch.")
                if ckpt.get("classes") != reg["class_names"]:
                    raise ValueError("Checkpoint class mapping does not match tomato_registry.json.")

                prep = reg["preprocessing"]
                if ckpt.get("preprocessing") != {
                    "resize": prep["resize"],
                    "crop": prep["crop"],
                    "mean": prep["mean"],
                    "std": prep["std"],
                }:
                    raise ValueError("Checkpoint preprocessing does not match tomato_registry.json.")

                model = _build_efficientnet_b0(len(reg["class_names"])).to(self.device)
                model.load_state_dict(ckpt["model_state_dict"])
                model.eval()

                self.registry = reg
                self.class_names = list(reg["class_names"])
                self.temperature = float(reg["temperature"])
                self.threshold = float(reg["low_confidence_threshold"])
                self.transform = transforms.Compose([
                    transforms.Resize(int(prep["resize"])),
                    transforms.CenterCrop(int(prep["crop"])),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=prep["mean"], std=prep["std"]),
                ])
                self.model = model
                logger.info(
                    "tomato_model_loaded version=%s sha256=%s temp=%.4f device=%s",
                    reg["model_version"], reg["checkpoint_sha256"][:12], self.temperature, self.device,
                )
                return True
            except Exception as exc:
                self.model = None
                self.error = f"{type(exc).__name__}: {exc}"
                logger.warning("tomato_model_unavailable error=%s", self.error)
                return False

    @property
    def ready(self) -> bool:
        return self.model is not None and self.transform is not None

    def metadata(self) -> Dict[str, Any]:
        return {
            "crop": "tomato",
            "status": "experimental",
            "production_selectable": False,
            "ready": self.ready,
            "model_name": self.registry.get("model_name", "tomato_efficientnet_b0_experimental"),
            "model_version": self.registry.get("model_version", "0.1.0-experimental"),
            "architecture": "efficientnet_b0",
            "num_classes": len(self.class_names),
            "class_names": list(self.class_names),
            "class_tiers": self.registry.get("class_tiers"),
            "temperature": self.temperature,
            "low_confidence_threshold": self.threshold,
            "checkpoint_sha256": self.registry.get("checkpoint_sha256"),
            "ood_detection_validated": False,
            "error": self.error,
        }

    def predict(
        self,
        image: Image.Image,
        top_k: int = 3,
        quality_warnings: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if not self.ready:
            raise RuntimeError("Tomato experimental model is not loaded.")
        t0 = time.perf_counter()
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        tensor = self.transform(rgb).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = self.model(tensor)
            temp = max(1e-6, self.temperature)
            cal_probs = torch.softmax(logits / temp, dim=1).squeeze(0)
            raw_probs = torch.softmax(logits, dim=1).squeeze(0)

        k = min(top_k, len(self.class_names))
        top_p, top_i = torch.topk(cal_probs, k=k)
        top_3 = [
            {"class": self.class_names[int(i)], "confidence": round(float(p), 4)}
            for p, i in zip(top_p.cpu().tolist(), top_i.cpu().tolist())
        ]
        best = top_3[0]
        second = top_3[1]["confidence"] if len(top_3) > 1 else 0.0
        gate = apply_tomato_safety_gate(top_3, threshold=self.threshold, quality_warnings=quality_warnings)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "crop": "tomato",
            "predicted_class": best["class"],
            "confidence": best["confidence"],
            "raw_confidence": round(float(raw_probs[top_i[0]]), 4),
            "confidence_margin": round(best["confidence"] - second, 4),
            "top_3": top_3,
            "temperature": round(self.temperature, 4),
            "model_name": self.registry["model_name"],
            "model_version": self.registry["model_version"],
            "experimental": True,
            "ood_detection_validated": False,
            "crop_identity_checked": False,
            "disclaimer": EXPERIMENTAL_DISCLAIMER,
            "confidence_note": (
                "Calibrated probability (temperature-scaled on PlantDoc validation set, T=1.0189). "
                "Experimental research model; not a guaranteed probability of correctness."
            ),
            "inference_time_ms": elapsed_ms,
            "quality_warnings": list(quality_warnings or []),
            **gate,
        }
