"""Compare two photos of one plant. In case of doubt the answer is COMPARISON_UNRELIABLE.

The photos are lined up by rotation, size and position, and must then look alike. Only the shared part is compared, and only by one
simple value: the share of leaf-coloured pixels that are not green. That is no measured spot area and no severity.
"""

import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from app.schemas.observation import Observation, ObservationComparisonResponse
from app.services.image_analysis import quality
from app.services.image_analysis.pixels import leaf_colours, small
from app.services.quality import quality_warnings

SIDE = 256
MAX_SCALE = 1.6
LIMITS = quality.LIMITS.get("comparison", {})
LIMITATIONS = ["VISIBLE_COLOUR_ONLY_NO_SEVERITY", "NOT_TESTED_WITH_REAL_PLANTS_OVER_TIME", "OTHER_LIGHT_CAN_CHANGE_COLOURS",
               "NO_CONCLUSION_ABOUT_RECOVERY_OR_TREATMENT"]


def _square(rgb: Image.Image) -> Image.Image:
    """The whole photo in the middle of a grey square, so that photos of any shape can be lined up."""
    view = small(rgb, SIDE)
    out = Image.new("RGB", (SIDE, SIDE), (128, 128, 128))
    out.paste(view, ((SIDE - view.width) // 2, (SIDE - view.height) // 2))
    return out


def _inside(rgb: Image.Image) -> Image.Image:
    view = small(rgb, SIDE)
    out = Image.new("L", (SIDE, SIDE), 0)
    out.paste(255, ((SIDE - view.width) // 2, (SIDE - view.height) // 2, (SIDE + view.width) // 2, (SIDE + view.height) // 2))
    return out


def _gray(rgb: Image.Image) -> np.ndarray:
    g = np.asarray(rgb.convert("L"), dtype=np.float64)
    return (g - g.mean()) / (g.std() + 1e-6)


def _shift(a: np.ndarray, b: np.ndarray) -> Tuple[int, int, float]:
    """Phase correlation: how far b must be moved (rows, columns) to lie on a, and how clear the answer is."""
    cross = np.fft.rfft2(a) * np.conj(np.fft.rfft2(b))
    peak = np.fft.irfft2(cross / np.maximum(np.abs(cross), 1e-9), s=a.shape)
    r, c = np.unravel_index(int(peak.argmax()), peak.shape)
    return tuple(int(v - n) if v > n // 2 else int(v) for v, n in zip((r, c), a.shape)) + (float(peak.max()),)


_WINDOW = np.outer(np.hanning(SIDE), np.hanning(SIDE))
_ANGLES, _RADII = 360, 200
_BASE = (SIDE / 2) ** (1 / _RADII)


def _log_polar(gray: np.ndarray) -> np.ndarray:
    """Strength of the frequencies by direction and size. Moving the photo does not change it."""
    spectrum = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray * _WINDOW))))
    angle = np.arange(_ANGLES)[:, None] * np.pi / _ANGLES
    radius = _BASE ** np.arange(_RADII)[None, :]
    y, x = SIDE / 2 + radius * np.sin(angle), SIDE / 2 + radius * np.cos(angle)
    y0, x0 = np.clip(y.astype(int), 0, SIDE - 2), np.clip(x.astype(int), 0, SIDE - 2)
    fy, fx = np.clip(y - y0, 0, 1), np.clip(x - x0, 0, 1)
    out = (spectrum[y0, x0] * (1 - fy) * (1 - fx) + spectrum[y0, x0 + 1] * (1 - fy) * fx
           + spectrum[y0 + 1, x0] * fy * (1 - fx) + spectrum[y0 + 1, x0 + 1] * fy * fx)
    out = out - out.mean(0, keepdims=True)
    return out * np.hanning(_RADII)[None, :]


def _warp(image: Image.Image, degrees: float, scale: float, rows: float, cols: float, fill) -> Image.Image:
    """Turn and resize around the middle, then move. PIL wants the way back, from the new to the old position."""
    t, m = np.deg2rad(degrees), SIDE / 2
    a, b = np.cos(t) / scale, np.sin(t) / scale
    back = (a, b, m - a * (m + cols) - b * (m + rows), -b, a, m + b * (m + cols) - a * (m + rows))
    return image.transform((SIDE, SIDE), Image.Transform.AFFINE, back, Image.Resampling.BILINEAR, fillcolor=fill)


def _likeness(a: np.ndarray, b: np.ndarray, mask: np.ndarray) -> float:
    if mask.sum() < 100:
        return -1.0
    x, y = a[mask] - a[mask].mean(), b[mask] - b[mask].mean()
    size = float(np.sqrt((x ** 2).sum() * (y ** 2).sum()))
    return float((x * y).sum() / size) if size > 1e-9 else -1.0


def line_up(previous: Image.Image, current: Image.Image) -> Dict[str, Any]:
    """Best position of the previous photo on the current one, among a few candidates."""
    old, new = _square(previous), _square(current)
    old_inside, new_inside = _inside(previous), np.asarray(_inside(current)) > 127
    target = _gray(new)
    turn, size, _ = _shift(_log_polar(target), _log_polar(_gray(old)))
    angle, scale = -turn * 180 / _ANGLES, _BASE ** size
    best = {"similarity": -1.0}
    # The method cannot tell half a turn, and trying both directions costs little. The likeness decides.
    for degrees, factor in [(0.0, 1.0)] + [(a + half, f) for a in (angle, -angle) for half in (0, 180) for f in (scale, 1 / scale)]:
        if not 1 / MAX_SCALE <= factor <= MAX_SCALE:
            continue
        rows, cols, _ = _shift(target * _WINDOW, _gray(_warp(old, degrees, factor, 0, 0, (128, 128, 128))) * _WINDOW)
        moved = _warp(old, degrees, factor, rows, cols, (128, 128, 128))
        shared = new_inside & (np.asarray(_warp(old_inside, degrees, factor, rows, cols, 0)) > 250)
        similarity = _likeness(target, _gray(moved), shared)
        if similarity > best["similarity"]:
            best = {"similarity": similarity, "shared": shared, "shared_share": float(shared.sum() / new_inside.sum()), "moved": moved, "new": new}
    return best


def same_light(old: Image.Image, new: Image.Image, where: np.ndarray) -> Image.Image:
    """Give the old photo the light of the new one, judged by the middle change of each colour in the shared part.

    A change of less than half of the leaf stays visible. If most of the leaf changed its colour, this hides a part of it.
    """
    a, b = np.asarray(old, dtype=np.float64), np.asarray(new, dtype=np.float64)
    usable = where & (a.min(2) > 10) & (a.max(2) < 245) & (b.min(2) > 10) & (b.max(2) < 245)
    if usable.sum() < 100:
        return old
    return Image.fromarray(np.clip(a * np.median(b[usable] / a[usable], axis=0), 0, 255).astype(np.uint8))


def discoloured(rgb: Image.Image, where: np.ndarray) -> Tuple[Optional[float], float]:
    """(share of leaf-coloured pixels that are not green, share of leaf-coloured pixels)."""
    leaf, green = leaf_colours(rgb)
    leaf &= where
    n, area = int(leaf.sum()), max(int(where.sum()), 1)
    return (float((leaf & ~green).sum() / n) if n else None), n / area


def compare(current: Observation, image: Image.Image, previous: Optional[Observation], before: Optional[Image.Image],
            quality_cfg: Dict[str, Any]) -> ObservationComparisonResponse:
    t0 = time.perf_counter()
    base: Dict[str, Any] = {"comparison_id": uuid.uuid4().hex, "current_observation_id": current.observation_id, "limitations": LIMITATIONS}

    def answer(status: str, reasons: List[str], **more: Any) -> ObservationComparisonResponse:
        return ObservationComparisonResponse(**base, comparison_status=status, reasons=reasons, **more,
                                             duration_ms=round((time.perf_counter() - t0) * 1000, 2))

    if previous is None or before is None:
        return answer("NO_PREVIOUS_OBSERVATION", ["NO_PREVIOUS_PHOTO"])
    base["previous_observation_id"] = previous.observation_id
    reasons = []
    if (previous.farm_id, previous.plant_id) != (current.farm_id, current.plant_id):
        reasons.append("DIFFERENT_PLANT")
    if previous.crop != current.crop:
        reasons.append("DIFFERENT_CROP")
    if previous.observed_at >= current.observed_at:
        reasons.append("WRONG_ORDER_OF_TIME")
    for name, rgb, seen in (("PREVIOUS", before, previous), ("CURRENT", image, current)):
        if quality_warnings(rgb, seen.crop, quality_cfg) or seen.image_quality == "RECAPTURE_REQUIRED":
            reasons.append(f"POOR_{name}_PHOTO")
    if reasons:
        return answer("COMPARISON_UNRELIABLE", reasons)

    # The change is measured in the pixels, so another model version does not matter for it. Its disease names cannot be compared.
    notes = ["MODEL_VERSION_CHANGED"] if previous.model_version != current.model_version else []
    fit = line_up(before, image)
    if "shared" not in fit:
        return answer("COMPARISON_UNRELIABLE", ["PHOTOS_DO_NOT_MATCH", *notes])
    values = {"similarity": round(min(fit["similarity"], 1.0), 4), "shared_share": round(min(fit["shared_share"], 1.0), 4)}
    if fit["similarity"] < LIMITS["similarity_min"] or fit["shared_share"] < LIMITS["shared_share_min"]:
        return answer("COMPARISON_UNRELIABLE", ["PHOTOS_DO_NOT_MATCH", *notes], **values)
    then, leaf_then = discoloured(same_light(fit["moved"], fit["new"], fit["shared"]), fit["shared"])
    now, leaf_now = discoloured(fit["new"], fit["shared"])
    if then is None or now is None or min(leaf_then, leaf_now) < LIMITS["leaf_share_min"]:
        return answer("COMPARISON_UNRELIABLE", ["TOO_LITTLE_LEAF_VISIBLE", *notes], **values)
    change = now - then
    status = "NO_SIGNIFICANT_VISIBLE_CHANGE" if abs(change) <= LIMITS["change_noise"] else (
        "POSSIBLE_PROGRESSION" if change > 0 else "POSSIBLE_IMPROVEMENT")
    return answer("COMPARISON_RELIABLE", notes, change_status=status, **values,
                  discoloured_share_before=round(then, 4), discoloured_share_now=round(now, 4))
