"""Experiment E5-B2: Isolated 4-Class MobileNetV3-Small Crop/Leaf Gate Training & Evaluation.

Trains and compares:
  1. unweighted: standard CrossEntropyLoss
  2. weighted:   sqrt-inverse-frequency class-weighted CrossEntropyLoss

Classes: ['cotton_leaf', 'groundnut_leaf', 'other_crop_leaf', 'non_plant']
Preserves all E0-E5B1 artifacts untouched.
"""

import csv
import json
import os
import sys
import time
from collections import Counter, defaultdict
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.experiments.e1.train_e1 import set_deterministic
from ml.experiments.e1.transforms import get_e1_eval_transform, get_e1_train_transform, load_rgb_exif

SEED = 42
CLASSES = ["cotton_leaf", "groundnut_leaf", "other_crop_leaf", "non_plant"]
E5B2_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data")
E5B2_OUT_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "outputs")


class GateDataset(Dataset):
    def __init__(self, items: List[Tuple[str, int]], transform) -> None:
        self.items = items
        self.transform = transform

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        rel_path, label = self.items[idx]
        img = load_rgb_exif(os.path.join(_REPO_ROOT, rel_path))
        return self.transform(img), label


def build_mobilenet_v3_small(num_classes: int = 4, pretrained: bool = True) -> nn.Module:
    weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
    model = models.mobilenet_v3_small(weights=weights)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)
    return model


def compute_sqrt_class_weights(labels: List[int], num_classes: int = 4) -> List[float]:
    counts = Counter(labels)
    total = len(labels)
    raw = [((total / (num_classes * max(1, counts[i]))) ** 0.5) for i in range(num_classes)]
    mean_w = sum(raw) / num_classes
    return [round(w / mean_w, 4) for w in raw]


def compute_ece(probs: np.ndarray, targets: np.ndarray, n_bins: int = 15) -> float:
    confs = probs.max(axis=1)
    preds = probs.argmax(axis=1)
    accs = (preds == targets).astype(np.float64)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (confs > bins[i]) & (confs <= bins[i + 1]) if i > 0 else (confs >= bins[i]) & (confs <= bins[i + 1])
        if mask.any():
            ece += (mask.sum() / len(targets)) * abs(accs[mask].mean() - confs[mask].mean())
    return float(ece)


def fit_temperature_val_only(val_logits: np.ndarray, val_targets: np.ndarray) -> float:
    logits_t = torch.tensor(val_logits, dtype=torch.float32)
    targets_t = torch.tensor(val_targets, dtype=torch.long)
    log_temp = nn.Parameter(torch.zeros(1))
    opt = torch.optim.LBFGS([log_temp], lr=0.05, max_iter=100)

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(logits_t / torch.exp(log_temp), targets_t)
        loss.backward()
        return loss

    opt.step(closure)
    return float(torch.clamp(torch.exp(log_temp), 0.1, 10.0).item())


def run_epoch(model, loader, criterion, optimizer, device: torch.device, train: bool) -> Tuple[float, float, float]:
    model.train() if train else model.eval()
    total_loss = 0.0
    preds_all, targets_all = [], []
    with torch.set_grad_enabled(train):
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
            preds_all.extend(logits.argmax(dim=1).cpu().tolist())
            targets_all.extend(targets.cpu().tolist())
    n = max(1, len(targets_all))
    return total_loss / n, accuracy_score(targets_all, preds_all), f1_score(targets_all, preds_all, average="macro", zero_division=0)


def collect_logits(model, loader, device: torch.device) -> Tuple[np.ndarray, np.ndarray]:
    model.eval()
    logits_l, targets_l = [], []
    with torch.no_grad():
        for imgs, targets in loader:
            logits_l.append(model(imgs.to(device, non_blocking=True)).cpu().numpy())
            targets_l.append(targets.numpy())
    return np.concatenate(logits_l, axis=0), np.concatenate(targets_l, axis=0)


