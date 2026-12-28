"""Stage 2 runner — launches a single X3-A EfficientNet-B0 seed-variance run into D:\\SmartCropHealth_X3_Runs\\stage2\\.

Guarantees exact Stage 1 training configuration (manifests, x3_pre_1, AdamW, LRs, wd, epochs, bs=16, FP32, mixed_precision=False,
num_workers=0, cache_gb=0). Changes ONLY the random seed and output folder. Does NOT modify Stage 1 scripts or artifacts.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import random
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

from ml.experiments.x3_accuracy.common import (
    DATA_DIR,
    REPO_ROOT,
    RUNS_ROOT,
    X3_LOCKED_DATA,
    get_resource_snapshot,
    read_csv,
    read_json,
    sha256_file,
    utc_now,
    write_csv,
    write_json,
)

MIN_LAUNCH_RAM_GB = 1.2
ABORT_RAM_GB = 0.3
MIN_DISK_D_GB = 6.0


def set_seed(seed: int) -> None:
    import numpy as np
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True, warn_only=True)


def build_model(num_classes: int = 16):
    import torch.nn as nn
    from torchvision import models

    m = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    m.classifier[1] = nn.Linear(m.classifier[1].in_features, num_classes)
    return m


def _make_dataset(rows: list, training: bool, seed: int, epoch: int = 0):
    import torch
    from torch.utils.data import Dataset

    from ml.cloud import x3

    class X3StreamDataset(Dataset):
        def __len__(self) -> int:
            return len(rows)

        def __getitem__(self, idx: int):
            r = rows[idx]
            data = (REPO_ROOT / r["original_path"]).read_bytes()
            arr = x3.for_training(data, "light", [seed, epoch, idx]) if training else x3.for_model(data)
            return torch.from_numpy(arr), int(r["output"])

    return X3StreamDataset()


def evaluate_split(model, rows: list, class_ids: list, device, batch_size: int, crit, out_dir: Path, split_name: str) -> dict:
    if not rows:
        return {"photos": 0}
    import numpy as np
    import torch
    from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support
    from torch.utils.data import DataLoader

    model.eval()
    ds = _make_dataset(rows, training=False, seed=0)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=0, pin_memory=False)
    total_loss = 0.0
    all_logits = []
    y_true = []
    with torch.no_grad():
        for xb, yb in loader:
            xb = xb.to(device, dtype=torch.float32)
            yb = yb.to(device, dtype=torch.long)
            logits = model(xb)
            total_loss += float(crit(logits, yb).item()) * len(yb)
            all_logits.append(logits.float().cpu().numpy())
            y_true.extend(yb.cpu().tolist())

    logits_np = np.concatenate(all_logits, axis=0)
    y_true_arr = np.array(y_true, dtype=np.int64)
    y_pred_arr = logits_np.argmax(1)
    present = sorted(set(y_true_arr.tolist()))
    avg_loss = round(total_loss / max(1, len(rows)), 4)
    acc = round(float((y_true_arr == y_pred_arr).mean()), 4)
    macro_f1 = round(float(f1_score(y_true_arr, y_pred_arr, labels=present, average="macro", zero_division=0)), 4)
    weighted_f1 = round(float(f1_score(y_true_arr, y_pred_arr, labels=present, average="weighted", zero_division=0)), 4)

    # Raw 16-way per-class CSV
    p, r, f, s = precision_recall_fscore_support(y_true_arr, y_pred_arr, labels=list(range(len(class_ids))), zero_division=0)
    per_class_rows = [
        {
            "output": idx,
            "class_id": cid,
            "support": int(s[idx]),
            "precision": round(float(p[idx]), 4) if s[idx] > 0 else "",
            "recall": round(float(r[idx]), 4) if s[idx] > 0 else "",
            "f1": round(float(f[idx]), 4) if s[idx] > 0 else "",
        }
        for idx, cid in enumerate(class_ids)
    ]
    write_csv(out_dir / f"per_class_{split_name}.csv", ["output", "class_id", "support", "precision", "recall", "f1"], per_class_rows)

    # Raw 16x16 confusion matrix
    cm = confusion_matrix(y_true_arr, y_pred_arr, labels=list(range(len(class_ids))))
    cm_rows = [{"true_class": cid, **{pcid: int(cm[i, j]) for j, pcid in enumerate(class_ids)}} for i, cid in enumerate(class_ids)]
    write_csv(out_dir / f"confusion_{split_name}.csv", ["true_class", *class_ids], cm_rows)

    # Crop-sliced metrics (cotton: 0..9, groundnut: 10..15)
    crops = [cid.split("/")[0] for cid in class_ids]
    cotton_n = crops.count("cotton")
    crop_pred = np.empty_like(y_pred_arr)
    for i, row in enumerate(rows):
        if row["crop"] == "cotton":
            crop_pred[i] = int(logits_np[i, :cotton_n].argmax())
        else:
            crop_pred[i] = cotton_n + int(logits_np[i, cotton_n:].argmax())

    crop_sliced_acc = round(float((y_true_arr == crop_pred).mean()), 4)
    crop_sliced_macro_f1 = round(float(f1_score(y_true_arr, crop_pred, labels=present, average="macro", zero_division=0)), 4)
    cp, cr, cf, cs = precision_recall_fscore_support(y_true_arr, crop_pred, labels=list(range(len(class_ids))), zero_division=0)
    crop_per_class = {
        class_ids[idx]: {
            "support": int(cs[idx]),
            "precision": round(float(cp[idx]), 4),
            "recall": round(float(cr[idx]), 4),
            "f1": round(float(cf[idx]), 4),
        }
        for idx in present
    }
    raw_cross_crop = int(sum(1 for i in range(len(rows)) if crops[y_true_arr[i]] != crops[y_pred_arr[i]]))

    # Source-aware breakdown
    by_source = {}
    for src in sorted({row["source"] for row in rows}):
        idxs = [i for i, row in enumerate(rows) if row["source"] == src]
        yt_s = y_true_arr[idxs]
        yp_s = y_pred_arr[idxs]
        cp_s = crop_pred[idxs]
        pres_s = sorted(set(yt_s.tolist()))
        by_source[src] = {
            "photos": len(idxs),
            "classes_present": len(pres_s),
            "raw_accuracy": round(float((yt_s == yp_s).mean()), 4),
            "raw_macro_f1": round(float(f1_score(yt_s, yp_s, labels=pres_s, average="macro", zero_division=0)), 4),
            "crop_sliced_accuracy": round(float((yt_s == cp_s).mean()), 4),
            "crop_sliced_macro_f1": round(float(f1_score(yt_s, cp_s, labels=pres_s, average="macro", zero_division=0)), 4),
        }

    mean_recall = round(sum(float(r[idx]) for idx in present) / len(present), 4) if present else 0.0
    crop_mean_recall = round(sum(float(cr[idx]) for idx in present) / len(present), 4) if present else 0.0

    return {
        "photos": len(rows),
        "classes_present": len(present),
        "loss": avg_loss,
        "accuracy": acc,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "mean_recall": mean_recall,
        "raw_cross_crop_errors": raw_cross_crop,
        "raw_cross_crop_rate": round(raw_cross_crop / max(1, len(rows)), 4),
        "crop_sliced": {
            "accuracy": crop_sliced_acc,
            "macro_f1": crop_sliced_macro_f1,
            "mean_recall": crop_mean_recall,
            "per_class": crop_per_class,
        },
        "by_source": by_source,
        "missing_classes": [class_ids[i] for i in range(len(class_ids)) if i not in present],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fold", required=True, choices=["D1", "D2"])
    ap.add_argument("--seed", required=True, type=int, choices=[43, 44])
    args = ap.parse_args()

    batch_size = 16
    head_epochs = 3
    fine_tune_epochs = 9
    head_lr = 1e-3
    fine_tune_lr = 2e-4
    weight_decay = 1e-4

    run_name = f"X3-A_{args.fold}_seed{args.seed}"
    out_dir = RUNS_ROOT / "stage2" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "run.log"

    def log(msg: str) -> None:
        line = f"[{utc_now()}] {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    # Pre-flight RAM/disk gate BEFORE importing torch
    pre = get_resource_snapshot()
    log(f"Starting {run_name} (arch=efficientnet_b0, fold={args.fold}, seed={args.seed}, bs={batch_size}, FP32, mixed_precision=False, workers=0, cache=0)")
    log(f"Pre-flight: RAM free={pre.get('ram_free_gb')} GB, D free={pre['disks']['D']['free_gb']} GB, GPU={pre.get('gpu')}")

    if pre.get("ram_free_gb", 0.0) < MIN_LAUNCH_RAM_GB:
        reason = f"Free RAM {pre.get('ram_free_gb')} GB < required launch minimum {MIN_LAUNCH_RAM_GB} GB"
        log(f"ABORT_LOW_RAM: {reason}")
        write_json(out_dir / "metrics.json", {"run_name": run_name, "status": "SKIPPED_LOW_RAM", "reason": reason, "pre_snapshot": pre})
        return 2
    if pre["disks"]["D"]["free_gb"] < MIN_DISK_D_GB:
        reason = f"D: free disk {pre['disks']['D']['free_gb']} GB < {MIN_DISK_D_GB} GB"
        log(f"ABORT_LOW_DISK: {reason}")
        write_json(out_dir / "metrics.json", {"run_name": run_name, "status": "SKIPPED_LOW_DISK", "reason": reason, "pre_snapshot": pre})
        return 3

    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader

    from ml.cloud import x3

    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        raise RuntimeError("CUDA GPU not available.")

    class_map = read_json(X3_LOCKED_DATA / "class_map.json")
    class_ids = [c["class_id"] for c in class_map["classes"]]
    all_cleaned = read_csv(DATA_DIR / "cleaned_manifest.csv")
    tv_rows = [r for r in all_cleaned if r["role"] in ("train", "val")]

    train_rows = [r for r in tv_rows if r[args.fold] == "train"]
    val_rows = [r for r in tv_rows if r[args.fold] == "val"]
    dev_test_rows = [r for r in tv_rows if r[args.fold] == "dev_test"]

    sample_bytes = [(REPO_ROOT / r["original_path"]).read_bytes() for r in train_rows[:2]]
    parity = x3.check_parity(sample_bytes)
    log(f"Preprocessing parity verified: {parity}")
    log(f"Split sizes: train={len(train_rows)}, val={len(val_rows)}, dev_test={len(dev_test_rows)}")

    model = build_model(num_classes=len(class_ids)).to(device)
    crit = nn.CrossEntropyLoss()
    total_epochs = head_epochs + fine_tune_epochs

    torch.cuda.reset_peak_memory_stats(device)
    min_free_ram_gb = pre.get("ram_free_gb", 0.0)
    max_gpu_temp_c = pre.get("gpu", {}).get("temp_c", 0)
    epoch_records = []
    epochs_jsonl = out_dir / "epochs.jsonl"
    run_t0 = time.perf_counter()

    def check_ram_safe(context: str) -> None:
        nonlocal min_free_ram_gb, max_gpu_temp_c
        snap = get_resource_snapshot()
        fr = snap.get("ram_free_gb", 0.0)
        gt = snap.get("gpu", {}).get("temp_c", 0)
        min_free_ram_gb = min(min_free_ram_gb, fr)
        max_gpu_temp_c = max(max_gpu_temp_c, gt)
        if fr < ABORT_RAM_GB:
            raise MemoryError(f"RAM safety stop at {context}: free RAM {fr:.2f} GB < {ABORT_RAM_GB} GB")

    opt = None
    sched = None
    try:
        for epoch in range(total_epochs):
            if epoch == 0:
                for p in model.parameters():
                    p.requires_grad = False
                for p in model.classifier.parameters():
                    p.requires_grad = True
                opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=head_lr, weight_decay=weight_decay)
                sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=head_epochs)
                phase = "head"
            elif epoch == head_epochs:
                for p in model.parameters():
                    p.requires_grad = True
                opt = torch.optim.AdamW(model.parameters(), lr=fine_tune_lr, weight_decay=weight_decay)
                sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=fine_tune_epochs)
                phase = "fine_tune"

            ep_t0 = time.perf_counter()
            gen = torch.Generator()
            gen.manual_seed(args.seed + epoch * 1009)
            ds = _make_dataset(train_rows, training=True, seed=args.seed, epoch=epoch)
            loader = DataLoader(ds, batch_size=batch_size, shuffle=True, num_workers=0, pin_memory=False, generator=gen)

            model.train()
            train_loss_sum = 0.0
            train_correct = 0
            train_seen = 0
            lr_now = float(opt.param_groups[0]["lr"])

            for step, (xb, yb) in enumerate(loader):
                if step > 0 and step % 40 == 0:
                    check_ram_safe(f"epoch {epoch + 1} step {step}")
                xb = xb.to(device, dtype=torch.float32)
                yb = yb.to(device, dtype=torch.long)
                opt.zero_grad(set_to_none=True)
                logits = model(xb)
                loss = crit(logits, yb)
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite loss at epoch {epoch + 1} step {step}")
                loss.backward()
                opt.step()
                train_loss_sum += float(loss.item()) * len(yb)
                train_correct += int((logits.argmax(1) == yb).sum().item())
                train_seen += len(yb)

            sched.step()
            ep_sec = round(time.perf_counter() - ep_t0, 2)
            tr_loss = round(train_loss_sum / max(1, train_seen), 4)
            tr_acc = round(train_correct / max(1, train_seen), 4)

            val_loss = None
            val_acc = None
            if val_rows:
                model.eval()
                vds = _make_dataset(val_rows, training=False, seed=0)
                vloader = DataLoader(vds, batch_size=batch_size, shuffle=False, num_workers=0, pin_memory=False)
                vl_sum = 0.0
                vc = 0
                vs = 0
                with torch.no_grad():
                    for xb, yb in vloader:
                        xb = xb.to(device, dtype=torch.float32)
                        yb = yb.to(device, dtype=torch.long)
                        logits = model(xb)
                        vl_sum += float(crit(logits, yb).item()) * len(yb)
                        vc += int((logits.argmax(1) == yb).sum().item())
                        vs += len(yb)
                val_loss = round(vl_sum / max(1, vs), 4)
                val_acc = round(vc / max(1, vs), 4)

            check_ram_safe(f"end of epoch {epoch + 1}")
            snap = get_resource_snapshot()
            rec = {
                "epoch": epoch + 1,
                "phase": phase,
                "lr": round(lr_now, 7),
                "epoch_sec": ep_sec,
                "train_loss": tr_loss,
                "train_acc": tr_acc,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "ram_free_gb": snap.get("ram_free_gb"),
                "gpu_temp_c": snap.get("gpu", {}).get("temp_c"),
            }
            epoch_records.append(rec)
            with epochs_jsonl.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            log(f"Ep {epoch + 1:02d}/{total_epochs} [{phase}] {ep_sec:.1f}s | tr_loss={tr_loss:.4f} tr_acc={tr_acc:.4f} | val_loss={val_loss} val_acc={val_acc} | RAM_free={rec['ram_free_gb']}GB temp={rec['gpu_temp_c']}C")

    except MemoryError as exc:
        log(f"SAFETY_ABORT_RAM: {exc}")
        write_json(out_dir / "metrics.json", {
            "run_name": run_name,
            "status": "ABORTED_LOW_RAM",
            "reason": str(exc),
            "epochs_completed": len(epoch_records),
            "epoch_records": epoch_records,
            "min_free_ram_gb_observed": min_free_ram_gb,
            "max_gpu_temp_c_observed": max_gpu_temp_c,
        })
        return 2
    except Exception as exc:
        log(f"RUN_FAILED: {type(exc).__name__}: {exc}")
        write_json(out_dir / "metrics.json", {
            "run_name": run_name,
            "status": "FAILED",
            "error": f"{type(exc).__name__}: {exc}",
            "epochs_completed": len(epoch_records),
            "epoch_records": epoch_records,
        })
        return 1

    ckpt_path = out_dir / "model.pt"
    torch.save({
        "model_state_dict": model.state_dict(),
        "architecture": "efficientnet_b0",
        "classes": class_ids,
        "fold": args.fold,
        "seed": args.seed,
        "preparation": parity,
        "epochs": total_epochs,
        "fp32_only": True,
        "mixed_precision": False,
        "batch_size": batch_size,
    }, ckpt_path)
    ckpt_sha = sha256_file(ckpt_path)
    ckpt_mb = round(ckpt_path.stat().st_size / (1024 ** 2), 2)

    val_metrics = evaluate_split(model, val_rows, class_ids, device, batch_size, crit, out_dir, "val")
    dev_test_metrics = evaluate_split(model, dev_test_rows, class_ids, device, batch_size, crit, out_dir, "dev_test")

    total_sec = round(time.perf_counter() - run_t0, 2)
    peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1)
    post = get_resource_snapshot()
    summary = {
        "run_name": run_name,
        "status": "FINISHED",
        "completed_at_utc": utc_now(),
        "experiment": "X3-A",
        "architecture": "efficientnet_b0",
        "fold": args.fold,
        "seed": args.seed,
        "fp32_only": True,
        "mixed_precision": False,
        "batch_size": batch_size,
        "num_workers": 0,
        "cache_gb": 0,
        "preprocessing": parity,
        "hyperparams": {
            "head_epochs": head_epochs,
            "fine_tune_epochs": fine_tune_epochs,
            "head_lr": head_lr,
            "fine_tune_lr": fine_tune_lr,
            "weight_decay": weight_decay,
            "optimizer": "AdamW",
            "scheduler": "CosineAnnealingLR",
        },
        "split_counts": {"train": len(train_rows), "val": len(val_rows), "dev_test": len(dev_test_rows)},
        "total_runtime_sec": total_sec,
        "total_runtime_min": round(total_sec / 60.0, 2),
        "avg_epoch_sec": round(sum(e["epoch_sec"] for e in epoch_records) / len(epoch_records), 2),
        "peak_vram_allocated_mb": peak_vram_mb,
        "min_free_ram_gb_observed": round(min_free_ram_gb, 2),
        "est_peak_ram_used_gb": round(post.get("ram_total_gb", 5.86) - min_free_ram_gb, 2),
        "max_gpu_temp_c_observed": max_gpu_temp_c,
        "checkpoint_path": str(ckpt_path),
        "checkpoint_sha256": ckpt_sha,
        "checkpoint_size_mb": ckpt_mb,
        "val_metrics": val_metrics,
        "dev_test_metrics": dev_test_metrics,
        "epoch_records": epoch_records,
        "locked_test_touched": False,
    }
    write_json(out_dir / "metrics.json", summary)
    log(f"FINISHED {run_name} in {summary['total_runtime_min']} min | val_f1={val_metrics.get('macro_f1')} | dev_test_f1={dev_test_metrics.get('macro_f1')} (crop_sliced={dev_test_metrics['crop_sliced']['macro_f1']}) | peak_vram={peak_vram_mb}MB | min_RAM_free={min_free_ram_gb:.2f}GB | max_temp={max_gpu_temp_c}C")

    del model, opt, sched
    gc.collect()
    torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
