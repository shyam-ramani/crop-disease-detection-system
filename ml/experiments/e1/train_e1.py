"""Experiment E1 training script (isolated under ml/experiments/e1/outputs/).

Preserves the baseline EfficientNet-B0 2-stage transfer-learning recipe so the
only changes vs. baseline E0 are the E1 fixes:
1. EXIF orientation parity (ImageOps.exif_transpose applied once)
2. Resize(256, BILINEAR) -> CenterCrop(224)
3. Quarantined cross-class exact duplicate conflicts
4. Online baseline augmentation (flip + reflect-padded mild rotation), no static _aug1.jpg

Does NOT overwrite ml/models/*, ml/evaluation/*, or ml/datasets/processed/*.
"""

import argparse
import csv
import json
import os
import random
import sys
import time
from collections import Counter
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.transforms import (
    get_e1_eval_transform,
    get_e1_train_transform,
    get_preprocessing_config,
    load_rgb_exif,
)

E1_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data")
E1_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "outputs")


def set_deterministic(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


class E1ImageDataset(Dataset):
    def __init__(self, samples: List[Tuple[str, int]], transform=None) -> None:
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label = self.samples[idx]
        img = load_rgb_exif(path)
        if self.transform is not None:
            img = self.transform(img)
        return img, label


def load_e1_splits(crop: str) -> Tuple[List[str], Dict[str, List[Tuple[str, int]]]]:
    meta_path = os.path.join(E1_DATA_DIR, crop, "metadata.csv")
    if not os.path.isfile(meta_path):
        raise FileNotFoundError(f"Missing E1 metadata: {meta_path}. Run prepare_e1.py first.")

    rows = []
    with open(meta_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            assert str(r["is_augmented"]).strip().lower() == "false", (
                f"Static augmented file found in E1 metadata: {r['original_image_path']}"
            )
            rows.append(r)

    class_names = sorted({r["unified_class"] for r in rows})
    cls_to_idx = {c: i for i, c in enumerate(class_names)}
    splits: Dict[str, List[Tuple[str, int]]] = {"train": [], "val": [], "test": []}
    for r in rows:
        sp = r["split"]
        if sp in splits:
            abs_img = os.path.join(_REPO_ROOT, r["original_image_path"])
            splits[sp].append((abs_img, cls_to_idx[r["unified_class"]]))
    return class_names, splits


def build_efficientnet_b0(num_classes: int) -> nn.Module:
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    in_f = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_f, num_classes)
    return model


def set_trainable_stage(model: nn.Module, stage: int) -> None:
    for p in model.parameters():
        p.requires_grad = False
    if stage == 1:
        for p in model.classifier.parameters():
            p.requires_grad = True
    else:
        for p in model.features[5:].parameters():
            p.requires_grad = True
        for p in model.classifier.parameters():
            p.requires_grad = True


def run_epoch(model, loader, criterion, optimizer, device, train: bool):
    model.train() if train else model.eval()
    total_loss = 0.0
    all_preds, all_targets = [], []
    ctx = torch.enable_grad() if train else torch.no_grad()
    with ctx:
        for imgs, targets in loader:
            imgs = imgs.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            if train:
                optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, targets)
            if train:
                loss.backward()
                optimizer.step()
            total_loss += loss.item() * imgs.size(0)
            preds = logits.argmax(dim=1)
            all_preds.extend(preds.cpu().tolist())
            all_targets.extend(targets.cpu().tolist())

    avg_loss = total_loss / max(1, len(all_targets))
    acc = sum(int(p == t) for p, t in zip(all_preds, all_targets)) / max(1, len(all_targets))
    macro_f1 = f1_score(all_targets, all_preds, average="macro", zero_division=0)
    return avg_loss, acc, macro_f1


