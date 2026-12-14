"""Train ResNet18 and EfficientNet-B0 baselines for Cotton and Groundnut."""

import argparse
import csv
import json
import os
import random
import sys
import time
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader
from torchvision import models

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.training.dataset import MetadataImageDataset, get_eval_transform, load_metadata_splits


def set_deterministic(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def build_model(arch: str, num_classes: int):
    if arch == "resnet18":
        m = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m
    if arch == "efficientnet_b0":
        m = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
        in_f = m.classifier[1].in_features
        m.classifier[1] = nn.Linear(in_f, num_classes)
        return m
    raise ValueError(f"Unsupported architecture: {arch}")


def set_trainable_stage(model: nn.Module, arch: str, stage: int) -> None:
    """Stage 1: head only. Stage 2: upper backbone layers + head."""
    for p in model.parameters():
        p.requires_grad = False

    if arch == "resnet18":
        if stage == 1:
            for p in model.fc.parameters():
                p.requires_grad = True
        else:
            for layer in (model.layer3, model.layer4, model.fc):
                for p in layer.parameters():
                    p.requires_grad = True
    elif arch == "efficientnet_b0":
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


def train_crop_model(
    crop: str,
    arch: str,
    seed: int = 42,
    batch_size: int = 32,
    stage1_epochs: int = 4,
    stage2_epochs: int = 12,
    patience: int = 4,
) -> dict:
    set_deterministic(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    class_names, splits = load_metadata_splits(_REPO_ROOT, crop)
    num_classes = len(class_names)

    tfm = get_eval_transform()
    train_ds = MetadataImageDataset(splits["train"], transform=tfm)
    val_ds = MetadataImageDataset(splits["val"], transform=tfm)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=2, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=2, pin_memory=(device.type == "cuda"))

    # Inverse sqrt class weights to stabilize minority classes
    counts = Counter(lbl for _, lbl in splits["train"])
    total_tr = len(splits["train"])
    raw_weights = [((total_tr / (num_classes * max(1, counts[i]))) ** 0.5) for i in range(num_classes)]
    mean_w = sum(raw_weights) / num_classes
    norm_weights = [round(w / mean_w, 4) for w in raw_weights]
    weight_tensor = torch.tensor(norm_weights, dtype=torch.float32, device=device)

    criterion = nn.CrossEntropyLoss(weight=weight_tensor)
    model = build_model(arch, num_classes).to(device)

    models_dir = os.path.join(_REPO_ROOT, "ml", "models")
    eval_dir = os.path.join(_REPO_ROOT, "ml", "evaluation")
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(eval_dir, exist_ok=True)

    ckpt_path = os.path.join(models_dir, f"{crop}_{arch}_best.pt")
    hist_path = os.path.join(eval_dir, f"{crop}_{arch}_history.csv")
    cfg_path = os.path.join(models_dir, f"{crop}_{arch}_config.json")

    config = {
        "crop": crop,
        "arch": arch,
        "seed": seed,
        "device": str(device),
        "num_classes": num_classes,
        "class_names": class_names,
        "class_weights": norm_weights,
        "batch_size": batch_size,
        "stage1_epochs": stage1_epochs,
        "stage2_epochs": stage2_epochs,
        "patience": patience,
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "test_samples": len(splits["test"]),
    }
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    history = []
    best_val_f1 = -1.0
    best_epoch = 0
    no_improve = 0
    epoch_idx = 0
    t_start = time.time()

    # Stage 1: Frozen backbone
    set_trainable_stage(model, arch, stage=1)
    opt1 = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3, weight_decay=1e-4)
    for _ in range(stage1_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt1, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt1, device, train=False)
        history.append([epoch_idx, "stage1_frozen", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[{crop}/{arch}] Ep {epoch_idx:02d} (S1) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": arch,
                "crop": crop,
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)

    # Stage 2: Fine-tune upper layers with CosineAnnealingLR + Early Stopping
    set_trainable_stage(model, arch, stage=2)
    opt2 = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=2e-4, weight_decay=1e-4)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=stage2_epochs)
    for _ in range(stage2_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt2, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt2, device, train=False)
        sched2.step()
        history.append([epoch_idx, "stage2_finetune", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[{crop}/{arch}] Ep {epoch_idx:02d} (S2) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            no_improve = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": arch,
                "crop": crop,
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"[{crop}/{arch}] Early stopping at epoch {epoch_idx} (best val_f1={best_val_f1:.4f} at epoch {best_epoch})", flush=True)
                break

    with open(hist_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "stage", "train_loss", "train_acc", "train_macro_f1", "val_loss", "val_acc", "val_macro_f1"])
        w.writerows(history)

    elapsed = round(time.time() - t_start, 2)
    return {"crop": crop, "arch": arch, "best_val_f1": best_val_f1, "best_epoch": best_epoch, "elapsed_sec": elapsed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--crops", nargs="+", default=["cotton", "groundnut"])
    parser.add_argument("--archs", nargs="+", default=["resnet18", "efficientnet_b0"])
    args = parser.parse_args()

    for crop in args.crops:
        for arch in args.archs:
            res = train_crop_model(crop, arch)
            print("TRAIN_DONE:", res, flush=True)
