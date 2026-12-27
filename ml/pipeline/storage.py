"""Where records and model files live. Today a local folder; an object store can implement the same `Storage` interface."""

import hashlib
import json
import os
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from ml.pipeline.common import ROOT, PipelineError, canonical, file_lock, now, read_json, sha256_file

DEFAULT_WORKSPACE = ROOT / "ml" / "pipeline" / "workspace"


class Storage(ABC):
    """Keys use '/'. An object that was written once is never replaced; only `set_state` may change.

    Writing the very same content again is allowed, so that work can go on after a crash.
    """

    @abstractmethod
    def put_file(self, key: str, source) -> str: ...

    @abstractmethod
    def put_text(self, key: str, text: str) -> str: ...

    @abstractmethod
    def put_json(self, key: str, data: dict) -> str: ...

    @abstractmethod
    def get_json(self, key: str) -> dict: ...

    @abstractmethod
    def local_path(self, key: str) -> Path: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def children(self, key: str) -> list: ...

    @abstractmethod
    def set_state(self, key: str, data: dict) -> None: ...

    @abstractmethod
    def append_event(self, key: str, event: dict) -> dict: ...

    @abstractmethod
    def events(self, key: str) -> list: ...


class LocalStorage(Storage):
    def __init__(self, root=DEFAULT_WORKSPACE) -> None:
        self.root = Path(root).resolve()
        allowed = self.root == DEFAULT_WORKSPACE.resolve() or not (self.root.is_relative_to(ROOT) or ROOT.is_relative_to(self.root))
        if not allowed:
            raise PipelineError("protected_location", "Inside the project, only ml/pipeline/workspace may be written.")

    def local_path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root) or path == self.root:
            raise PipelineError("path_outside_workspace", f"'{key}' is outside the workspace.")
        return path

    def exists(self, key):
        return self.local_path(key).exists()

    def children(self, key):
        path = self.local_path(key)
        return sorted(p.name for p in path.iterdir() if p.is_dir()) if path.is_dir() else []

    def _publish(self, temporary: Path, target: Path, key: str) -> str:
        """Give the finished file its name in one step, and fail if the name is taken by other content."""
        digest = sha256_file(temporary)
        try:
            os.link(temporary, target)
        except FileExistsError:
            if not target.is_file() or sha256_file(target) != digest:
                raise PipelineError("already_exists", f"'{key}' exists and is never replaced.") from None
        finally:
            temporary.unlink()
        return digest

    def _temporary(self, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        return target.with_name(f"{uuid.uuid4().hex[:12]}.tmp")

    def put_file(self, key, source):
        target = self.local_path(key)
        temporary = self._temporary(target)
        shutil.copyfile(source, temporary)
        if sha256_file(temporary) != sha256_file(source):
            temporary.unlink()
            raise PipelineError("copy_failed", f"'{key}' does not match its source.")
        return self._publish(temporary, target, key)

    def _write(self, path: Path, content: bytes) -> None:
        with open(path, "wb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())

    def put_text(self, key, text: str) -> str:
        target = self.local_path(key)
        temporary = self._temporary(target)
        self._write(temporary, text.encode("utf-8"))
        return self._publish(temporary, target, key)

    def put_json(self, key, data):
        return self.put_text(key, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")

    def get_json(self, key):
        try:
            return read_json(self.local_path(key))
        except FileNotFoundError:
            raise PipelineError("not_found", f"'{key}' does not exist.") from None
        except ValueError:
            raise PipelineError("damaged_record", f"'{key}' is not valid JSON.") from None

    def set_state(self, key, data):
        target = self.local_path(key)
        temporary = self._temporary(target)
        self._write(temporary, (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
        os.replace(temporary, target)

    def append_event(self, key, event):
        """Each line holds the checksum of the line before, so a changed or removed line in the middle is noticed."""
        path = self.local_path(key)
        with file_lock(str(path) + ".lock"):
            earlier = self.events(key)
            entry = {"number": len(earlier) + 1, "time": now(), **event, "previous": earlier[-1]["sha256"] if earlier else None}
            entry["sha256"] = hashlib.sha256(canonical(entry)).hexdigest()
            with open(path, "ab") as f:
                f.write(canonical(entry) + b"\n")
                f.flush()
                os.fsync(f.fileno())
        return entry

    def events(self, key):
        path = self.local_path(key)
        if not path.exists():
            return []
        result, previous = [], None
        for number, line in enumerate(path.read_bytes().splitlines(), 1):
            try:
                entry = json.loads(line)
                digest = entry.pop("sha256")
                good = entry["number"] == number and entry["previous"] == previous and hashlib.sha256(canonical(entry)).hexdigest() == digest
            except (ValueError, KeyError, TypeError, AttributeError):
                good = False
            if not good:
                raise PipelineError("history_changed", f"'{key}' was changed at line {number}.")
            previous = digest
            result.append({**entry, "sha256": digest})
        return result
