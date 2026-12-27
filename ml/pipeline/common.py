"""Shared parts: errors, names, checksums, file locks and the list of protected production files."""

import contextlib
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CROPS = ("cotton", "groundnut")
SERVICE_REGISTRY = ROOT / "ai-service" / "model_registry.json"
V1_DIR = ROOT / "ml" / "models"
V2_DIR = ROOT / "ml" / "experiments" / "e5b2" / "inference_artifacts"

_NAME = re.compile(r"[a-z0-9](?:[a-z0-9_-]|\.(?!\.)){0,62}[a-z0-9]|[a-z0-9]")
_WINDOWS_NAMES = {"con", "prn", "aux", "nul", *(f"{d}{n}" for d in ("com", "lpt") for n in range(1, 10))}


class PipelineError(Exception):
    """A rule stopped the work. `code` is stable; the text is for people."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def check_name(value, what: str) -> str:
    """Names become folder names, so only a small safe alphabet is accepted."""
    if not isinstance(value, str) or not _NAME.fullmatch(value) or value.split(".")[0] in _WINDOWS_NAMES:
        raise PipelineError("invalid_name", f"{what} must be 1 to 64 lower-case letters, digits, '.', '_' or '-'.")
    return value


def check_keys(data, required: set, optional: set, what: str) -> dict:
    """Refuse a misspelled setting instead of silently using its default."""
    if not isinstance(data, dict):
        raise PipelineError("invalid_config", f"{what} must be an object.")
    missing, unknown = sorted(required - set(data)), sorted(set(data) - required - optional)
    if missing or unknown:
        raise PipelineError("invalid_config", f"{what}: missing {missing}, unknown {unknown}.")
    return data


def sha256_file(path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def canonical(data) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def sha256_data(data) -> str:
    return hashlib.sha256(canonical(data)).hexdigest()


def read_json(path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def is_link(path) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


def show_path(path) -> str:
    """Relative inside the project, so records do not carry a person's folder names."""
    path = Path(path)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()


def full_path(shown: str) -> Path:
    return ROOT / shown  # an absolute path stays as it is


@contextlib.contextmanager
def file_lock(path):
    """One writer at a time. The system frees the lock when the process ends, also after a crash."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise PipelineError("locked", "Another process is working on this item.") from None
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def production_files() -> dict:
    """Checksum of every file that decides what V1 and V2 predict. A run compares this before and after."""
    files = [SERVICE_REGISTRY, *V1_DIR.glob("*.pt"), *V1_DIR.glob("*_config.json"), *(p for p in V2_DIR.rglob("*") if p.is_file())]
    return {show_path(p): sha256_file(p) for p in sorted(files) if p.is_file()}


def production_classes(crop: str) -> list:
    """The project's class list. Its one source is the list of approved models in the service."""
    if crop not in CROPS:
        raise PipelineError("unknown_crop", f"crop must be one of {list(CROPS)}.")
    return list(read_json(SERVICE_REGISTRY)["models"][crop]["class_names"])


def class_mapping(crop: str) -> dict:
    classes = production_classes(crop)
    return {"crop": crop, "class_names": classes, "version": f"{crop}-{sha256_data(classes)[:12]}",
            "source": show_path(SERVICE_REGISTRY)}


def code_version() -> dict:
    """Git commit, unsaved changes, and a checksum of the pipeline itself."""
    def git(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None
    status = git("status", "--porcelain", "--", "ml")
    sources = {p.name: sha256_file(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    return {"git_commit": git("rev-parse", "HEAD") or "unknown",
            "uncommitted_changes_in_ml": None if status is None else bool(status), "pipeline_sha256": sha256_data(sources)}
