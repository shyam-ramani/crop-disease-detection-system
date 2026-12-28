"""Get photos in batches while the model trains. Every photo is checked against its checksum. A small cache is possible, but never needed."""

import hashlib
import os
import re
import threading
import uuid
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from ml.cloud import place
from ml.pipeline.common import PipelineError

_SHA = re.compile(r"[0-9a-f]{64}")


class Cache:
    """Photos named by their checksum. Only files with such a name in this folder are ever removed, the least used first."""

    def __init__(self, folder, max_gb: float, min_free_gb: float = place.MIN_FREE_GB) -> None:
        self.folder, self.max_bytes, self.min_free_gb = Path(folder), int(max_gb * 2**30), min_free_gb
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.size = sum(p.stat().st_size for p in self._files())

    def _files(self) -> list:
        return [p for p in self.folder.glob("??/*") if _SHA.fullmatch(p.name) and p.parent.name == p.name[:2] and p.is_file() and not p.is_symlink()]

    def _path(self, sha: str) -> Path:
        return self.folder / sha[:2] / sha

    def get(self, sha: str):
        path = self._path(sha)
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            return None
        if hashlib.sha256(data).hexdigest() != sha:
            return None  # damaged: the photo is fetched again and replaces it
        os.utime(path)
        return data

    def put(self, sha: str, data: bytes) -> bool:
        with self.lock:
            if self.size + len(data) > self.max_bytes:
                self._clean(int(self.max_bytes * 0.9) - len(data))
            if self.size + len(data) > self.max_bytes or place.free_gb(self.folder) < self.min_free_gb:
                return False
            path = self._path(sha)
            path.parent.mkdir(exist_ok=True)
            old = path.stat().st_size if path.exists() else 0
            temporary = path.with_name(f"{uuid.uuid4().hex}.tmp")
            temporary.write_bytes(data)
            os.replace(temporary, path)
            self.size += len(data) - old
            return True

    def _clean(self, target: int) -> int:
        removed = 0
        for path in sorted(self._files(), key=lambda p: p.stat().st_mtime):
            if self.size <= max(0, target):
                break
            size = path.stat().st_size
            path.unlink()
            self.size -= size
            removed += size
        return removed

    def clean(self, keep_gb: float = 0) -> int:
        """Bytes removed."""
        with self.lock:
            return self._clean(int(keep_gb * 2**30))


class Reader:
    """Bytes of one photo, from the cache or from the source, only if they are the registered ones."""

    def __init__(self, connector, cache: Cache = None) -> None:
        self.connector, self.cache = connector, cache
        self.lock, self.counts = threading.Lock(), {"photos": 0, "from_cache": 0, "bytes_fetched": 0}

    def _count(self, **more) -> None:
        with self.lock:
            for name, n in more.items():
                self.counts[name] += n

    def read(self, photo: dict) -> bytes:
        sha = photo["sha256"]
        data = self.cache.get(sha) if self.cache else None
        if data is not None:
            self._count(photos=1, from_cache=1)
            return data
        data = self.connector.read(photo["path"])
        self._count(photos=1, bytes_fetched=len(data))
        if hashlib.sha256(data).hexdigest() != sha:
            raise PipelineError("photo_changed", f"The photo {photo.get('photo_id', sha[:12])} does not match its registered checksum.")
        if self.cache:
            self.cache.put(sha, data)
        return data


def batches(reader: Reader, photos: list, order: list, size: int, prepare, workers: int = 4, ahead: int = 3):
    """(array, positions) in exactly the given order. `prepare(bytes, place)` makes one input. Only a few batches wait in memory.

    The order is fixed before anything is read, so slow and fast connections give the same batches.
    """
    def one(at):
        return prepare(reader.read(photos[order[at]]), at)
    pool, waiting = ThreadPoolExecutor(workers), deque()
    starts = iter(range(0, len(order), size))
    try:
        while True:
            while len(waiting) < ahead and (start := next(starts, None)) is not None:
                part = range(start, min(start + size, len(order)))
                waiting.append((part, [pool.submit(one, i) for i in part]))
            if not waiting:
                return
            part, jobs = waiting.popleft()
            yield np.stack([j.result() for j in jobs]), [order[i] for i in part]
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