def train_e1_crop(
    crop: str,
    seed: int = 42,
    batch_size: int = 32,
    stage1_epochs: int = 4,
    stage2_epochs: int = 12,
    patience: int = 4,
    num_workers: int = 0,
) -> dict:
    set_deterministic(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    class_names, splits = load_e1_splits(crop)
    num_classes = len(class_names)

    train_ds = E1ImageDataset(splits["train"], transform=get_e1_train_transform())
    val_ds = E1ImageDataset(splits["val"], transform=get_e1_eval_transform())

    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
    )

    counts = Counter(lbl for _, lbl in splits["train"])
    total_tr = len(splits["train"])
    raw_weights = [((total_tr / (num_classes * max(1, counts[i]))) ** 0.5) for i in range(num_classes)]
    mean_w = sum(raw_weights) / num_classes
    norm_weights = [round(w / mean_w, 4) for w in raw_weights]
    weight_tensor = torch.tensor(norm_weights, dtype=torch.float32, device=device)

    criterion = nn.CrossEntropyLoss(weight=weight_tensor)
    model = build_efficientnet_b0(num_classes).to(device)

    out_dir = os.path.join(E1_OUT_DIR, crop)
    os.makedirs(out_dir, exist_ok=True)
    ckpt_path = os.path.join(out_dir, f"{crop}_efficientnet_b0_e1_best.pt")
    hist_path = os.path.join(out_dir, "history.csv")
    cfg_path = os.path.join(out_dir, "config.json")

    config = {
        "experiment": "E1",
        "crop": crop,
        "arch": "efficientnet_b0",
        "pretrained_weights": "EfficientNet_B0_Weights.IMAGENET1K_V1",
        "seed": seed,
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU",
        "torch_version": torch.__version__,
        "num_classes": num_classes,
        "class_names": class_names,
        "class_weights": norm_weights,
        "batch_size": batch_size,
        "stage1_epochs": stage1_epochs,
        "stage2_epochs": stage2_epochs,
        "patience": patience,
        "optimizer": "AdamW",
        "stage1_lr": 1e-3,
        "stage2_lr": 2e-4,
        "weight_decay": 1e-4,
        "scheduler": "CosineAnnealingLR(T_max=stage2_epochs)",
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "test_samples": len(splits["test"]),
        "preprocessing": get_preprocessing_config(),
    }

    history = []
    best_val_f1 = -1.0
    best_epoch = 0
    no_improve = 0
    epoch_idx = 0
    t_start = time.time()

    set_trainable_stage(model, stage=1)
    opt1 = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3, weight_decay=1e-4
    )
    for _ in range(stage1_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt1, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt1, device, train=False)
        history.append([epoch_idx, "stage1_frozen", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[E1/{crop}] Ep {epoch_idx:02d} (S1) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": "efficientnet_b0",
                "crop": crop,
                "experiment": "E1",
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)

    set_trainable_stage(model, stage=2)
    opt2 = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()), lr=2e-4, weight_decay=1e-4
    )
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=stage2_epochs)
    for _ in range(stage2_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt2, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt2, device, train=False)
        sched2.step()
        history.append([epoch_idx, "stage2_finetune", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[E1/{crop}] Ep {epoch_idx:02d} (S2) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            no_improve = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": "efficientnet_b0",
                "crop": crop,
                "experiment": "E1",
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"[E1/{crop}] Early stopping at epoch {epoch_idx} (best val_f1={best_val_f1:.4f} at epoch {best_epoch})", flush=True)
                break

    elapsed = round(time.time() - t_start, 2)
    config["best_epoch"] = best_epoch
    config["best_val_macro_f1"] = round(float(best_val_f1), 4)
    config["epochs_run"] = epoch_idx
    config["elapsed_sec"] = elapsed

    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    with open(hist_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "stage", "train_loss", "train_acc", "train_macro_f1", "val_loss", "val_acc", "val_macro_f1"])
        w.writerows(history)

    return {
        "crop": crop,
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(float(best_val_f1), 4),
        "epochs_run": epoch_idx,
        "elapsed_sec": elapsed,
        "device": str(device),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--crops", nargs="+", default=["cotton", "groundnut"])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--stage1-epochs", type=int, default=4)
    parser.add_argument("--stage2-epochs", type=int, default=12)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--num-workers", type=int, default=0)
    args = parser.parse_args()

    for crop in args.crops:
        res = train_e1_crop(
            crop=crop,
            seed=args.seed,
            batch_size=args.batch_size,
            stage1_epochs=args.stage1_epochs,
            stage2_epochs=args.stage2_epochs,
            patience=args.patience,
            num_workers=args.num_workers,
        )
        print("E1_TRAIN_DONE:", json.dumps(res), flush=True)
