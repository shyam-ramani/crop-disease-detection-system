"""Heuristic leaf visibility and real-world capture assessment.

Pure NumPy/PIL analysis (no OpenCV or ML segmentation model required) designed to
complement basic blur/brightness checks on real-world photos where a farmer may
hold a leaf in their hand against soil, walls, or sky.

Important limitations:
- Color-based heuristics are NOT semantic segmentation: green objects or clothing
  can look leaf-colored, and severe disease/browning can reduce color overlap.
- Because diseased leaves often contain yellow, orange, rust, or brown necrotic
  lesions, this module preserves interior non-green pixels adjacent to or enclosed
  within leaf-colored regions before judging visibility.
- Hand-held leaves with moderate skin visibility are allowed as long as enough
  sharp leaf area remains visible.
- All thresholds are engineering defaults (`NOT_APPROVED` for standalone farmer
  decisions) until validated on labeled real-world field photos.
"""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from app.services.image_analysis.pixels import leaf_colours, small

# Analysis working size (preserving aspect ratio)
ANALYSIS_MAX_SIDE = 256

# Center region fractions (matching the central area crops models focus on)
CENTER_FRACTION = 0.70

# Default engineering thresholds (NOT_APPROVED heuristic defaults)
DEFAULT_MIN_LEAF_SHARE = 0.12
DEFAULT_LOW_LEAF_SHARE = 0.22
DEFAULT_MIN_CENTER_LEAF_SHARE = 0.15
DEFAULT_LOW_CENTER_LEAF_SHARE = 0.28
DEFAULT_SKIN_VISIBLE_NOTE = 0.03
DEFAULT_HEAVY_SKIN_SHARE = 0.35
DEFAULT_HEAVY_CENTER_SKIN_SHARE = 0.28
DEFAULT_OCCLUSION_LOW_THRESHOLD = 0.45
DEFAULT_OCCLUSION_HEAVY_THRESHOLD = 0.72
DEFAULT_LEAF_BLUR_MIN = 35.0
DEFAULT_SMALL_BBOX_AREA = 0.08


@dataclass(frozen=True)
class LeafVisibilityResult:
    """Structured result of heuristic leaf visibility analysis."""

    status: str  # "OK" | "LOW_VISIBILITY" | "INSUFFICIENT_VISIBILITY"
    sufficient_visibility: bool
    leaf_share: float
    green_leaf_share: float
    center_leaf_share: float
    skin_share: float
    center_skin_share: float
    occlusion_score: float
    leaf_blur_score: Optional[float]
    whole_blur_score: float
    leaf_bbox: Optional[Tuple[float, float, float, float]]  # (left, top, right, bottom) in [0, 1]
    leaf_bbox_area: float
    warnings: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _to_rgb(image: Image.Image) -> Image.Image:
    return image if image.mode == "RGB" else image.convert("RGB")


