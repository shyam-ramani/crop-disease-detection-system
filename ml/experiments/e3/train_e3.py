"""Experiment E3 training script (isolated under ml/experiments/e3/outputs/)."""

import argparse
import csv
import hashlib
import json
import os
import random
import sys
import time
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.train_e1 import (
    E1_DATA_DIR,
    E1ImageDataset,
    build_efficientnet_b0,
    load_e1_splits,
    run_epoch,
    set_deterministic,
    set_trainable_stage,
)
from ml.experiments.e1.transforms import (
    get_e1_eval_transform,
    get_e1_train_transform,
    get_preprocessing_config,
)

E3_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e3", "outputs")

VARIANTS = {
    "e3a": {
        "subdir": "e3a_label_smoothing",
        "label_smoothing": 0.05,
        "backbone_lr": 2e-4,
        "head_lr": 2e-4,
        "description": "Label smoothing (0.05) only",
    },
    "e3b": {
        "subdir": "e3b_discriminative_lr",
        "label_smoothing": 0.0,
        "backbone_lr": 5e-5,
        "head_lr": 2e-4,
        "description": "Discriminative Stage 2 LRs (features[5:]=5e-5, classifier=2e-4) only",
    },
    "e3c": {
        "subdir": "e3c_combined",
        "label_smoothing": 0.05,
        "backbone_lr": 5e-5,
        "head_lr": 2e-4,
        "description": "Combined label smoothing (0.05) + discriminative Stage 2 LRs",
    },
}


def _seed_worker(worker_id: int) -> None:
    worker_seed = torch.initial_seed() % 2**32
    np.random.seed(worker_seed)
    random.seed(worker_seed)


