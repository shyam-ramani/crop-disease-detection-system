"""Separate values for the quality of a photo.

Only blur and brightness decide, with the limits that V1 already uses. The other values are notes: their limits come from
what is unusual among V1's tuning photos, and nobody has compared them with what people see as a poor photo.
"""

import json
import os
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from app.schemas.image_analysis import QualityIndicator
from app.services.image_analysis.pixels import leaf_colours, small
from app.services.quality import compute_224_quality_metrics_numpy

with open(os.path.join(os.path.dirname(__file__), "limits.json"), encoding="utf-8") as _f:
    LIMITS: Dict[str, Any] = json.load(_f)


def _variance_of_edges(gray: np.ndarray) -> float:
    p = np.pad(gray, 1, mode="symmetric")
    return float(np.var(p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * p[1:-1, 1:-1]))


def _noise(gray: np.ndarray) -> float:
    """Immerkaer's quick noise estimate. Fine leaf texture also raises it."""
    d = np.diff(np.diff(gray, axis=0), axis=0)
    m = d[:, :-2] - 2 * d[:, 1:-1] + d[:, 2:]
    return float(np.sqrt(np.pi / 2) * np.abs(m).mean() / 6)


def measure(rgb: Image.Image) -> Dict[str, float]:
    """Everything that can be measured without knowing what the photo shows."""
    view = small(rgb, 512)
    gray = np.asarray(view.convert("L"), dtype=np.float64)
    leaf, _ = leaf_colours(view)
    return {
        "resolution": float(min(rgb.size)),
        "blur_whole_photo": _variance_of_edges(gray),
        "contrast": float(gray.std()),
        "noise": _noise(gray) if min(gray.shape) >= 3 else 0.0,
        "lost_shadows": float((gray <= 4).mean()),
        "lost_highlights": float((gray >= 251).mean()),
        "leaf_coloured_share": float(leaf.mean()),
    }


_NOTES = {
    "resolution": "Shorter side in pixels. Below 224 the photo must be enlarged for the model.",
    "blur_whole_photo": "Sharpness of the whole photo. A soft background also lowers it.",
    "contrast": "Spread of light and dark.",
    "noise": "Grain. Fine texture of a leaf also raises it.",
    "lost_shadows": "Share that is completely black.",
    "lost_highlights": "Share that is completely white. A white background also raises it.",
    "leaf_coloured_share": "Share with colours that leaves can have. It does not show that there is a leaf.",
}
_NOT_MEASURED = {
    "occlusion": "Whether something covers the leaf cannot be measured without a model for leaf outlines.",
    "distance": "The distance is unknown. No object of known size is in the photo.",
    "leaf_orientation": "Only the rotation that the camera noted is corrected.",
}


def assess(rgb: Image.Image, crop: str, cfg: Dict[str, Any]) -> List[QualityIndicator]:
    used = compute_224_quality_metrics_numpy(rgb)
    blur, low, high = float(cfg["blur_min_by_crop"][crop]), float(cfg["luma_min"]), float(cfg["luma_max"])
    out = [
        QualityIndicator(
            name="blur", value=round(used["laplacian_var"], 2), limit=f">= {blur:.2f}", limit_status="IN_USE",
            status="WARNING" if used["laplacian_var"] < blur else "OK", meaning="Sharpness in the middle of the photo."),
        QualityIndicator(
            name="exposure", value=round(used["mean_luma"], 2), limit=f"{low:g} to {high:g}", limit_status="IN_USE",
            status="OK" if low <= used["mean_luma"] <= high else "WARNING", meaning="Average brightness in the middle, 0 to 255."),
    ]
    values = measure(rgb)
    for name, meaning in _NOTES.items():
        limit = LIMITS["notes"][name]
        unusual = values[name] < limit.get("min", -np.inf) or values[name] > limit.get("max", np.inf)
        text = " to ".join(f"{limit[k]:g}" for k in ("min", "max") if k in limit)
        out.append(QualityIndicator(
            name=name, value=round(values[name], 4), status="NOTE" if unusual else "OK", limit_status="NOT_APPROVED",
            limit=text if len(limit) == 2 else f"{'>=' if 'min' in limit else '<='} {text}", meaning=meaning))
    return out + [QualityIndicator(name=n, status="NOT_MEASURED", meaning=m) for n, m in _NOT_MEASURED.items()]


def needs_recapture(indicators: List[QualityIndicator]) -> bool:
    return any(i.status == "WARNING" for i in indicators)
