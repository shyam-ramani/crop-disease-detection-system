"""Crop identity shadow: after V1 has answered, a second check looks at the photo and its result is only written down.

Research only and off by default (ENABLE_CROP_IDENTITY_SHADOW). V1 alone decides: this code gets a small copy of the photo and
copies of V1's values, returns nothing to the route, and keeps its own failures. The records stay in memory.

The check is V2's crop check. It is NOT a reliable crop check: it fails for photos from places it was not trained on.
docs/ai-audit/prediction-quality/27_CROP_IDENTITY_SHADOW_MODE_REPORT.md
"""

import contextlib
import hashlib
import json
import logging
import queue
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, NamedTuple, Optional

import anyio
from PIL import Image
from torchvision.transforms import InterpolationMode
from torchvision.transforms import functional as F

from app.core.metrics import metrics
from app.schemas.crop_identity import SUPPORTED_CROPS, CropIdentityRecord
from app.services.image_analysis.models import CropSignal
from app.services.quality import load_quality_config, quality_warnings

logger = logging.getLogger("ai_service.crop_identity_shadow")

COPY_SECONDS = 1.0  # V1 never waits longer than this for the copy
WAITING_PHOTOS = 8  # more are dropped, so a slow check cannot fill the memory
KEPT_RECORDS = 200
SHORT_SIDE = 256
_ANSWERS = {
    "cotton_leaf": "COTTON", "groundnut_leaf": "GROUNDNUT", "other_crop_leaf": "OTHER_CROP", "non_plant": "NON_LEAF",
    "uncertain": "UNCERTAIN",
}


class V1Result(NamedTuple):
    """Copies of V1's values: only text and a number, so nothing here leads back to V1's answer."""

    prediction_id: str
    prediction_status: str
    predicted_class: str
    confidence: float


class CropIdentityCheck:
    """V2's crop check and the existing limits for poor photos. Always on the CPU, so it takes no graphics memory from V1."""

    def __init__(self, artifacts_dir: str, gate_config: str) -> None:
        self._model = CropSignal(artifacts_dir, gate_config, "cpu")
        self._quality = load_quality_config(artifacts_dir)
        steps = self._model.preprocessing
        if (steps["resize_short_side"], steps["interpolation"]) != (SHORT_SIDE, "BILINEAR"):
            raise ValueError("small_copy() would change the answer of this check.")
        digest = hashlib.sha256(json.dumps(steps, sort_keys=True).encode()).hexdigest()[:8]
        self.model_version = self._model.version
        self.preprocessing_version = f"resize{steps['resize_short_side']}_crop{steps['crop_size']}_{digest}"

    def look(self, photo: Image.Image, selected_crop: Optional[str]) -> Dict[str, Any]:
        seen = self._model.look(photo)
        answer = _ANSWERS[seen["predicted_class"]]
        blur_limits = self._quality["blur_min_by_crop"]
        warnings = quality_warnings(photo, selected_crop or max(blur_limits, key=blur_limits.get), self._quality)
        return {
            "shadow_status": "POOR_IMAGE" if warnings else answer, "shadow_model_answer": answer,
            "shadow_confidence": seen["confidence"], "shadow_margin": seen["margin"], "quality_warnings": warnings,
        }


def _failed(step: str, exc: BaseException) -> None:
    logger.warning("crop_identity_shadow_failed step=%s error=%s v1_affected=false", step, type(exc).__name__, exc_info=exc)


def evaluate(check: Any, photo: Optional[Image.Image], selected_crop: Optional[str], v1: Optional[V1Result] = None) -> CropIdentityRecord:
    """One evaluation. A failure of the check becomes the status ERROR. selected_crop None: identity only, without a comparison."""
    selected_crop = str(selected_crop)[:40] if selected_crop else None
    facts = {
        "selected_crop": selected_crop, "shadow_model_version": check.model_version, "preprocessing_version": check.preprocessing_version,
        "evaluation_timestamp": datetime.now(timezone.utc),
    }
    if v1 is not None:
        facts.update(v1_prediction_reference=v1.prediction_id, v1_prediction_status=v1.prediction_status,
                     v1_predicted_class=v1.predicted_class, v1_confidence=v1.confidence)
    start = time.perf_counter()

    def finish(**found: Any) -> CropIdentityRecord:
        return CropIdentityRecord(**facts, **found, duration_ms=round((time.perf_counter() - start) * 1000.0, 2))

    if selected_crop is not None and selected_crop not in SUPPORTED_CROPS:
        return finish(shadow_status="NOT_SUPPORTED")
    if photo is None:
        return finish(shadow_status="ERROR", error="NO_COPY_OF_THE_PHOTO")
    try:
        return finish(**check.look(photo, selected_crop))
    except Exception as exc:
        _failed("check", exc)
        return finish(shadow_status="ERROR", error=type(exc).__name__)


