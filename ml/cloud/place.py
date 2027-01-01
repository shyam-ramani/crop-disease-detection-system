"""Where this module may write. There is no default folder, so it can never fill drive C: by accident."""

import os
import shutil
from pathlib import Path

from ml.pipeline.common import ROOT, PipelineError
from ml.pipeline.storage import LocalStorage

VARIABLE = "SMART_CROP_ML_STORAGE"
MIN_FREE_GB = 5


def folder(name: str = "") -> Path:
    value = os.environ.get(VARIABLE, "").strip()
    if not value:
        raise PipelineError("storage_not_set", f"Set {VARIABLE} to a folder on a drive with enough space, for example D:\\SmartCropHealth_MLOps.")
    base = Path(value)
    if not base.is_absolute() or base.resolve().is_relative_to(ROOT) or ROOT.is_relative_to(base.resolve()):
        raise PipelineError("protected_location", f"{VARIABLE} must be a full path outside the project.")
    target = base.resolve() / name
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise PipelineError("storage_not_available", f"{target} cannot be used ({exc}). Connect the drive or change {VARIABLE}.") from None
    return target


def records() -> LocalStorage:
    return LocalStorage(folder("records"))


def free_gb(path) -> float:
    return shutil.disk_usage(path).free / 2**30


def need_space(path, gb: float = MIN_FREE_GB) -> None:
    if free_gb(path) < gb:
        raise PipelineError("disk_almost_full", f"Less than {gb} GB is free at {path}.")
