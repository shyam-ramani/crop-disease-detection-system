"""Image quality metrics shared by the V2 quality gate and the V1 advisory check."""

import json
import os
from typing import Any, Dict, List

import numpy as np
from PIL import Image
from torchvision import transforms
from torchvision.transforms import InterpolationMode


def compute_224_quality_metrics_numpy(rgb_image: Image.Image) -> Dict[str, float]:
    """Pure-NumPy 224x224 Laplacian variance & mean luma matching SciPy reflect mode (max diff = 0.0)."""
    rgb = rgb_image if rgb_image.mode == "RGB" else rgb_image.convert("RGB")
    resized = transforms.functional.resize(rgb, 256, interpolation=InterpolationMode.BILINEAR)
    cropped = transforms.functional.center_crop(resized, [224, 224])
    gray = np.asarray(cropped.convert("L"), dtype=np.float64)

    p = np.pad(gray, 1, mode="symmetric")
    lap = p[0:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, 0:-2] + p[1:-1, 2:] - 4.0 * p[1:-1, 1:-1]
    return {
        "laplacian_var": float(np.var(lap)),
        "mean_luma": float(np.mean(gray)),
    }


def load_quality_config(artifacts_dir: str) -> Dict[str, Any]:
    path = os.path.join(artifacts_dir, "configs", "quality_gate_e5b1_config.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def quality_warnings(rgb_image: Image.Image, crop: str, cfg: Dict[str, Any]) -> List[str]:
    """Return BLURRY / TOO_DARK / OVEREXPOSED using the existing E5-B1 thresholds."""
    metrics = compute_224_quality_metrics_numpy(rgb_image)
    warnings = []
    if metrics["laplacian_var"] < float(cfg["blur_min_by_crop"][crop]):
        warnings.append("BLURRY")
    if metrics["mean_luma"] < float(cfg["luma_min"]):
        warnings.append("TOO_DARK")
    elif metrics["mean_luma"] > float(cfg["luma_max"]):
        warnings.append("OVEREXPOSED")
    return warnings
