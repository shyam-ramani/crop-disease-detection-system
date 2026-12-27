"""Shared helpers for locating, hashing and safely loading model artifacts."""

import hashlib
import os
import re
from pathlib import PurePosixPath, PureWindowsPath

import torch
from torch.torch_version import TorchVersion


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_contained_path(root: str, rel_path: str) -> str:
    """Resolve rel_path under root, refusing anything outside root or experimental.

    The exported configs store Windows separators ("checkpoints\\x.pt"), so both
    separators are accepted on every platform.
    """
    if not rel_path or not isinstance(rel_path, str):
        raise ValueError("Invalid empty artifact path.")
    windows = PureWindowsPath(rel_path)
    if windows.drive or windows.root or PurePosixPath(rel_path).is_absolute():
        raise ValueError("Absolute artifact paths are not permitted.")
    root_real = os.path.realpath(root)
    target_real = os.path.realpath(os.path.join(root_real, *windows.parts))
    if os.path.commonpath([root_real, target_real]) != root_real or target_real == root_real:
        raise ValueError("Artifact path escapes configured artifact root.")
    # Experimental models live beside the approved ones and must never be served.
    parts = [os.path.basename(root_real), *os.path.relpath(target_real, root_real).split(os.sep)]
    if any(p.lower() == "experimental" for p in parts):
        raise ValueError("Experimental artifacts cannot be loaded by the service.")
    return target_real


def load_checkpoint(path: str, device) -> dict:
    """Load a checkpoint without allowing arbitrary pickle code to run."""
    with torch.serialization.safe_globals([TorchVersion]):
        return torch.load(path, map_location=device, weights_only=True)


def is_out_of_memory(exc: BaseException) -> bool:
    # PyTorch reports a failed CPU allocation as a plain RuntimeError.
    return isinstance(exc, (MemoryError, torch.OutOfMemoryError)) or (
        isinstance(exc, RuntimeError) and "not enough memory" in str(exc)
    )


def resolve_device(preference: str) -> str:
    """Return "cuda" or "cpu"; an unavailable GPU falls back to CPU."""
    pref = (preference or "auto").strip().lower()
    if not re.fullmatch(r"auto|cpu|cuda(:\d+)?", pref):
        raise ValueError("AI_DEVICE must be auto, cpu, cuda or cuda:N.")
    if pref == "cpu":
        return "cpu"
    if not torch.cuda.is_available():
        return "cpu"
    return "cuda" if pref == "auto" else pref
