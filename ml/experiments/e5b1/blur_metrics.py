"""Model-resolution (224x224) float64 blur and exposure metrics for E5-B1.

Matches the exact E1 evaluation spatial preprocessing:
  ImageOps.exif_transpose -> RGB -> Resize(256, BILINEAR) -> CenterCrop(224)
before converting to float64 grayscale for sharpness and luminance scoring.
"""

from typing import Dict, Tuple

import numpy as np
from PIL import Image
from scipy import ndimage
from torchvision.transforms import CenterCrop, InterpolationMode, Resize

from ml.experiments.e1.transforms import load_rgb_exif

_RESIZE_256 = Resize(256, interpolation=InterpolationMode.BILINEAR)
_CROP_224 = CenterCrop(224)
_LAPLACIAN_KERNEL = np.array([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float64)


def preprocess_224_rgb(img: Image.Image) -> Image.Image:
    """Apply exact E1 spatial geometry (Resize 256 BILINEAR + CenterCrop 224)."""
    return _CROP_224(_RESIZE_256(img.convert("RGB")))


def to_224_gray_float64(img: Image.Image) -> np.ndarray:
    """Return 224x224 float64 grayscale array in [0.0, 255.0]."""
    rgb_224 = preprocess_224_rgb(img)
    return np.asarray(rgb_224.convert("L"), dtype=np.float64)


def laplacian_variance_float64(gray: np.ndarray) -> float:
    """Unclamped float64 Laplacian variance on 224x224 grayscale."""
    lap = ndimage.convolve(gray, _LAPLACIAN_KERNEL, mode="reflect")
    return float(np.var(lap))


def tenengrad_score(gray: np.ndarray) -> float:
    """Tenengrad gradient energy (mean squared Sobel magnitude) on 224x224 grayscale."""
    gx = ndimage.sobel(gray, axis=1, mode="reflect")
    gy = ndimage.sobel(gray, axis=0, mode="reflect")
    return float(np.mean(gx * gx + gy * gy))


def fft_high_freq_energy(gray: np.ndarray, low_freq_ratio: float = 0.05) -> float:
    """Fraction of 2D FFT power outside central low-frequency disc."""
    centered = gray - np.mean(gray)
    fshift = np.fft.fftshift(np.fft.fft2(centered))
    power = np.abs(fshift) ** 2
    total = float(np.sum(power))
    if total <= 1e-12:
        return 0.0

    h, w = gray.shape
    cy, cx = h / 2.0, w / 2.0
    r_cut = low_freq_ratio * min(h, w)
    yy, xx = np.ogrid[:h, :w]
    mask_high = ((yy - cy) ** 2 + (xx - cx) ** 2) >= (r_cut ** 2)
    return float(np.sum(power[mask_high]) / total)


def compute_all_quality_metrics_from_image(img: Image.Image) -> Dict[str, float]:
    """Compute all three sharpness metrics and mean luminance at 224x224."""
    gray = to_224_gray_float64(img)
    return {
        "laplacian_var": laplacian_variance_float64(gray),
        "tenengrad": tenengrad_score(gray),
        "fft_hf_ratio": fft_high_freq_energy(gray),
        "mean_luma": float(np.mean(gray)),
    }


def compute_quality_metrics_for_paths(paths) -> Dict[str, np.ndarray]:
    """Compute vectorized quality metrics across a list of image paths."""
    out = {"laplacian_var": [], "tenengrad": [], "fft_hf_ratio": [], "mean_luma": []}
    for p in paths:
        img = load_rgb_exif(p)
        m = compute_all_quality_metrics_from_image(img)
        for k in out:
            out[k].append(m[k])
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}


def calibrate_blur_thresholds_val_only(val_scores: np.ndarray) -> Dict[str, float]:
    """Calibrate blur thresholds strictly from clean val/ ID scores (lower = blurrier)."""
    return {
        "val_p1": float(np.percentile(val_scores, 1.0)),
        "val_p2": float(np.percentile(val_scores, 2.0)),
        "val_p5": float(np.percentile(val_scores, 5.0)),
    }
