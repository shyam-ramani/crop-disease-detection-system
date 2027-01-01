"""Shared paths, read-only guards, SHA-256 utilities, and resource monitoring for x3_accuracy."""

from __future__ import annotations

import csv
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "data"
REPORTS_DIR = HERE / "reports"
CONFIGS_DIR = HERE / "configs"

# External storage for large training artifacts/checkpoints (approved by Project Lead)
RUNS_ROOT = Path(r"D:\SmartCropHealth_X3_Runs")

# Read-only upstream references (NEVER modify)
X3_LOCKED_DATA = REPO_ROOT / "ml" / "experiments" / "v3_shared_x3" / "data"
V3_CANDIDATE_DATA = REPO_ROOT / "ml" / "v3_candidate" / "data"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CONFIGS_DIR.mkdir(parents=True, exist_ok=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: List[str], rows: List[Dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})
    return sha256_file(path)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return sha256_file(path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_locked_hashes() -> Dict[str, Any]:
    """Verify read-only locked X3 manifest SHA-256 checksums match manifest_hashes.json."""
    expected = read_json(X3_LOCKED_DATA / "manifest_hashes.json")
    results = {}
    all_ok = True
    for name, want in expected.items():
        got = sha256_file(X3_LOCKED_DATA / name)
        ok = got == want
        results[name] = {"expected": want, "actual": got, "match": ok}
        if not ok:
            all_ok = False
    return {"all_match": all_ok, "files": results}


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_resource_snapshot() -> Dict[str, Any]:
    """Return current RAM, disk (C:/D:), and NVIDIA GPU VRAM/temperature snapshot."""
    snap: Dict[str, Any] = {"timestamp_utc": utc_now()}

    # Windows RAM query (no psutil dependency required)
    if os.name == "nt":
        stat = _MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        snap["ram_total_gb"] = round(stat.ullTotalPhys / (1024 ** 3), 2)
        snap["ram_free_gb"] = round(stat.ullAvailPhys / (1024 ** 3), 2)
        snap["ram_load_pct"] = int(stat.dwMemoryLoad)

    # Disk space
    disks = {}
    for drive in ("C:\\", "D:\\"):
        if os.path.exists(drive):
            usage = shutil.disk_usage(drive)
            disks[drive[0]] = {
                "total_gb": round(usage.total / (1024 ** 3), 2),
                "free_gb": round(usage.free / (1024 ** 3), 2),
            }
    snap["disks"] = disks

    # GPU VRAM / temp via nvidia-smi
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,memory.used,temperature.gpu,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=5,
        ).strip()
        if out:
            parts = [p.strip() for p in out.splitlines()[0].split(",")]
            snap["gpu"] = {
                "name": parts[0],
                "vram_total_mb": int(parts[1]),
                "vram_free_mb": int(parts[2]),
                "vram_used_mb": int(parts[3]),
                "temp_c": int(parts[4]),
                "util_pct": int(parts[5]),
            }
    except Exception as exc:
        snap["gpu"] = {"error": f"{type(exc).__name__}: {exc}"}

    return snap
