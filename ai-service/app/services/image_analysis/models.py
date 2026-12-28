"""The extra models of the advanced analysis, loaded once. A missing or changed file switches off its step, never the service."""

import json
import logging
import os
from typing import Any, Dict, Optional

import torch
from PIL import Image
from torchvision import models, transforms

from app.services.reliability_manager import ReliabilityManager, _build_eval_transform, apply_gate_abstention
from app.utils.artifacts import load_checkpoint, resolve_contained_path, sha256_file

logger = logging.getLogger("ai_service.analysis")
_HERE = os.path.dirname(os.path.abspath(__file__))
_TRANSFORM = transforms.Compose([  # as in the training of these models, and the same as V1's
    transforms.Resize((224, 224)), transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


class SecondModel:
    def __init__(self, path: str, entry: Dict[str, str], class_names: list, device: str):
        if sha256_file(path) != entry["sha256"]:
            raise ValueError("The second model differs from the registered file.")
        saved = load_checkpoint(path, device)
        if list(saved["class_names"]) != list(class_names):
            raise ValueError("The second model has other classes than V1.")
        self.model = models.resnet18(weights=None)
        self.model.fc = torch.nn.Linear(self.model.fc.in_features, len(class_names))
        self.model.load_state_dict(saved["model_state_dict"])
        self.model.eval().to(device)
        self.class_names, self.version, self.device = list(class_names), entry["version"], device

    def predict(self, rgb: Image.Image) -> Dict[str, Any]:
        with torch.no_grad():
            p = torch.softmax(self.model(_TRANSFORM(rgb).unsqueeze(0).to(self.device))[0], 0).cpu()
        if not torch.isfinite(p).all():
            raise ValueError("The second model gave no valid answer.")
        best = int(p.argmax())
        return {"class": self.class_names[best], "confidence": round(float(p[best]), 4)}


class CropSignal:
    """V2's crop check alone. V2's disease models are not loaded, so no disease name can come from V2."""

    def __init__(self, artifacts_dir: str, config: str, device: str):
        m = self._manager = ReliabilityManager(artifacts_dir, config, device)
        m.gate_cfg = m._load_json(resolve_contained_path(artifacts_dir, config))
        m.gate_model = m._load_and_verify_model(m.gate_cfg, is_gate=True)
        m.gate_tf = _build_eval_transform(m.gate_cfg["preprocessing"])
        self._limits = float(m.gate_cfg["abstention_threshold"]), float(m.gate_cfg["abstention_margin_threshold"])
        self.version = m.model_versions()["crop_gate"]
        self.preprocessing = m.gate_cfg["preprocessing"]

    def look(self, rgb: Image.Image) -> Dict[str, Any]:
        return apply_gate_abstention(self._manager._gate_probs(rgb), self._manager.gate_cfg["class_names"], *self._limits)


class AnalysisModels:
    def __init__(self, models_dir: str, artifacts_dir: str, gate_config: str, device: str, v1_registry: Dict[str, Any],
                 registry_path: str = os.path.join(_HERE, "models.json")):
        self.second: Dict[str, SecondModel] = {}
        self.crop_signal: Optional[CropSignal] = None

        with open(registry_path, encoding="utf-8") as f:
            entries = json.load(f)["second_opinion"]
        for crop, entry in entries.items():
            self._try(f"second_opinion_{crop}", lambda: self.second.__setitem__(crop, SecondModel(
                resolve_contained_path(models_dir, entry["checkpoint"]), entry, v1_registry[crop]["class_names"], device)))
        self._try("crop_signal", lambda: setattr(self, "crop_signal", CropSignal(artifacts_dir, gate_config, device)))

    @staticmethod
    def _try(name: str, load) -> None:
        try:
            load()
        except Exception as exc:
            logger.exception("analysis_model_unavailable name=%s reason=%s", name, type(exc).__name__)