def benchmark_latency(model, ckpt_path: str, gpu_device: torch.device) -> dict:
    dummy = torch.randn(1, 3, 224, 224)
    model_cpu = build_mobilenet_v3_small(len(CLASSES), pretrained=False)
    model_cpu.load_state_dict(model.state_dict())
    model_cpu.eval()
    with torch.no_grad():
        for _ in range(10):
            _ = model_cpu(dummy)
        t0 = time.perf_counter()
        for _ in range(100):
            _ = model_cpu(dummy)
        cpu_ms = ((time.perf_counter() - t0) / 100.0) * 1000.0

    gpu_ms = None
    if gpu_device.type == "cuda":
        dummy_g = dummy.to(gpu_device)
        model.eval()
        with torch.no_grad():
            for _ in range(10):
                _ = model(dummy_g)
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            for _ in range(100):
                _ = model(dummy_g)
            torch.cuda.synchronize()
            gpu_ms = ((time.perf_counter() - t0) / 100.0) * 1000.0

    return {
        "params": int(sum(p.numel() for p in model.parameters())),
        "checkpoint_size_mb": round(os.path.getsize(ckpt_path) / (1024 * 1024), 2),
        "cpu_latency_ms": round(cpu_ms, 2),
        "gpu_latency_ms": round(gpu_ms, 2) if gpu_ms is not None else None,
    }