def train_e3_crop(
    variant: str,
    crop: str,
    seed: int = 42,
    batch_size: int = 32,
    stage1_epochs: int = 4,
    stage2_epochs: int = 12,
    patience: int = 4,
    num_workers: int = 2,
) -> dict:
    if variant not in VARIANTS:
        raise ValueError(f"Unknown variant: {variant}")
    vcfg = VARIANTS[variant]

    set_deterministic(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    manifest_path = os.path.join(E1_DATA_DIR, crop, "metadata.csv")
    with open(manifest_path, "rb") as mf:
        manifest_sha256 = hashlib.sha256(mf.read()).hexdigest()

    class_names, splits = load_e1_splits(crop)
    num_classes = len(class_names)

    train_ds = E1ImageDataset(splits["train"], transform=get_e1_train_transform())
    val_ds = E1ImageDataset(splits["val"], transform=get_e1_eval_transform())

    gen = torch.Generator()
    gen.manual_seed(seed)
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
        persistent_workers=(num_workers > 0),
        worker_init_fn=_seed_worker,
        generator=gen,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
        persistent_workers=(num_workers > 0),
    )

    counts = Counter(lbl for _, lbl in splits["train"])
    total_tr = len(splits["train"])
    raw_weights = [((total_tr / (num_classes * max(1, counts[i]))) ** 0.5) for i in range(num_classes)]
    mean_w = sum(raw_weights) / num_classes
    norm_weights = [round(w / mean_w, 4) for w in raw_weights]
    weight_tensor = torch.tensor(norm_weights, dtype=torch.float32, device=device)

    criterion = nn.CrossEntropyLoss(weight=weight_tensor, label_smoothing=vcfg["label_smoothing"])
    model = build_efficientnet_b0(num_classes).to(device)

    out_dir = os.path.join(E3_OUT_DIR, vcfg["subdir"], crop)
    os.makedirs(out_dir, exist_ok=True)
    ckpt_path = os.path.join(out_dir, f"{crop}_efficientnet_b0_{variant}_best.pt")
    hist_path = os.path.join(out_dir, "history.csv")
    cfg_path = os.path.join(out_dir, "config.json")

    config = {
        "experiment": variant.upper(),
        "description": vcfg["description"],
        "crop": crop,
        "arch": "efficientnet_b0",
        "pretrained_weights": "EfficientNet_B0_Weights.IMAGENET1K_V1",
        "seed": seed,
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else "cpu",
        "torch_version": torch.__version__,
        "manifest_path": os.path.relpath(manifest_path, _REPO_ROOT),
        "manifest_sha256": manifest_sha256,
        "num_classes": num_classes,
        "class_names": class_names,
        "class_weights": norm_weights,
        "label_smoothing": vcfg["label_smoothing"],
        "batch_size": batch_size,
        "num_workers": num_workers,
        "stage1_epochs": stage1_epochs,
        "stage2_epochs": stage2_epochs,
        "patience": patience,
        "optimizer": "AdamW",
        "stage1_lr": 1e-3,
        "stage2_backbone_lr": vcfg["backbone_lr"],
        "stage2_head_lr": vcfg["head_lr"],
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

    # Stage 1: Frozen backbone
    set_trainable_stage(model, stage=1)
    opt1 = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3, weight_decay=1e-4)
    for _ in range(stage1_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt1, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt1, device, train=False)
        history.append([epoch_idx, "stage1_frozen", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[{variant.upper()}/{crop}] Ep {epoch_idx:02d} (S1) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": "efficientnet_b0",
                "crop": crop,
                "experiment": variant.upper(),
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)

    # Stage 2: Fine-tune features[5:] + classifier
    set_trainable_stage(model, stage=2)
    param_groups = [
        {"params": list(model.features[5:].parameters()), "lr": vcfg["backbone_lr"]},
        {"params": list(model.classifier.parameters()), "lr": vcfg["head_lr"]},
    ]
    opt2 = torch.optim.AdamW(param_groups, weight_decay=1e-4)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=stage2_epochs)
    for _ in range(stage2_epochs):
        epoch_idx += 1
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt2, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt2, device, train=False)
        sched2.step()
        history.append([epoch_idx, "stage2_finetune", round(tr_loss, 4), round(tr_acc, 4), round(tr_f1, 4), round(va_loss, 4), round(va_acc, 4), round(va_f1, 4)])
        print(f"[{variant.upper()}/{crop}] Ep {epoch_idx:02d} (S2) | tr_loss={tr_loss:.4f} tr_f1={tr_f1:.4f} | val_loss={va_loss:.4f} val_acc={va_acc:.4f} val_f1={va_f1:.4f}", flush=True)
        if va_f1 > best_val_f1:
            best_val_f1 = va_f1
            best_epoch = epoch_idx
            no_improve = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "arch": "efficientnet_b0",
                "crop": crop,
                "experiment": variant.upper(),
                "val_macro_f1": best_val_f1,
                "epoch": best_epoch,
                "config": config,
            }, ckpt_path)
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"[{variant.upper()}/{crop}] Early stopping at epoch {epoch_idx} (best val_f1={best_val_f1:.4f} at epoch {best_epoch})", flush=True)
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
        "variant": variant,
        "crop": crop,
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(float(best_val_f1), 4),
        "epochs_run": epoch_idx,
        "elapsed_sec": elapsed,
        "device": str(device),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", required=True, choices=["e3a", "e3b", "e3c"])
    parser.add_argument("--crops", nargs="+", default=["cotton", "groundnut"])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--stage1-epochs", type=int, default=4)
    parser.add_argument("--stage2-epochs", type=int, default=12)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--num-workers", type=int, default=2)
    args = parser.parse_args()

    for crop in args.crops:
        res = train_e3_crop(
            variant=args.variant,
            crop=crop,
            seed=args.seed,
            batch_size=args.batch_size,
            stage1_epochs=args.stage1_epochs,
            stage2_epochs=args.stage2_epochs,
            patience=args.patience,
            num_workers=args.num_workers,
        )
        print("E3_TRAIN_DONE:", json.dumps(res), flush=True)
