"""Phase 4 — Non-destructive X3-A Smoke Test & Resource Benchmark (EfficientNet-B0 & ResNet18).

Safety rules enforced:
- Checks available RAM, VRAM, and disk BEFORE allocating any tensors.
- Refuses to start GPU training if free RAM < --min-free-ram-gb (default 1.0 GB) or D: free disk < 6 GB.
- FP32 ONLY (mixed precision OFF for GTX 1650 stability).
- Zero image caching; batch_size=16; num_workers=2.
- Runs only a tiny timing/memory probe (e.g., 12 batches) on train split only — NEVER opens test sets.
- Writes outputs strictly to D:\\SmartCropHealth_X3_Runs\\smoke_test\\.
"""

from __future__ import annotations

import argparse
import io
import time
from pathlib import Path

from ml.experiments.x3_accuracy.common import (
    DATA_DIR,
    RUNS_ROOT,
    get_resource_snapshot,
    read_csv,
    utc_now,
    write_json,
)


def _run_probe(arch: str, rows: list, device_str: str, batch_size: int, num_batches: int, num_workers: int):
    import numpy as np
    import torch
    import torch.nn as nn
    from PIL import Image, ImageOps
    from torch.utils.data import DataLoader, Dataset
    from torchvision import models

    from ml.cloud import x3

    class StreamDataset(Dataset):
        def __init__(self, items):
            self.items = items

        def __len__(self):
            return len(self.items)

        def __getitem__(self, idx):
            r = self.items[idx]
            path = Path(__file__).resolve().parents[3] / r["original_path"]
            data = path.read_bytes()
            arr = x3.for_training(data, "light", [42, idx])
            return torch.from_numpy(arr), int(r["output"])

    device = torch.device(device_str)
    if arch == "efficientnet_b0":
        model = models.efficientnet_b0(weights=None)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, 16)
    elif arch == "resnet18":
        model = models.resnet18(weights=None)
        model.fc = nn.Linear(model.fc.in_features, 16)
    else:
        raise ValueError(f"Unsupported arch: {arch}")

    model = model.to(device)
    model.train()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    crit = nn.CrossEntropyLoss()

    subset = rows[: batch_size * num_batches]
    ds = StreamDataset(subset)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=num_workers, pin_memory=False)

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)

    t0 = time.perf_counter()
    losses = []
    seen = 0
    for i, (xb, yb) in enumerate(loader):
        xb = xb.to(device, dtype=torch.float32)
        yb = yb.to(device, dtype=torch.long)
        opt.zero_grad(set_to_none=True)
        out = model(xb)
        loss = crit(out, yb)
        if not torch.isfinite(loss):
            raise RuntimeError(f"Non-finite loss detected for {arch} at batch {i}")
        loss.backward()
        opt.step()
        losses.append(round(float(loss.item()), 4))
        seen += len(yb)

    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elapsed = time.perf_counter() - t0
    peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1) if device.type == "cuda" else 0.0
    sec_per_photo = elapsed / max(1, seen)
    est_epoch_min_full = (sec_per_photo * 4320) / 60.0

    # Clean up VRAM immediately
    del model, opt, loader, ds
    if device.type == "cuda":
        torch.cuda.empty_cache()

    return {
        "arch": arch,
        "fp32_only": True,
        "mixed_precision": False,
        "batch_size": batch_size,
        "num_workers": num_workers,
        "batches_run": len(losses),
        "photos_processed": seen,
        "elapsed_sec": round(elapsed, 2),
        "ms_per_photo": round(sec_per_photo * 1000, 1),
        "est_epoch_min_4320_photos": round(est_epoch_min_full, 2),
        "est_12_epochs_min_full": round(est_epoch_min_full * 12, 1),
        "peak_vram_allocated_mb": peak_vram_mb,
        "first_loss": losses[0],
        "last_loss": losses[-1],
        "all_finite": True,
        "post_snapshot": get_resource_snapshot(),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--min-free-ram-gb", type=float, default=1.0)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--batches", type=int, default=8)
    p.add_argument("--workers", type=int, default=0, help="Use 0 initially on very tight RAM; 2 when RAM permits")
    args = p.parse_args()

    out_dir = RUNS_ROOT / "smoke_test"
    out_dir.mkdir(parents=True, exist_ok=True)
    snap = get_resource_snapshot()
    print("Pre-flight snapshot:", snap)

    ram_free = snap.get("ram_free_gb", 0.0)
    d_free = snap.get("disks", {}).get("D", {}).get("free_gb", 0.0)
    if ram_free < args.min_free_ram_gb:
        res = {
            "timestamp_utc": utc_now(),
            "status": "SKIPPED_LOW_RAM",
            "reason": f"Free RAM {ram_free:.2f} GB < required safety minimum {args.min_free_ram_gb:.2f} GB.",
            "snapshot": snap,
        }
        write_json(out_dir / "smoke_test_result.json", res)
        print(f"SAFETY STOP: {res['reason']}")
        return 2
    if d_free < 6.0:
        raise RuntimeError(f"D: free disk {d_free:.2f} GB < 6.0 GB floor.")

    cleaned = read_csv(DATA_DIR / "cleaned_manifest.csv")
    train_rows = [r for r in cleaned if r["role"] == "train" and r["original_path"] and "!" not in r["original_path"]]

    results = []
    any_failed = False
    for arch in ("efficientnet_b0", "resnet18"):
        print(f"Running smoke probe: {arch} ...")
        pre_arch = get_resource_snapshot()
        try:
            probe = _run_probe(arch, train_rows, "cuda", args.batch_size, args.batches, args.workers)
            probe["pre_snapshot"] = pre_arch
            probe["status"] = "PASSED"
            probe["ram_used_delta_gb"] = round(
                max(0.0, pre_arch.get("ram_free_gb", 0.0) - probe["post_snapshot"].get("ram_free_gb", 0.0)),
                2,
            )
            probe["sec_per_batch"] = round(probe["elapsed_sec"] / max(1, probe["batches_run"]), 3)
        except Exception as exc:
            any_failed = True
            probe = {
                "arch": arch,
                "status": "FAILED",
                "error": f"{type(exc).__name__}: {exc}",
                "pre_snapshot": pre_arch,
                "post_snapshot": get_resource_snapshot(),
            }
            print(f"FAILED {arch}: {probe['error']}")
        write_json(out_dir / f"smoke_test_{arch}.json", probe)
        results.append(probe)

    payload = {
        "timestamp_utc": utc_now(),
        "status": "PARTIAL_OR_FAILED" if any_failed else "PASSED",
        "pre_snapshot": snap,
        "probes": results,
    }
    write_json(out_dir / "smoke_test_result.json", payload)
    print("Smoke test finished. Status:", payload["status"], "Saved to:", out_dir / "smoke_test_result.json")
    return 1 if any_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
