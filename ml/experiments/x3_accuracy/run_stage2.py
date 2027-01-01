"""Sequential Stage 2 orchestrator — 4 isolated X3-A EfficientNet-B0 seed-variance runs."""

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
    ("D1", 43),
    ("D2", 43),
    ("D1", 44),
    ("D2", 44),
]


def main() -> int:
    ensure_dirs()
    stage_dir = RUNS_ROOT / "stage2"
    stage_dir.mkdir(parents=True, exist_ok=True)
    results = []
    stop_reason = None

    for fold, seed in RUNS:
        run_name = f"X3-A_{fold}_seed{seed}"
        metrics_file = stage_dir / run_name / "metrics.json"
        if metrics_file.exists() and read_json(metrics_file).get("status") == "FINISHED":
            print(f"[SKIP] {run_name} already FINISHED.", flush=True)
            results.append({"run_name": run_name, "status": "FINISHED", "metrics_file": str(metrics_file)})
            continue

        snap = get_resource_snapshot()
        print(f"\n=== Launching {run_name} (RAM free={snap.get('ram_free_gb')} GB, temp={snap.get('gpu', {}).get('temp_c')} C) ===", flush=True)
        cmd = [
            sys.executable,
            "-m",
            "ml.experiments.x3_accuracy.train_stage2_seed",
            "--fold",
            fold,
            "--seed",
            str(seed),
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
        time.sleep(5)

    summary = {"updated_at_utc": utc_now(), "stop_reason": stop_reason, "runs": results}
    write_json(stage_dir / "stage2_summary.json", summary)
    write_json(REPORTS_DIR / "stage2_summary.json", summary)
    print("\nStage 2 queue finished. Stop reason:", stop_reason, flush=True)
    return 0 if not stop_reason else 2


if __name__ == "__main__":
    raise SystemExit(main())
