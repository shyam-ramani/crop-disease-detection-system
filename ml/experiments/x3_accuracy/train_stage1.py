"""Isolated Stage 1 baseline trainer (one run per fresh Python process).

Reads ONLY train/val rows from ml/experiments/x3_accuracy/data/cleaned_manifest.csv.
Locked test sets are NEVER read, opened, or referenced.

Strictly enforces:
- FP32 only (mixed precision OFF)
- batch_size = 16, num_workers = 0, zero image caching
- x3_pre_1 preprocessing with parity check
- >= 1.2 GB free RAM before launch; safe abort if free RAM < 0.3 GB
- Writes all outputs strictly to D:\\SmartCropHealth_X3_Runs\\stage1\\<run_name>\\
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import random
import time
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

# Exact 4 classes missing val photos in full split (all groundnut missing val in D2)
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


def build_model(arch: str, num_classes: int = 16):
    import torch.nn as nn
    from torchvision import models

    if arch == "efficientnet_b0":
        m = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
        m.classifier[1] = nn.Linear(m.classifier[1].in_features, num_classes)
        return m
    if arch == "resnet18":
        m = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m
    raise ValueError(f"Unsupported architecture: {arch}")


def set_head_only(model, arch: str) -> None:
    for p in model.parameters():
        p.requires_grad = False
    head = model.classifier if arch == "efficientnet_b0" else model.fc
    for p in head.parameters():
        p.requires_grad = True


def set_all_trainable(model) -> None:
    for p in model.parameters():
        p.requires_grad = True


def _make_dataset(rows: list, training: bool, seed: int, epoch: int = 0):
    import torch
    from torch.utils.data import Dataset

    from ml.cloud import x3

    class X3StreamDataset(Dataset):
        """Zero-cache streaming dataset using canonical x3_pre_1 preprocessing."""

        def __len__(self) -> int:
            return len(rows)

        def __getitem__(self, idx: int):
            r = rows[idx]
            data = (REPO_ROOT / r["original_path"]).read_bytes()
            if training:
                arr = x3.for_training(data, "light", [seed, epoch, idx])
            else:
                arr = x3.for_model(data)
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
    y_true, y_pred = [], []
    with torch.no_grad():
        for xb, yb in loader:
            xb = xb.to(device, dtype=torch.float32)
            yb = yb.to(device, dtype=torch.long)
            logits = model(xb)
            loss = crit(logits, yb)
            total_loss += float(loss.item()) * len(yb)
            y_true.extend(yb.cpu().tolist())
            y_pred.extend(logits.argmax(1).cpu().tolist())

    y_true_arr = np.array(y_true, dtype=np.int64)
    y_pred_arr = np.array(y_pred, dtype=np.int64)
    present = sorted(set(y_true_arr.tolist()))
    avg_loss = round(total_loss / max(1, len(rows)), 4)
    acc = round(float((y_true_arr == y_pred_arr).mean()), 4)
    macro_f1 = round(float(f1_score(y_true_arr, y_pred_arr, labels=present, average="macro", zero_division=0)), 4)
    weighted_f1 = round(float(f1_score(y_true_arr, y_pred_arr, labels=present, average="weighted", zero_division=0)), 4)

    # Per-class precision, recall, F1, support (all 16 classes listed explicitly)
    p, r, f, s = precision_recall_fscore_support(y_true_arr, y_pred_arr, labels=list(range(len(class_ids))), zero_division=0)
    per_class_rows = []
    for idx, cid in enumerate(class_ids):
        per_class_rows.append({
            "output": idx,
            "class_id": cid,
            "support": int(s[idx]),
            "precision": round(float(p[idx]), 4) if s[idx] > 0 else "",
            "recall": round(float(r[idx]), 4) if s[idx] > 0 else "",
            "f1": round(float(f[idx]), 4) if s[idx] > 0 else "",
        })
    write_csv(out_dir / f"per_class_{split_name}.csv", ["output", "class_id", "support", "precision", "recall", "f1"], per_class_rows)

    # Confusion matrix (16x16 with class names)
    cm = confusion_matrix(y_true_arr, y_pred_arr, labels=list(range(len(class_ids))))
    cm_rows = []
    for i, cid in enumerate(class_ids):
        row = {"true_class": cid}
        for j, pcid in enumerate(class_ids):
            row[pcid] = int(cm[i, j])
        cm_rows.append(row)
    write_csv(out_dir / f"confusion_{split_name}.csv", ["true_class", *class_ids], cm_rows)

    # Also compute mean recall over present classes
    recalls_present = [float(r[idx]) for idx in present]
    mean_recall = round(sum(recalls_present) / len(recalls_present), 4) if recalls_present else 0.0

    return {
        "photos": len(rows),
        "classes_present": len(present),
        "loss": avg_loss,
        "accuracy": acc,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "mean_recall": mean_recall,
        "missing_classes": [class_ids[i] for i in range(len(class_ids)) if i not in present],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True, choices=["X3-A", "X3-R18"])
    ap.add_argument("--arch", required=True, choices=["efficientnet_b0", "resnet18"])
    ap.add_argument("--fold", required=True, choices=["D1", "D2", "full"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--head-epochs", type=int, default=3)
    ap.add_argument("--fine-tune-epochs", type=int, default=9)
    ap.add_argument("--head-lr", type=float, default=1e-3)
    ap.add_argument("--fine-tune-lr", type=float, default=2e-4)
    ap.add_argument("--weight-decay", type=float, default=1e-4)
    args = ap.parse_args()

    run_name = f"{args.exp}_{args.fold}_seed{args.seed}"
    out_dir = RUNS_ROOT / "stage1" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "run.log"

    def log(msg: str) -> None:
        line = f"[{utc_now()}] {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    # Pre-flight resource gate
    pre = get_resource_snapshot()
    log(f"Starting {run_name} (arch={args.arch}, fold={args.fold}, seed={args.seed}, bs={args.batch_size}, FP32, mixed_precision=False, workers=0, cache=0)")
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

    # Heavy imports ONLY after pre-flight RAM/disk gate passes
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader

    from ml.cloud import x3

    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        raise RuntimeError("CUDA GPU not available; aborting Stage 1 GPU run.")

    # Load ONLY train/val rows from cleaned_manifest.csv (NEVER touch locked tests)
    class_map = read_json(X3_LOCKED_DATA / "class_map.json")
    class_ids = [c["class_id"] for c in class_map["classes"]]
    all_cleaned = read_csv(DATA_DIR / "cleaned_manifest.csv")
    tv_rows = [r for r in all_cleaned if r["role"] in ("train", "val")]

    if args.fold == "full":
        train_rows = [r for r in tv_rows if r["role"] == "train"]
        val_rows = [r for r in tv_rows if r["role"] == "val"]
        dev_test_rows = []
    else:
        train_rows = [r for r in tv_rows if r[args.fold] == "train"]
        val_rows = [r for r in tv_rows if r[args.fold] == "val"]
        dev_test_rows = [r for r in tv_rows if r[args.fold] == "dev_test"]

    # Preprocessing parity check on 2 real training photos
    sample_bytes = [(REPO_ROOT / r["original_path"]).read_bytes() for r in train_rows[:2]]
    parity = x3.check_parity(sample_bytes)
    log(f"Preprocessing parity verified: {parity}")
    log(f"Split sizes: train={len(train_rows)}, val={len(val_rows)}, dev_test={len(dev_test_rows)}")

    model = build_model(args.arch, num_classes=len(class_ids)).to(device)
    crit = nn.CrossEntropyLoss()
    total_epochs = args.head_epochs + args.fine_tune_epochs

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

    # Stage A: head-only, Stage B: full fine-tune (cosine schedule)
    opt = None
    sched = None
    try:
        for epoch in range(total_epochs):
            if epoch == 0:
                set_head_only(model, args.arch)
                opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.head_lr, weight_decay=args.weight_decay)
                sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.head_epochs))
                phase = "head"
            elif epoch == args.head_epochs:
                set_all_trainable(model)
                opt = torch.optim.AdamW(model.parameters(), lr=args.fine_tune_lr, weight_decay=args.weight_decay)
                sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.fine_tune_epochs))
                phase = "fine_tune"

            ep_t0 = time.perf_counter()
            gen = torch.Generator()
            gen.manual_seed(args.seed + epoch * 1009)
            ds = _make_dataset(train_rows, training=True, seed=args.seed, epoch=epoch)
            loader = DataLoader(ds, batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=False, generator=gen)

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

            # Lightweight val loss & accuracy each epoch
            val_loss = None
            val_acc = None
            if val_rows:
                model.eval()
                vds = _make_dataset(val_rows, training=False, seed=0)
                vloader = DataLoader(vds, batch_size=args.batch_size, shuffle=False, num_workers=0, pin_memory=False)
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

    # Save final checkpoint (last epoch, matching X3 plan rule)
    ckpt_path = out_dir / "model.pt"
    torch.save({
        "model_state_dict": model.state_dict(),
        "architecture": args.arch,
        "classes": class_ids,
        "fold": args.fold,
        "seed": args.seed,
        "preparation": parity,
        "epochs": total_epochs,
        "fp32_only": True,
        "mixed_precision": False,
        "batch_size": args.batch_size,
    }, ckpt_path)
    ckpt_sha = sha256_file(ckpt_path)
    ckpt_mb = round(ckpt_path.stat().st_size / (1024 ** 2), 2)

    # Full detailed evaluation on val and (for D1/D2) dev_test ONLY
    val_metrics = evaluate_split(model, val_rows, class_ids, device, args.batch_size, crit, out_dir, "val")
    dev_test_metrics = evaluate_split(model, dev_test_rows, class_ids, device, args.batch_size, crit, out_dir, "dev_test") if dev_test_rows else {"photos": 0}

    total_sec = round(time.perf_counter() - run_t0, 2)
    peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1)
    post = get_resource_snapshot()
    est_peak_ram_used_gb = round(post.get("ram_total_gb", 5.86) - min_free_ram_gb, 2)

    summary = {
        "run_name": run_name,
        "status": "FINISHED",
        "completed_at_utc": utc_now(),
        "experiment": args.exp,
        "architecture": args.arch,
        "fold": args.fold,
        "seed": args.seed,
        "fp32_only": True,
        "mixed_precision": False,
        "batch_size": args.batch_size,
        "num_workers": 0,
        "cache_gb": 0,
        "preprocessing": parity,
        "hyperparams": {
            "head_epochs": args.head_epochs,
            "fine_tune_epochs": args.fine_tune_epochs,
            "head_lr": args.head_lr,
            "fine_tune_lr": args.fine_tune_lr,
            "weight_decay": args.weight_decay,
            "optimizer": "AdamW",
            "scheduler": "CosineAnnealingLR",
        },
        "split_counts": {"train": len(train_rows), "val": len(val_rows), "dev_test": len(dev_test_rows)},
        "total_runtime_sec": total_sec,
        "total_runtime_min": round(total_sec / 60.0, 2),
        "avg_epoch_sec": round(sum(e["epoch_sec"] for e in epoch_records) / len(epoch_records), 2),
        "peak_vram_allocated_mb": peak_vram_mb,
        "min_free_ram_gb_observed": round(min_free_ram_gb, 2),
        "est_peak_ram_used_gb": est_peak_ram_used_gb,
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
    log(f"FINISHED {run_name} in {summary['total_runtime_min']} min | val_f1={val_metrics.get('macro_f1')} | dev_test_f1={dev_test_metrics.get('macro_f1')} | peak_vram={peak_vram_mb}MB | min_RAM_free={min_free_ram_gb:.2f}GB | max_temp={max_gpu_temp_c}C")

    del model, opt, sched
    gc.collect()
    torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