def _center_slice(height: int, width: int, frac: float = CENTER_FRACTION) -> Tuple[slice, slice]:
    ch = max(1, int(round(height * frac)))
    cw = max(1, int(round(width * frac)))
    y0 = max(0, (height - ch) // 2)
    x0 = max(0, (width - cw) // 2)
    return slice(y0, y0 + ch), slice(x0, x0 + cw)


def _laplacian_map(gray: np.ndarray) -> np.ndarray:
    """Symmetric-padded 2D discrete Laplacian matching app.services.quality."""
    p = np.pad(gray, 1, mode="symmetric")
    return p[0:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, 0:-2] + p[1:-1, 2:] - 4.0 * p[1:-1, 1:-1]


def _skin_mask(rgb: Image.Image) -> np.ndarray:
    """Heuristic YCbCr skin-tone mask with guards against green/yellow plant pixels.

    Uses standard YCbCr chrominance bounds (Cb in [77, 127], Cr in [133, 173], Y >= 40)
    and excludes pixels that fall clearly into green/yellow-green plant hues so that
    chlorotic diseased leaves are not miscounted as human skin.
    """
    ycbcr = np.asarray(rgb.convert("YCbCr"), dtype=np.float32)
    y, cb, cr = ycbcr[:, :, 0], ycbcr[:, :, 1], ycbcr[:, :, 2]

    hsv = np.asarray(rgb.convert("HSV"), dtype=np.float32)
    hue_deg = hsv[:, :, 0] * (360.0 / 255.0)
    sat = hsv[:, :, 1]

    in_ycbcr_skin = (y >= 40.0) & (y <= 245.0) & (cb >= 77.0) & (cb <= 127.0) & (cr >= 133.0) & (cr <= 173.0)
    # Exclude strongly green / yellow-green plant pixels
    not_plant_green = ~((hue_deg >= 45.0) & (hue_deg <= 175.0) & (sat >= 35.0))
    return in_ycbcr_skin & not_plant_green


def _box_sum(mask: np.ndarray, radius: int) -> np.ndarray:
    """Fast pure-NumPy 2D box sum over a boolean mask using integral image padding."""
    m = mask.astype(np.int32)
    h, w = m.shape
    k = 2 * radius + 1
    if h < k or w < k:
        return np.full_like(m, int(m.sum()))
    padded = np.pad(m, radius, mode="edge")
    # Sum shifted views for small radius (radius 1 or 2 is tiny and avoids overflow/index bugs)
    out = np.zeros((h, w), dtype=np.int32)
    for dy in range(k):
        for dx in range(k):
            out += padded[dy:dy + h, dx:dx + w]
    return out


def _denoise_mask(mask: np.ndarray) -> np.ndarray:
    """Remove isolated single-pixel color noise while preserving contiguous leaf regions."""
    if not mask.any():
        return mask
    # Keep a mask pixel only if at least 5 of the 9 pixels in its 3x3 neighborhood are set,
    # then a second pass over 5x5 (>= 10 of 25) to suppress small random noise clusters on noisy backgrounds.
    step1 = mask & (_box_sum(mask, 1) >= 5)
    if not step1.any():
        return step1
    return step1 & (_box_sum(step1, 2) >= 10)


def _fill_leaf_interior(leaf_mask: np.ndarray, skin_mask: np.ndarray) -> np.ndarray:
    """Include diseased/necrotic interior pixels enclosed by leaf-colored pixels.

    Uses fast row-wise and column-wise span checks on the denoised leaf mask: a
    non-skin pixel lying between the first and last leaf-colored pixel in both its
    row and its column is likely an interior lesion, vein, or pale/brown necrotic
    spot on the leaf.
    """
    h, w = leaf_mask.shape
    if not leaf_mask.any():
        return leaf_mask

    # Row-wise span: between leftmost and rightmost leaf pixel on each row
    has_row = leaf_mask.any(axis=1)
    first_col = np.argmax(leaf_mask, axis=1)
    last_col = (w - 1) - np.argmax(leaf_mask[:, ::-1], axis=1)
    cols = np.arange(w)[None, :]
    in_row = has_row[:, None] & (cols >= first_col[:, None]) & (cols <= last_col[:, None])

    # Column-wise span: between topmost and bottommost leaf pixel on each column
    has_col = leaf_mask.any(axis=0)
    first_row = np.argmax(leaf_mask, axis=0)
    last_row = (h - 1) - np.argmax(leaf_mask[::-1, :], axis=0)
    rows = np.arange(h)[:, None]
    in_col = has_col[None, :] & (rows >= first_row[None, :]) & (rows <= last_row[None, :])

    # Only fill interior spots that are NOT clearly skin (to keep fingers/occluders excluded)
    interior = in_row & in_col & (~skin_mask)
    return leaf_mask | interior


def _bounding_box(mask: np.ndarray) -> Tuple[Optional[Tuple[float, float, float, float]], float]:
    """Return normalized (left, top, right, bottom) bounding box and relative area."""
    h, w = mask.shape
    if h == 0 or w == 0 or not mask.any():
        return None, 0.0

    # Trim extreme 2% noise rows/cols using pixel-count projection when mask is large enough
    total = int(mask.sum())
    if total < max(8, int(0.005 * h * w)):
        return None, 0.0

    row_counts = mask.sum(axis=1)
    col_counts = mask.sum(axis=0)
    min_row_px = max(1, int(0.01 * w))
    min_col_px = max(1, int(0.01 * h))

    active_rows = np.flatnonzero(row_counts >= min_row_px)
    active_cols = np.flatnonzero(col_counts >= min_col_px)
    if active_rows.size == 0 or active_cols.size == 0:
        active_rows = np.flatnonzero(row_counts > 0)
        active_cols = np.flatnonzero(col_counts > 0)

    top = float(active_rows[0]) / h
    bottom = float(active_rows[-1] + 1) / h
    left = float(active_cols[0]) / w
    right = float(active_cols[-1] + 1) / w
    area = max(0.0, (right - left) * (bottom - top))
    return (round(left, 4), round(top, 4), round(right, 4), round(bottom, 4)), round(area, 4)


def compute_leaf_masks(rgb: Image.Image) -> Dict[str, np.ndarray]:
    """Compute boolean masks for leaf-colored, green, filled-leaf, and skin regions."""
    view = small(_to_rgb(rgb), ANALYSIS_MAX_SIDE)
    raw_leaf, green_leaf = leaf_colours(view)
    skin = _skin_mask(view)
    # Remove pixels strongly overlapping with skin from raw leaf unless clearly green,
    # then denoise isolated random color specks so noisy non-plant backgrounds don't trigger filling.
    clean_leaf = _denoise_mask(raw_leaf & (~(skin & (~green_leaf))))
    filled_leaf = _fill_leaf_interior(clean_leaf, _denoise_mask(skin))
    return {
        "raw_leaf": clean_leaf,
        "green_leaf": green_leaf,
        "filled_leaf": filled_leaf,
        "skin": skin,
    }


def assess_leaf_visibility(
    rgb: Image.Image,
    blur_min: float = DEFAULT_LEAF_BLUR_MIN,
    min_leaf_share: float = DEFAULT_MIN_LEAF_SHARE,
    low_leaf_share: float = DEFAULT_LOW_LEAF_SHARE,
    min_center_leaf_share: float = DEFAULT_MIN_CENTER_LEAF_SHARE,
    low_center_leaf_share: float = DEFAULT_LOW_CENTER_LEAF_SHARE,
    heavy_skin_share: float = DEFAULT_HEAVY_SKIN_SHARE,
    heavy_center_skin_share: float = DEFAULT_HEAVY_CENTER_SKIN_SHARE,
) -> LeafVisibilityResult:
    """Assess whether a leaf is sufficiently visible and sharp for analysis.

    Returns a LeafVisibilityResult without mutating the input image.
    """
    view = small(_to_rgb(rgb), ANALYSIS_MAX_SIDE)
    gray = np.asarray(view.convert("L"), dtype=np.float64)
    h, w = gray.shape

    masks = compute_leaf_masks(view)
    leaf = masks["filled_leaf"]
    green = masks["green_leaf"]
    skin = masks["skin"]

    leaf_share = float(leaf.mean()) if leaf.size else 0.0
    green_leaf_share = float(green.mean()) if green.size else 0.0
    skin_share = float(skin.mean()) if skin.size else 0.0

    cy, cx = _center_slice(h, w, CENTER_FRACTION)
    center_leaf = leaf[cy, cx]
    center_skin = skin[cy, cx]
    center_leaf_share = float(center_leaf.mean()) if center_leaf.size else 0.0
    center_skin_share = float(center_skin.mean()) if center_skin.size else 0.0

    # Occlusion score estimates how much of the central viewing area is NOT visible leaf.
    # Weighted slightly higher when skin sits directly inside the center crop.
    base_occlusion = 1.0 - center_leaf_share
    skin_penalty = min(0.25, center_skin_share * 0.5)
    occlusion_score = float(np.clip(base_occlusion + skin_penalty, 0.0, 1.0))

    # Blur measurements: whole frame and specifically inside the *interior* of the detected leaf mask
    # (eroded by 2 px when possible so high-contrast background edges don't inflate leaf sharpness).
    lap = _laplacian_map(gray)
    whole_blur = float(np.var(lap)) if lap.size else 0.0
    leaf_interior = leaf & (_box_sum(leaf, 2) >= 24)
    blur_mask = leaf_interior if int(leaf_interior.sum()) >= 32 else leaf
    if int(blur_mask.sum()) >= 32:
        leaf_blur: Optional[float] = float(np.var(lap[blur_mask]))
    else:
        leaf_blur = None

    bbox, bbox_area = _bounding_box(leaf)

    warnings: List[str] = []
    notes: List[str] = []

    if skin_share >= DEFAULT_SKIN_VISIBLE_NOTE:
        notes.append("HAND_OR_SKIN_VISIBLE")

    skin_dominating = (
        skin_share >= heavy_skin_share
        or center_skin_share >= heavy_center_skin_share
    ) and center_leaf_share < low_center_leaf_share

    insufficient_area = (
        leaf_share < min_leaf_share
        or center_leaf_share < min_center_leaf_share
    )

    heavy_occlusion = occlusion_score >= DEFAULT_OCCLUSION_HEAVY_THRESHOLD and center_leaf_share < low_center_leaf_share
    low_area = (
        leaf_share < low_leaf_share
        or center_leaf_share < low_center_leaf_share
    )
    small_region = bbox is None or bbox_area < DEFAULT_SMALL_BBOX_AREA

    effective_blur = leaf_blur if leaf_blur is not None else whole_blur
    is_leaf_blurry = effective_blur < float(blur_min)

    if skin_dominating:
        warnings.append("HEAVY_OCCLUSION")
        warnings.append("INSUFFICIENT_LEAF_VISIBILITY")
    elif insufficient_area:
        warnings.append("INSUFFICIENT_LEAF_VISIBILITY")
    elif heavy_occlusion:
        warnings.append("HEAVY_OCCLUSION")

    if small_region and not insufficient_area:
        notes.append("SMALL_LEAF_REGION")

    if is_leaf_blurry:
        warnings.append("LEAF_BLURRY")

    # Deduplicate while preserving order
    warnings = list(dict.fromkeys(warnings))
    notes = list(dict.fromkeys(notes))

    if "INSUFFICIENT_LEAF_VISIBILITY" in warnings or (skin_dominating and insufficient_area):
        status = "INSUFFICIENT_VISIBILITY"
        sufficient = False
    elif "HEAVY_OCCLUSION" in warnings or "LEAF_BLURRY" in warnings or low_area:
        status = "LOW_VISIBILITY"
        sufficient = True
    else:
        status = "OK"
        sufficient = True

    return LeafVisibilityResult(
        status=status,
        sufficient_visibility=sufficient,
        leaf_share=round(leaf_share, 4),
        green_leaf_share=round(green_leaf_share, 4),
        center_leaf_share=round(center_leaf_share, 4),
        skin_share=round(skin_share, 4),
        center_skin_share=round(center_skin_share, 4),
        occlusion_score=round(occlusion_score, 4),
        leaf_blur_score=round(leaf_blur, 2) if leaf_blur is not None else None,
        whole_blur_score=round(whole_blur, 2),
        leaf_bbox=bbox,
        leaf_bbox_area=bbox_area,
        warnings=warnings,
        notes=notes,
    )
