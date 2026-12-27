"""V1 model lifecycle: verify against the committed registry, load once, serve many."""

import json
import logging
import os
import sys
import threading
import time
from typing import Any, Dict, List, Optional

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from app.utils.artifacts import resolve_contained_path, resolve_device, sha256_file
from ml.inference import CropDiseasePredictor

logger = logging.getLogger("ai_service.models")

SUPPORTED_CROPS = ("cotton", "groundnut")
DEFAULT_MODELS_DIR = os.path.join(_REPO_ROOT, "ml", "models")
DEFAULT_REGISTRY_PATH = os.path.join(_REPO_ROOT, "ai-service", "model_registry.json")

# Config fields that change predictions, so they must match the approved registry entry.
_VERIFIED_CONFIG_FIELDS = ("arch", "class_names", "temperature", "low_confidence_threshold", "preprocessing")


class ModelManager:
    """Loads and holds Cotton and Groundnut predictors once at startup."""

    def __init__(
        self,
        device_pref: str = "auto",
        models_dir: str = DEFAULT_MODELS_DIR,
        registry_path: str = DEFAULT_REGISTRY_PATH,
    ) -> None:
        self.device = resolve_device(device_pref)
        self.models_dir = models_dir
        self.registry_path = registry_path
        self.registry: Dict[str, Dict[str, Any]] = {}
        self.predictors: Dict[str, Any] = {}
        self.errors: Dict[str, str] = {}
        # Registry entry each loaded model was verified against. The registry file may change later.
        self.loaded: Dict[str, Dict[str, Any]] = {}
        self._load_lock = threading.Lock()

    def _load_registry(self) -> None:
        with open(self.registry_path, "r", encoding="utf-8") as f:
            self.registry = json.load(f)["models"]

    def _load_one(self, crop: str) -> Any:
        entry = self.registry[crop]
        if entry.get("status") == "experimental" or entry.get("production_selectable") is False:
            raise ValueError("Experimental models cannot be served.")
        checkpoint = resolve_contained_path(self.models_dir, entry["checkpoint"])
        config_path = resolve_contained_path(self.models_dir, entry["config"])
        for path in (checkpoint, config_path):
            if not os.path.isfile(path):
                raise FileNotFoundError(f"Model artifact missing: {os.path.basename(path)}")

        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("crop") != crop:
            raise ValueError("Config crop does not match the registry.")
        for field in _VERIFIED_CONFIG_FIELDS:
            if cfg.get(field) != entry.get(field):
                raise ValueError(f"Config field '{field}' does not match the registry.")
        if sha256_file(checkpoint) != entry["checkpoint_sha256"]:
            raise ValueError("Checkpoint SHA-256 does not match the registry.")
        return CropDiseasePredictor(checkpoint, config_path, device=self.device)

    def load_all(self) -> None:
        """Load every model that is not already loaded. Failures disable only that crop."""
        with self._load_lock:
            self.errors.clear()
            try:
                self._load_registry()
            except Exception as exc:
                logger.exception("model_registry_failed error=%s", type(exc).__name__)
                self.errors = {crop: "Model registry is missing or invalid." for crop in SUPPORTED_CROPS}
                return
            for crop in SUPPORTED_CROPS:
                if crop in self.predictors:
                    continue
                t0 = time.perf_counter()
                try:
                    self.predictors[crop] = self._load_one(crop)
                    self.loaded[crop] = self.registry[crop]
                    logger.info(
                        "model_loaded crop=%s version=%s sha256=%s device=%s load_ms=%.0f",
                        crop, self.registry[crop]["model_version"], self.registry[crop]["checkpoint_sha256"][:12], self.device, (time.perf_counter() - t0) * 1000.0,
                    )
                except FileNotFoundError:
                    self.errors[crop] = "Model artifact is missing."
                    logger.exception("model_load_failed crop=%s reason=artifact_missing", crop)
                except Exception as exc:
                    self.errors[crop] = "Model artifact failed verification or loading."
                    logger.exception("model_load_failed crop=%s reason=%s", crop, type(exc).__name__)

    def get_predictor(self, crop: str) -> Optional[Any]:
        return self.predictors.get(crop)

    def available_crops(self) -> List[str]:
        return sorted(self.predictors.keys())

    def model_version(self, crop: str) -> Optional[str]:
        return self.loaded.get(crop, self.registry.get(crop, {})).get("model_version")

    def list_models_metadata(self) -> List[Dict[str, Any]]:
        items = []
        for crop in SUPPORTED_CROPS:
            entry = self.loaded.get(crop, self.registry.get(crop, {}))
            pred = self.predictors.get(crop)
            item = {
                "crop": crop,
                "architecture": entry.get("arch", "efficientnet_b0"),
                "num_classes": len(pred.class_names) if pred is not None else 0,
                "model_version": entry.get("model_version", "unknown"),
                "ready": pred is not None,
            }
            if pred is not None:
                item.update({
                    "model_name": entry["model_name"],
                    "class_names": list(pred.class_names),
                    "temperature": pred.temperature,
                    "low_confidence_threshold": pred.low_confidence_threshold,
                    "checkpoint_sha256": entry["checkpoint_sha256"],
                })
            items.append(item)
        return items
