"""Reusable EfficientNet-B0 inference module for Cotton and Groundnut."""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Union

import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms
from torchvision.transforms import InterpolationMode

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
DEFAULT_INPUT_SIZE = (224, 224)


def _build_efficientnet_b0(num_classes: int) -> nn.Module:
    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, num_classes)
    return model


class CropDiseasePredictor:
    """Single-crop disease classifier backed by a saved EfficientNet-B0 checkpoint."""

    def __init__(
        self,
        checkpoint_path: Union[str, Path],
        config_path: Union[str, Path],
        device: Optional[str] = None,
    ) -> None:
        self.checkpoint_path = str(checkpoint_path)
        self.config_path = str(config_path)

        with open(self.config_path, "r", encoding="utf-8") as f:
            self.config: Dict = json.load(f)

        self.crop: str = self.config["crop"]
        self.class_names: List[str] = list(self.config["class_names"])
        self.temperature: float = float(self.config.get("temperature", 1.0))
        self.low_confidence_threshold: float = float(
            self.config.get("low_confidence_threshold", 0.70)
        )

        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        ckpt = torch.load(self.checkpoint_path, map_location=self.device, weights_only=True)
        if ckpt.get("class_names") != self.class_names:
            raise ValueError("Checkpoint class_names do not match config class_names.")

        self.model = _build_efficientnet_b0(len(self.class_names)).to(self.device)
        self.model.load_state_dict(ckpt["model_state_dict"])
        self.model.eval()

        prep_cfg = self.config.get("preprocessing")
        if isinstance(prep_cfg, dict) and prep_cfg.get("crop_strategy") == "CenterCrop":
            short_side = int(prep_cfg.get("resize_short_side", 256))
            crop_size = int(prep_cfg.get("crop_size", 224))
            self.transform = transforms.Compose([
                transforms.Resize(short_side, interpolation=InterpolationMode.BILINEAR),
                transforms.CenterCrop(crop_size),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ])
        else:
            self.transform = transforms.Compose([
                transforms.Resize(DEFAULT_INPUT_SIZE),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ])

    def _prepare_image(self, image_or_path: Union[str, Path, Image.Image]) -> Image.Image:
        if isinstance(image_or_path, (str, Path)):
            with Image.open(image_or_path) as im:
                return ImageOps.exif_transpose(im).convert("RGB")
        if isinstance(image_or_path, Image.Image):
            return ImageOps.exif_transpose(image_or_path).convert("RGB")
        raise TypeError("Expected a PIL.Image.Image or a file path (str/Path).")

    def predict(
        self,
        image_or_path: Union[str, Path, Image.Image],
        top_k: int = 3,
        use_temperature: bool = True,
    ) -> Dict:
        """Predict disease class, calibrated confidence, and top-k probabilities."""
        rgb = self._prepare_image(image_or_path)
        tensor = self.transform(rgb).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(tensor)
            temp = self.temperature if use_temperature else 1.0
            probs = torch.softmax(logits / max(1e-6, temp), dim=1).squeeze(0)
            raw_probs = torch.softmax(logits, dim=1).squeeze(0)

        k = min(top_k, len(self.class_names))
        top_probs, top_idxs = torch.topk(probs, k=k)
        top_predictions = [
            {
                "class": self.class_names[int(idx)],
                "confidence": round(float(prob), 4),
            }
            for prob, idx in zip(top_probs.cpu().tolist(), top_idxs.cpu().tolist())
        ]

        best = top_predictions[0]
        return {
            "crop": self.crop,
            "predicted_class": best["class"],
            "confidence": best["confidence"],
            "raw_confidence": round(float(raw_probs[top_idxs[0]]), 4),
            "low_confidence": best["confidence"] < self.low_confidence_threshold,
            "temperature": round(temp, 4),
            "top_3": top_predictions,
        }


def _repo_root() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def load_cotton_predictor(device: Optional[str] = None) -> CropDiseasePredictor:
    root = _repo_root()
    return CropDiseasePredictor(
        os.path.join(root, "ml", "models", "cotton_efficientnet_b0_best.pt"),
        os.path.join(root, "ml", "models", "cotton_efficientnet_b0_config.json"),
        device=device,
    )


def load_groundnut_predictor(device: Optional[str] = None) -> CropDiseasePredictor:
    root = _repo_root()
    return CropDiseasePredictor(
        os.path.join(root, "ml", "models", "groundnut_efficientnet_b0_best.pt"),
        os.path.join(root, "ml", "models", "groundnut_efficientnet_b0_config.json"),
        device=device,
    )
