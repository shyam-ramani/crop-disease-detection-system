"""Model lifecycle manager reusing ml/inference/predictor.py."""

import logging
import os
import sys
from typing import Any, Dict, List, Optional

import torch

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.inference import load_cotton_predictor, load_groundnut_predictor

logger = logging.getLogger("ai_service.models")


class ModelManager:
    """Loads and holds Cotton and Groundnut predictors once at startup."""

    def __init__(self, device_pref: str = "auto", model_version: str = "1.0.0") -> None:
        if device_pref == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device_pref if (device_pref != "cuda" or torch.cuda.is_available()) else "cpu"
        self.model_version = model_version
        self.predictors: Dict[str, Any] = {}
        self.errors: Dict[str, str] = {}

    def load_all(self) -> None:
        loaders = {
            "cotton": load_cotton_predictor,
            "groundnut": load_groundnut_predictor,
        }
        for crop, loader_fn in loaders.items():
            try:
                self.predictors[crop] = loader_fn(device=self.device)
                logger.info("Loaded %s predictor on device=%s", crop, self.device)
            except Exception as exc:
                self.errors[crop] = f"Failed to initialize {crop} model."
                logger.exception("Error loading %s predictor: %s", crop, type(exc).__name__)

    def get_predictor(self, crop: str) -> Optional[Any]:
        return self.predictors.get(crop)

    def available_crops(self) -> List[str]:
        return sorted(self.predictors.keys())

    def list_models_metadata(self) -> List[Dict[str, Any]]:
        items = []
        for crop in ("cotton", "groundnut"):
            pred = self.predictors.get(crop)
            if pred is not None:
                items.append({
                    "crop": crop,
                    "architecture": pred.config.get("arch", "efficientnet_b0"),
                    "num_classes": len(pred.class_names),
                    "model_version": self.model_version,
                    "ready": True,
                })
            else:
                items.append({
                    "crop": crop,
                    "architecture": "efficientnet_b0",
                    "num_classes": 0,
                    "model_version": self.model_version,
                    "ready": False,
                })
        return items
