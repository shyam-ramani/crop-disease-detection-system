"""Isolated Tomato Leaf Disease trainer (supports efficientnet_b0, resnet18, mobilenet_v3_small).

Strict safety rules:
- Reads ONLY train/val from ml/experiments/tomato/split_manifest.csv (test is NEVER read during training).
- Does NOT touch Cotton/Groundnut models, datasets, or locked artifacts.
- FP32 only (mixed precision OFF for GTX 1650 stability), num_workers=0, zero caching.
- Requires >= 1.2 GB free RAM before importing torch; aborts safely below 0.3 GB.
- Saves best_val_loss.pt, last.pt, metrics.json, and logs under D:\\SmartCropHealth_Tomato_Runs\\<exp>\\.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import gc
import hashlib
import json
import os
import random
import shutil
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
RUNS_ROOT = Path(r"D:\SmartCropHealth_Tomato_Runs")
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
MIN_LAUNCH_RAM_GB = 1.2
ABORT_RAM_GB = 0.3


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def free_ram_gb() -> float:
    st = _MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return round(st.ullAvailPhys / (1024 ** 3), 2)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for ch in iter(lambda: f.read(1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    out_dir = RUNS_ROOT / cfg["experiment"]
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "run.log"

    def log(msg: str) -> None:
        line = f"[{datetime.now(timezone.utc).isoformat(timespec='seconds')}] {msg}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    fr = free_ram_gb()
    dfree = round(shutil.disk_usage("D:\\").free / (1024 ** 3), 2)
    log(f"Pre-flight {cfg['experiment']}: RAM free={fr} GB, D free={dfree} GB")
    if fr < MIN_LAUNCH_RAM_GB:
        log(f"ABORT_LOW_RAM: {fr} GB < {MIN_LAUNCH_RAM_GB} GB")
        (out_dir / "metrics.json").write_text(json.dumps({"status": "SKIPPED_LOW_RAM", "ram_free_gb": fr}, indent=2), encoding="utf-8")
        return 2
    if dfree < 4.0:
        raise RuntimeError(f"Insufficient D: disk space ({dfree} GB)")

    import numpy as np
    import torch
    import torch.nn as nn
    from PIL import Image, ImageOps
    from sklearn.metrics import f1_score
    from torch.utils.data import DataLoader, Dataset
    from torchvision import models, transforms

    seed = int(cfg["seed"])
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    rows = list(csv.DictReader((HERE / "split_manifest.csv").open(encoding="utf-8")))
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "val"]
    classes = sorted({r["canonical_class"] for r in train_rows})
    c2i = {c: i for i, c in enumerate(classes)}

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(cfg["image_size"], scale=(0.6, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(25),
        transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    val_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(cfg["image_size"]),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    class TomatoDS(Dataset):
        def __init__(self, items, tf):
            self.items = items
            self.tf = tf

        def __len__(self):
            return len(self.items)

        def __getitem__(self, i):
            r = self.items[i]
            with Image.open(REPO_ROOT / r["rel_path"]) as im:
                rgb = ImageOps.exif_transpose(im).convert("RGB")
            return self.tf(rgb), c2i[r["canonical_class"]]

    arch = cfg["architecture"]
    if arch == "efficientnet_b0":
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
        head = model.classifier
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(classes))
    elif arch == "resnet18":
        model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        model.fc = nn.Linear(model.fc.in_features, len(classes))
        head = model.fc
    elif arch == "mobilenet_v3_small":
        model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.IMAGENET1K_V1)
        head = model.classifier
        model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(classes))
    else:
        raise ValueError(f"Unsupported arch: {arch}")
    model = model.to(device)

    counts = Counter(r["canonical_class"] for r in train_rows)
    if cfg.get("class_weighted_ce"):
        total = sum(counts.values())
        w = torch.tensor([total / (len(classes) * counts[c]) for c in classes], dtype=torch.float32, device=device)
    else:
        w = None
    crit = nn.CrossEntropyLoss(weight=w, label_smoothing=float(cfg.get("label_smoothing", 0.0)))

    total_ep = cfg["head_epochs"] + cfg["fine_tune_epochs"]
    best_val_loss = float("inf")
    best_epoch = 0
    bad_epochs = 0
    history = []
    t0 = time.perf_counter()
    torch.cuda.reset_peak_memory_stats(device)

    for ep in range(total_ep):
        if ep == 0:
            for p in model.parameters():
                p.requires_grad = False
            for p in head.parameters():
                p.requires_grad = True
            opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=cfg["head_lr"], weight_decay=cfg["weight_decay"])
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, cfg["head_epochs"]))
            phase = "head"
        elif ep == cfg["head_epochs"]:
            for p in model.parameters():
                p.requires_grad = True
            opt = torch.optim.AdamW(model.parameters(), lr=cfg["fine_tune_lr"], weight_decay=cfg["weight_decay"])
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, cfg["fine_tune_epochs"]))
            phase = "fine_tune"

        if free_ram_gb() < ABORT_RAM_GB:
            log(f"SAFETY_ABORT_RAM at ep {ep + 1}")
            return 2

        ep_t = time.perf_counter()
        tr_loader = DataLoader(TomatoDS(train_rows, train_tf), batch_size=cfg["batch_size"], shuffle=True, num_workers=0)
        model.train()
        tl_sum = tc = ts = 0.0
        for xb, yb in tr_loader:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad(set_to_none=True)
            out = model(xb)
            loss = crit(out, yb)
            loss.backward()
            opt.step()
            tl_sum += float(loss.item()) * len(yb)
            tc += int((out.argmax(1) == yb).sum().item())
            ts += len(yb)
        sched.step()

        va_loader = DataLoader(TomatoDS(val_rows, val_tf), batch_size=cfg["batch_size"], shuffle=False, num_workers=0)
        model.eval()
        vl_sum = 0.0
        yt, yp = [], []
        with torch.no_grad():
            for xb, yb in va_loader:
                xb, yb = xb.to(device), yb.to(device)
                out = model(xb)
                vl_sum += float(crit(out, yb).item()) * len(yb)
                yt.extend(yb.cpu().tolist())
                yp.extend(out.argmax(1).cpu().tolist())
        vloss = round(vl_sum / max(1, len(yt)), 4)
        vf1 = round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4)
        vacc = round(float((np.array(yt) == np.array(yp)).mean()), 4)
        rec = {"epoch": ep + 1, "phase": phase, "sec": round(time.perf_counter() - ep_t, 1), "train_loss": round(tl_sum / ts, 4), "train_acc": round(tc / ts, 4), "val_loss": vloss, "val_acc": vacc, "val_macro_f1": vf1, "ram_free_gb": free_ram_gb()}
        history.append(rec)
        log(f"Ep {ep+1:02d}/{total_ep} [{phase}] {rec['sec']}s | tr_loss={rec['train_loss']:.4f} tr_acc={rec['train_acc']:.4f} | val_loss={vloss:.4f} val_acc={vacc:.4f} val_f1={vf1:.4f} | RAM={rec['ram_free_gb']}GB")

        payload = {"model_state_dict": model.state_dict(), "architecture": arch, "classes": classes, "epoch": ep + 1, "config": cfg, "preprocessing": {"resize": 256, "crop": cfg["image_size"], "mean": IMAGENET_MEAN, "std": IMAGENET_STD}}
        torch.save(payload, out_dir / "last.pt")
        if vloss < best_val_loss:
            best_val_loss = vloss
            best_epoch = ep + 1
            bad_epochs = 0
            torch.save(payload, out_dir / "best_val_loss.pt")
        else:
            bad_epochs += 1
            if ep >= cfg["head_epochs"] and bad_epochs >= cfg["patience"]:
                log(f"Early stopping at epoch {ep + 1} (best epoch {best_epoch}, val_loss {best_val_loss:.4f})")
                break

    summary = {
        "status": "FINISHED",
        "config": cfg,
        "classes": classes,
        "train_count": len(train_rows),
        "val_count": len(val_rows),
        "best_epoch": best_epoch,
        "best_val_loss": best_val_loss,
        "runtime_min": round((time.perf_counter() - t0) / 60.0, 2),
        "peak_vram_mb": round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1),
        "best_sha256": sha256_file(out_dir / "best_val_loss.pt"),
        "history": history,
        "test_set_touched": False,
    }
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    del model
    gc.collect()
    torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
