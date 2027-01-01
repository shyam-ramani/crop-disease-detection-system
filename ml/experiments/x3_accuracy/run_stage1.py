"""Sequential Stage 1 runner — launches each of the 6 baseline runs in a FRESH Python subprocess.

Order:
  1. X3-A  (efficientnet_b0) : D1, D2, full
  2. X3-R18 (resnet18)       : D1, D2, full

Safety:
- Never launches two training processes simultaneously.
- Checks free RAM >= 1.2 GB before each subprocess.
- If a run exits with low-RAM abort (code 2), stops the queue cleanly and saves stage1_summary.json.
"""

from __future__ import annotations

import subprocess
import sys
import time

from ml.experiments.x3_accuracy.common import (
    REPO_ROOT,
    REPORTS_DIR,
    RUNS_ROOT,
    ensure_dirs,
    get_resource_snapshot,
    read_json,
    utc_now,
    write_json,
)

RUNS = [
    ("X3-A", "efficientnet_b0", "D1"),
    ("X3-A", "efficientnet_b0", "D2"),
    ("X3-A", "efficientnet_b0", "full"),
    ("X3-R18", "resnet18", "D1"),
    ("X3-R18", "resnet18", "D2"),
    ("X3-R18", "resnet18", "full"),
]


def main() -> int:
    ensure_dirs()
    stage_dir = RUNS_ROOT / "stage1"
    stage_dir.mkdir(parents=True, exist_ok=True)
    results = []
    stop_reason = None

    for exp, arch, fold in RUNS:
        run_name = f"{exp}_{fold}_seed42"
        metrics_file = stage_dir / run_name / "metrics.json"
        if metrics_file.exists():
            existing = read_json(metrics_file)
            if existing.get("status") == "FINISHED":
                print(f"[SKIP] {run_name} already FINISHED.", flush=True)
                results.append({"run_name": run_name, "status": "FINISHED", "metrics_file": str(metrics_file)})
                continue

        snap = get_resource_snapshot()
        print(f"\n=== Launching {run_name} (RAM free={snap.get('ram_free_gb')} GB, temp={snap.get('gpu', {}).get('temp_c')} C) ===", flush=True)
        cmd = [
            sys.executable,
            "-m",
            "ml.experiments.x3_accuracy.train_stage1",
            "--exp",
            exp,
            "--arch",
            arch,
            "--fold",
            fold,
            "--seed",
            "42",
            "--batch-size",
            "16",
        ]
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
        results.append({
            "run_name": run_name,
            "exit_code": proc.returncode,
            "metrics_file": str(metrics_file),
            "status": read_json(metrics_file).get("status") if metrics_file.exists() else "UNKNOWN",
        })
        if proc.returncode in (2, 3):
            stop_reason = f"Safety stop on {run_name} (exit_code={proc.returncode})"
            print(stop_reason, flush=True)
            break
        # Brief cooldown so OS reclaims memory before next fresh Python process
        time.sleep(5)

    summary = {
        "updated_at_utc": utc_now(),
        "stop_reason": stop_reason,
        "runs": results,
    }
    write_json(stage_dir / "stage1_summary.json", summary)
    write_json(REPORTS_DIR / "stage1_summary.json", summary)
    print("\nStage 1 queue finished. Stop reason:", stop_reason, flush=True)
    return 0 if not stop_reason else 2


if __name__ == "__main__":
    raise SystemExit(main())