def train_and_evaluate_variant(variant: str, rows: List[dict], stress_rows: List[dict], device: torch.device) -> dict:
    set_deterministic(SEED)
    cls_to_idx = {c: i for i, c in enumerate(CLASSES)}
    splits = {
        sp: [(r["image_path"], cls_to_idx[r["gate_class"]]) for r in rows if r["split"] == sp]
        for sp in ("train", "val", "test")
    }
    test_meta = [r for r in rows if r["split"] == "test"]

    train_ds = GateDataset(splits["train"], transform=get_e1_train_transform())
    val_ds = GateDataset(splits["val"], transform=get_e1_eval_transform())
    test_ds = GateDataset(splits["test"], transform=get_e1_eval_transform())

    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=2, persistent_workers=True, pin_memory=(device.type == "cuda"))
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=2, persistent_workers=True, pin_memory=(device.type == "cuda"))
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False, num_workers=2, pin_memory=(device.type == "cuda"))

    if variant == "weighted":
        cw = compute_sqrt_class_weights([lbl for _, lbl in splits["train"]], len(CLASSES))
        criterion = nn.CrossEntropyLoss(weight=torch.tensor(cw, dtype=torch.float32, device=device))
    else:
        cw = [1.0, 1.0, 1.0, 1.0]
        criterion = nn.CrossEntropyLoss()

    model = build_mobilenet_v3_small(len(CLASSES), pretrained=True).to(device)
    out_dir = os.path.join(E5B2_OUT_DIR, variant)
    os.makedirs(out_dir, exist_ok=True)
    ckpt_path = os.path.join(out_dir, f"mobilenet_v3_small_gate_{variant}_best.pt")

    best_val_f1 = -1.0
    best_epoch = 0
    history = []
    t_start = time.time()

    # Stage 1: frozen backbone
    for p in model.features.parameters():
        p.requires_grad = False
    for p in model.classifier.parameters():
        p.requires_grad = True
    opt1 = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3, weight_decay=1e-4)
    ep = 0
    for _ in range(3):
        ep += 1
        tl, ta, tf = run_epoch(model, train_loader, criterion, opt1, device, train=True)
        vl, va, vf = run_epoch(model, val_loader, criterion, opt1, device, train=False)
        history.append([ep, "stage1", round(tl, 4), round(ta, 4), round(tf, 4), round(vl, 4), round(va, 4), round(vf, 4)])
        print(f"[E5-B2/{variant}] Ep {ep:02d} S1 | tr_f1={tf:.4f} val_f1={vf:.4f}", flush=True)
        if vf > best_val_f1:
            best_val_f1, best_epoch = vf, ep
            torch.save({"model_state_dict": model.state_dict(), "class_names": CLASSES, "variant": variant, "epoch": ep, "val_macro_f1": vf}, ckpt_path)

    # Stage 2: full fine-tune
    for p in model.parameters():
        p.requires_grad = True
    opt2 = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-4)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=10)
    no_imp = 0
    for _ in range(10):
        ep += 1
        tl, ta, tf = run_epoch(model, train_loader, criterion, opt2, device, train=True)
        vl, va, vf = run_epoch(model, val_loader, criterion, opt2, device, train=False)
        sched2.step()
        history.append([ep, "stage2", round(tl, 4), round(ta, 4), round(tf, 4), round(vl, 4), round(va, 4), round(vf, 4)])
        print(f"[E5-B2/{variant}] Ep {ep:02d} S2 | tr_f1={tf:.4f} val_f1={vf:.4f}", flush=True)
        if vf > best_val_f1:
            best_val_f1, best_epoch, no_imp = vf, ep, 0
            torch.save({"model_state_dict": model.state_dict(), "class_names": CLASSES, "variant": variant, "epoch": ep, "val_macro_f1": vf}, ckpt_path)
        else:
            no_imp += 1
            if no_imp >= 4:
                break

    duration_s = round(time.time() - t_start, 2)
    with open(os.path.join(out_dir, "history.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "stage", "train_loss", "train_acc", "train_macro_f1", "val_loss", "val_acc", "val_macro_f1"])
        w.writerows(history)

    # Load best checkpoint & calibrate temperature on val/ ONLY
    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["model_state_dict"])
    model.eval()

    val_logits, val_targets = collect_logits(model, val_loader, device)
    temp = fit_temperature_val_only(val_logits, val_targets)

    test_logits, test_targets = collect_logits(model, test_loader, device)
    raw_probs = torch.softmax(torch.tensor(test_logits), dim=1).numpy()
    cal_probs = torch.softmax(torch.tensor(test_logits / temp), dim=1).numpy()
    preds = cal_probs.argmax(axis=1)

    cm = confusion_matrix(test_targets, preds, labels=list(range(len(CLASSES))))
    rep = classification_report(test_targets, preds, target_names=CLASSES, output_dict=True, zero_division=0)
    ovr_auroc = {}
    for i, cname in enumerate(CLASSES):
        ovr_auroc[cname] = round(float(roc_auc_score((test_targets == i).astype(int), cal_probs[:, i])), 4)

    # Operational error breakdown
    cot_idx, gnd_idx, oth_idx, np_idx = 0, 1, 2, 3
    cot_mask = test_targets == cot_idx
    gnd_mask = test_targets == gnd_idx
    oth_mask = test_targets == oth_idx
    np_mask = test_targets == np_idx

    safety_metrics = {
        "cotton_rejected_as_other_crop_rate": round(float((preds[cot_mask] == oth_idx).mean()), 4),
        "cotton_rejected_as_non_plant_rate": round(float((preds[cot_mask] == np_idx).mean()), 4),
        "groundnut_rejected_as_other_crop_rate": round(float((preds[gnd_mask] == oth_idx).mean()), 4),
        "groundnut_rejected_as_non_plant_rate": round(float((preds[gnd_mask] == np_idx).mean()), 4),
        "other_crop_accepted_as_cotton_or_groundnut_rate": round(float(np.isin(preds[oth_mask], [cot_idx, gnd_idx]).mean()), 4),
        "other_crop_rejected_rate": round(float(np.isin(preds[oth_mask], [oth_idx, np_idx]).mean()), 4),
        "non_plant_accepted_as_any_crop_leaf_rate": round(float(np.isin(preds[np_mask], [cot_idx, gnd_idx, oth_idx]).mean()), 4),
        "non_plant_accepted_as_target_crop_rate": round(float(np.isin(preds[np_mask], [cot_idx, gnd_idx]).mean()), 4),
        "non_plant_rejected_rate": round(float((preds[np_mask] == np_idx).mean()), 4),
        "crop_leaves_incorrectly_rejected_as_non_plant_rate": round(float((preds[~np_mask] == np_idx).mean()), 4),
    }

    # Source-wise test accuracy
    by_source = defaultdict(list)
    for i, r in enumerate(test_meta):
        by_source[r["source_dataset"]].append(int(preds[i] == test_targets[i]))
    source_acc = {src: {"n": len(v), "accuracy": round(sum(v) / len(v), 4)} for src, v in sorted(by_source.items())}

    # Stress test on excluded blurry_candidate (np_00446)
    stress_eval = []
    if stress_rows:
        tf_eval = get_e1_eval_transform()
        for sr in stress_rows:
            rgb = load_rgb_exif(os.path.join(_REPO_ROOT, sr["image_path"]))
            ten = tf_eval(rgb).unsqueeze(0).to(device)
            with torch.no_grad():
                p = torch.softmax(model(ten) / temp, dim=1).squeeze(0).cpu().numpy()
            stress_eval.append({
                "image_id": sr.get("image_id", ""),
                "true_class": sr["gate_class"],
                "predicted_class": CLASSES[int(p.argmax())],
                "confidence": round(float(p.max()), 4),
            })

    # Confusion Matrix plot
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(CLASSES)))
    ax.set_yticks(range(len(CLASSES)))
    ax.set_xticklabels(CLASSES, rotation=30, ha="right")
    ax.set_yticklabels(CLASSES)
    for r_i in range(len(CLASSES)):
        for c_i in range(len(CLASSES)):
            ax.text(c_i, r_i, str(cm[r_i, c_i]), ha="center", va="center", color="white" if cm[r_i, c_i] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(f"E5-B2 MobileNetV3-Small ({variant})")
    plt.tight_layout()
    fig.savefig(os.path.join(out_dir, "confusion_matrix.png"), dpi=150)
    plt.close(fig)

    bench = benchmark_latency(model, ckpt_path, device)
    raw_nll = float(F.cross_entropy(torch.tensor(test_logits), torch.tensor(test_targets)).item())
    cal_nll = float(F.cross_entropy(torch.tensor(test_logits / temp), torch.tensor(test_targets)).item())

    return {
        "variant": variant,
        "seed": SEED,
        "class_weights": cw,
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(best_val_f1, 4),
        "training_duration_s": duration_s,
        "temperature_val_only": round(temp, 4),
        "test_metrics": {
            "accuracy": round(float(accuracy_score(test_targets, preds)), 4),
            "balanced_accuracy": round(float(balanced_accuracy_score(test_targets, preds)), 4),
            "macro_f1": round(float(f1_score(test_targets, preds, average="macro", zero_division=0)), 4),
            "weighted_f1": round(float(f1_score(test_targets, preds, average="weighted", zero_division=0)), 4),
            "raw_nll": round(raw_nll, 4),
            "calibrated_nll": round(cal_nll, 4),
            "raw_ece": round(compute_ece(raw_probs, test_targets), 4),
            "calibrated_ece": round(compute_ece(cal_probs, test_targets), 4),
            "ovr_auroc": ovr_auroc,
            "per_class": {c: {k: round(float(v), 4) for k, v in rep[c].items()} for c in CLASSES},
            "confusion_matrix": cm.tolist(),
        },
        "safety_metrics": safety_metrics,
        "by_source": source_acc,
        "stress_eval": stress_eval,
        "benchmark": bench,
    }


def main() -> None:
    os.makedirs(E5B2_OUT_DIR, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with open(os.path.join(E5B2_DATA_DIR, "gate_manifest.csv"), "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(os.path.join(E5B2_DATA_DIR, "gate_stress_manifest.csv"), "r", encoding="utf-8") as f:
        stress_rows = list(csv.DictReader(f))

    results = {}
    for variant in ("unweighted", "weighted"):
        results[variant] = train_and_evaluate_variant(variant, rows, stress_rows, device)

    with open(os.path.join(E5B2_OUT_DIR, "e5b2_gate_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("E5B2_TRAINING_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
