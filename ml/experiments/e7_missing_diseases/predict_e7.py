"""Run the experimental E7 model behind the existing quality and crop checks.

For staff testing only. The AI service does not import this file.
"""

import json
import os
from typing import Any, Dict

import numpy as np
import torch
from PIL import Image
from torch.torch_version import TorchVersion

from ml.experiments.e1.train_e1 import build_efficientnet_b0
from ml.experiments.e1.transforms import get_e1_eval_transform
from ml.experiments.e7_missing_diseases import common as C

REGISTRY_PATH = os.path.join(C.HERE, "experimental_registry.json")
CONFIDENCE_MIN = 0.70  # same limit as the V1 service
STATUSES = ("RECOGNISED_DISEASE", "HEALTHY", "LOW_CONFIDENCE", "UNKNOWN_CONDITION", "NON_PLANT",
            "WRONG_OR_UNCLEAR_CROP", "QUALITY_FAILURE", "MODEL_UNAVAILABLE")


class ModelUnavailable(RuntimeError):
    """The experimental model is missing, damaged or does not match the registry."""


def load_registry(path: str = REGISTRY_PATH) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_model(entry: dict, device: str = "cpu"):
    """Load a registered model, refusing a file whose hash or classes differ."""
    path = os.path.join(C.REPO_ROOT, entry["checkpoint"])
    if not os.path.isfile(path):
        raise ModelUnavailable("Experimental checkpoint is not on this machine.")
    if C.sha256_file(path) != entry["checkpoint_sha256"]:
        raise ModelUnavailable("Experimental checkpoint does not match the registry.")
    with torch.serialization.safe_globals([TorchVersion]):  # never runs pickled code
        state = torch.load(path, map_location=device, weights_only=True)
    if state["class_names"] != [c for _, c in sorted((int(i), c) for i, c in entry["class_map"].items())]:
        raise ModelUnavailable("Class order does not match the registry.")
    net = build_efficientnet_b0(len(state["class_names"]))
    net.load_state_dict(state["model_state_dict"])
    return net.to(device).eval(), state["class_names"]


def decide(probs: np.ndarray, classes: list, distance: float, max_distance: float) -> Dict[str, Any]:
    """Turn class probabilities and the novelty distance into one status."""
    i = int(np.argmax(probs))
    if distance > max_distance:
        status = "UNKNOWN_CONDITION"
    elif probs[i] < CONFIDENCE_MIN:
        status = "LOW_CONFIDENCE"
    else:
        status = "HEALTHY" if classes[i] == "healthy" else "RECOGNISED_DISEASE"
    named = status in ("HEALTHY", "RECOGNISED_DISEASE")
    return {"status": status, "predicted_class": classes[i] if named else None,
            "confidence": round(float(probs[i]), 4), "distance": round(float(distance), 4)}


def gate_status(result: Dict[str, Any]):
    """Map the existing pipeline's first two checks to an E7 status, or None if they passed."""
    s = result["status"]
    if s == "REJECTED_QUALITY":
        return "QUALITY_FAILURE"
    if s == "REJECTED_NON_PLANT":
        return "NON_PLANT"
    if s == "INTERNAL_ERROR":
        return "MODEL_UNAVAILABLE"
    if result.get("detected_crop") != "groundnut_leaf":
        return "WRONG_OR_UNCLEAR_CROP"
    return None


class E7Predictor:
    def __init__(self, model_id: str, device: str = "cpu", registry_path: str = REGISTRY_PATH):
        self.entry = next((m for m in load_registry(registry_path)["models"] if m["model_id"] == model_id), None)
        if self.entry is None:
            raise ModelUnavailable("Unknown experimental model.")
        self.device = device
        self.net, self.classes = load_model(self.entry, device)
        ref = os.path.join(C.REPO_ROOT, self.entry["novelty"]["reference"])
        if not os.path.isfile(ref) or C.sha256_file(ref) != self.entry["novelty"]["reference_sha256"]:
            raise ModelUnavailable("Novelty reference is missing or does not match the registry.")
        self.reference = np.load(ref)["features"]
        self.max_distance = self.entry["novelty"]["max_distance"]
        self.backbone = build_efficientnet_b0(2).to(device).eval()
        self.tf = get_e1_eval_transform()
        from ml.experiments.e5b2.reliability_pipeline import ReliabilityPipeline
        self.gate = ReliabilityPipeline(device=device)

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        base = {"model_id": self.entry["model_id"], "experimental": True, "approved_for_farmers": False,
                "geographic_domain": self.entry["geographic_domain"], "approved_for_india": False}
        blocked = gate_status(self.gate.predict(image, "groundnut"))
        if blocked:
            return {**base, "status": blocked, "predicted_class": None, "confidence": None}
        x = self.tf(image.convert("RGB")).unsqueeze(0).to(self.device)
        with torch.no_grad():
            probs = torch.softmax(self.net(x)[0].cpu() / self.entry["temperature"], 0).numpy()
            f = self.backbone.avgpool(self.backbone.features(x)).flatten().cpu().numpy()
        distance = 1 - float((self.reference @ (f / np.linalg.norm(f))).max())
        return {**base, **decide(probs, self.classes, distance, self.max_distance)}