class CropIdentityShadow:
    """Evaluates handed-over photos one after the other in a background thread and keeps the newest records in memory."""

    def __init__(self, check: Any) -> None:
        self.check = check
        self._records: deque = deque(maxlen=KEPT_RECORDS)
        self._records_lock = threading.Lock()
        self._waiting: queue.Queue = queue.Queue(WAITING_PHOTOS)
        self._stopped = threading.Event()
        # A daemon: a check that hangs cannot stop the service from closing.
        self._thread = threading.Thread(target=self._work, name="crop-identity-shadow", daemon=True)
        self._thread.start()

    def submit(self, photo: Optional[Image.Image], selected_crop: str, v1: V1Result) -> None:
        if self._stopped.is_set():
            return
        try:
            self._waiting.put_nowait((photo, selected_crop, v1))
        except queue.Full:
            metrics.count("ai_crop_identity_shadow_dropped_total")

    def records(self) -> List[CropIdentityRecord]:
        with self._records_lock:
            return list(self._records)

    def close(self, wait_s: float = 2.0) -> None:
        """Stop, drop the waiting photos and forget the records."""
        self._stopped.set()
        with contextlib.suppress(queue.Empty):
            while True:
                self._waiting.get_nowait()
        with contextlib.suppress(queue.Full):
            self._waiting.put_nowait(None)  # wakes the thread, which then ends
        self._thread.join(wait_s)
        with self._records_lock:
            self._records.clear()

    def _work(self) -> None:
        while (job := self._waiting.get()) is not None and not self._stopped.is_set():
            try:
                record = evaluate(self.check, *job)
                if self._stopped.is_set():
                    return
                with self._records_lock:
                    self._records.append(record)
                crop = record.selected_crop if record.selected_crop in SUPPORTED_CROPS else "none"
                metrics.count("ai_crop_identity_shadow_total", selected_crop=crop, shadow_status=record.shadow_status, crop_match=record.crop_match)
                metrics.observe("ai_crop_identity_shadow_seconds", record.duration_ms / 1000.0)
            except Exception as exc:
                _failed("record", exc)
            finally:
                job = None  # keep no photo while waiting for the next one


def start(artifacts_dir: str, gate_config: str) -> Optional[CropIdentityShadow]:
    """None if the check cannot be loaded. The service then runs as if the shadow were switched off."""
    try:
        shadow = CropIdentityShadow(CropIdentityCheck(artifacts_dir, gate_config))
    except Exception as exc:
        _failed("start", exc)
        return None
    logger.warning("crop_identity_shadow_on research_only=true authoritative=false model=%s", shadow.check.model_version)
    return shadow


def small_copy(image: Image.Image) -> Image.Image:
    """A photo of its own, without EXIF data. Only this function sees V1's photo, and it only reads it.

    The shorter side of 256 pixels is the first step of the check itself, so its answer is the same as for the full photo.
    """
    small = F.resize(image, SHORT_SIDE, interpolation=InterpolationMode.BILINEAR)
    small = image.copy() if small is image else small
    small.info = {}
    return small


async def copy_photo(shadow: Optional[CropIdentityShadow], image: Image.Image) -> Optional[Image.Image]:
    """Made before V1 runs, because V1 closes the photo. Never raises."""
    photo = None
    if shadow is not None:
        try:
            with anyio.move_on_after(COPY_SECONDS):
                photo = await anyio.to_thread.run_sync(small_copy, image, abandon_on_cancel=True)
        except Exception as exc:
            _failed("copy", exc)
    return photo


def hand_over(shadow: Optional[CropIdentityShadow], photo: Optional[Image.Image], selected_crop: str, v1: V1Result) -> None:
    """Queue the evaluation and return at once. Never raises and gives nothing back, so V1's answer cannot depend on it."""
    if shadow is not None:
        try:
            shadow.submit(photo, selected_crop, v1)
        except Exception as exc:
            _failed("hand_over", exc)
