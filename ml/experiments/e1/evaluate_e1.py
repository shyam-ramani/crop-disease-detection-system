"""Evaluate Experiment E1 checkpoints strictly under ml/experiments/e1/outputs/."""

import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from torch.utils.data import DataLoader

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.evaluation.validate_and_benchmark import compute_ece, fit_temperature
from ml.experiments.e1.train_e1 import (
    E1_OUT_DIR,
    E1ImageDataset,
    build_efficientnet_b0,
    load_e1_splits,
)
from ml.experiments.e1.transforms import get_e1_eval_transform


def collect_logits(model, samples, device):
    ds = E1ImageDataset(samples, transform=get_e1_eval_transform())
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=0)
    logits_list, targets_list = [], []
    model.eval()
    with torch.no_grad():
        for imgs, targets in loader:
            logits_list.append(model(imgs.to(device)).cpu())
            targets_list.append(targets)
    return torch.cat(logits_list, dim=0), torch.cat(targets_list, dim=0)


def plot_cm(cm: np.ndarray, class_names: list, title: str, out_path: str) -> None:
    fig, ax = plt.subplots(figsize=(max(8, len(class_names) * 0.9), max(6, len(class_names) * 0.75)))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=class_names,
        yticklabels=class_names,
        ylabel="True Label",
        xlabel="Predicted Label",
        title=title,
    )
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    thresh = cm.max() / 2.0 if cm.max() > 0 else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, format(cm[i, j], "d"), ha="center", va="center",
                    color="white" if cm[i, j] > thresh else "black", fontsize=8)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_curves(hist_path: str, title: str, out_path: str) -> None:
    epochs, tr_loss, va_loss, tr_f1, va_f1 = [], [], [], [], []
    with open(hist_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            epochs.append(int(r["epoch"]))
            tr_loss.append(float(r["train_loss"]))
            va_loss.append(float(r["val_loss"]))
            tr_f1.append(float(r["train_macro_f1"]))
            va_f1.append(float(r["val_macro_f1"]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    ax1.plot(epochs, tr_loss, label="Train Loss", marker="o", markersize=3)
    ax1.plot(epochs, va_loss, label="Val Loss", marker="o", markersize=3)
    ax1.set_title(f"{title} — Loss")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Cross-Entropy Loss")
    ax1.legend()

    ax2.plot(epochs, tr_f1, label="Train Macro F1", marker="o", markersize=3)
    ax2.plot(epochs, va_f1, label="Val Macro F1", marker="o", markersize=3)
    ax2.set_title(f"{title} — Macro F1")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Macro F1")
    ax2.legend()

    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def evaluate_crop(crop: str, device: torch.device) -> dict:
    out_dir = os.path.join(E1_OUT_DIR, crop)
    ckpt_path = os.path.join(out_dir, f"{crop}_efficientnet_b0_e1_best.pt")
    hist_path = os.path.join(out_dir, "history.csv")

    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    class_names = ckpt["class_names"]
    meta_classes, splits = load_e1_splits(crop)
    assert class_names == meta_classes, "Checkpoint class_names mismatch E1 metadata!"

    model = build_efficientnet_b0(len(class_names)).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    val_logits, val_targets = collect_logits(model, splits["val"], device)
    test_logits, test_targets = collect_logits(model, splits["test"], device)

    temp = fit_temperature(val_logits, val_targets)
    val_probs_raw = F.softmax(val_logits, dim=1).numpy()
    val_probs_cal = F.softmax(val_logits / temp, dim=1).numpy()
    test_probs_raw = F.softmax(test_logits, dim=1).numpy()
    test_probs_cal = F.softmax(test_logits / temp, dim=1).numpy()

    preds = test_logits.argmax(dim=1).numpy()
    targets = test_targets.numpy()

    acc = float(accuracy_score(targets, preds))
    bal_acc = float(balanced_accuracy_score(targets, preds))
    mp, mr, mf1, _ = precision_recall_fscore_support(targets, preds, average="macro", zero_division=0)
    per_p, per_r, per_f1, per_sup = precision_recall_fscore_support(targets, preds, average=None, zero_division=0)
    cm = confusion_matrix(targets, preds)
    cls_report = classification_report(targets, preds, target_names=class_names, digits=4, zero_division=0)

    cm_path = os.path.join(out_dir, "confusion_matrix.png")
    plot_cm(cm, class_names, f"{crop.title()} — EfficientNet-B0 E1 Test Confusion Matrix", cm_path)
    curves_path = os.path.join(out_dir, "training_curves.png")
    plot_curves(hist_path, f"{crop.title()} E1", curves_path)

    result = {
        "crop": crop,
        "experiment": "E1",
        "best_epoch": int(ckpt["epoch"]),
        "val_macro_f1": round(float(ckpt["val_macro_f1"]), 4),
        "test_samples": int(len(targets)),
        "accuracy": round(acc, 4),
        "balanced_accuracy": round(bal_acc, 4),
        "macro_precision": round(float(mp), 4),
        "macro_recall": round(float(mr), 4),
        "macro_f1": round(float(mf1), 4),
        "temperature": temp,
        "val_nll_raw": round(float(F.cross_entropy(val_logits, val_targets).item()), 4),
        "val_nll_cal": round(float(F.cross_entropy(val_logits / temp, val_targets).item()), 4),
        "val_ece_raw": round(compute_ece(val_probs_raw, val_targets.numpy()), 4),
        "val_ece_cal": round(compute_ece(val_probs_cal, val_targets.numpy()), 4),
        "test_nll_raw": round(float(F.cross_entropy(test_logits, test_targets).item()), 4),
        "test_nll_cal": round(float(F.cross_entropy(test_logits / temp, test_targets).item()), 4),
        "test_ece_raw": round(compute_ece(test_probs_raw, targets), 4),
        "test_ece_cal": round(compute_ece(test_probs_cal, targets), 4),
        "per_class": [
            {
                "class": class_names[i],
                "precision": round(float(per_p[i]), 4),
                "recall": round(float(per_r[i]), 4),
                "f1": round(float(per_f1[i]), 4),
                "support": int(per_sup[i]),
            }
            for i in range(len(class_names))
        ],
        "classification_report": cls_report,
        "checkpoint_mb": round(os.path.getsize(ckpt_path) / (1024 * 1024), 2),
        "cm_png": os.path.relpath(cm_path, _REPO_ROOT),
        "curves_png": os.path.relpath(curves_path, _REPO_ROOT),
    }

    with open(os.path.join(out_dir, "evaluation.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    return result


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    summary = {}
    for crop in ("cotton", "groundnut"):
        ckpt_path = os.path.join(E1_OUT_DIR, crop, f"{crop}_efficientnet_b0_e1_best.pt")
        if not os.path.isfile(ckpt_path):
            print(f"[E1] Skipping {crop}: checkpoint not found at {ckpt_path}", flush=True)
            continue
        summary[crop] = evaluate_crop(crop, device)
        print(
            f"[E1/{crop}] acc={summary[crop]['accuracy']} | bal_acc={summary[crop]['balanced_accuracy']} | "
            f"macro_f1={summary[crop]['macro_f1']} | T={summary[crop]['temperature']} | "
            f"test_ece={summary[crop]['test_ece_cal']}",
            flush=True,
        )

    out_summary = os.path.join(E1_OUT_DIR, "e1_evaluation_summary.json")
    os.makedirs(E1_OUT_DIR, exist_ok=True)
    with open(out_summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("E1_EVALUATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
