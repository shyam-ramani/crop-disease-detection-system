"""Evaluate Experiment E3 checkpoints strictly under ml/experiments/e3/outputs/."""

import argparse
import json
import os
import sys

import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.evaluation.validate_and_benchmark import compute_ece, fit_temperature
from ml.experiments.e1.evaluate_e1 import collect_logits, plot_cm, plot_curves
from ml.experiments.e1.train_e1 import build_efficientnet_b0, load_e1_splits
from ml.experiments.e3.train_e3 import E3_OUT_DIR, VARIANTS


def evaluate_e3_crop(variant: str, crop: str, device: torch.device) -> dict:
    vcfg = VARIANTS[variant]
    out_dir = os.path.join(E3_OUT_DIR, vcfg["subdir"], crop)
    ckpt_path = os.path.join(out_dir, f"{crop}_efficientnet_b0_{variant}_best.pt")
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

    confused_pairs = sorted(
        [(int(cm[i, j]), class_names[i], class_names[j]) for i in range(len(class_names)) for j in range(len(class_names)) if i != j and cm[i, j] > 0],
        reverse=True,
    )

    cm_path = os.path.join(out_dir, "confusion_matrix.png")
    plot_cm(cm, class_names, f"{crop.title()} — EfficientNet-B0 {variant.upper()} Test Confusion Matrix", cm_path)
    curves_path = os.path.join(out_dir, "training_curves.png")
    plot_curves(hist_path, f"{crop.title()} {variant.upper()}", curves_path)

    result = {
        "crop": crop,
        "experiment": variant.upper(),
        "best_epoch": int(ckpt["epoch"]),
        "val_macro_f1": round(float(ckpt["val_macro_f1"]), 4),
        "test_samples": int(len(targets)),
        "total_errors": int((preds != targets).sum()),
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
        "confused_pairs": confused_pairs,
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", required=True, choices=["e3a", "e3b", "e3c"])
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    vcfg = VARIANTS[args.variant]
    summary = {}
    for crop in ("cotton", "groundnut"):
        summary[crop] = evaluate_e3_crop(args.variant, crop, device)
        print(
            f"[{args.variant.upper()}/{crop}] acc={summary[crop]['accuracy']} | bal_acc={summary[crop]['balanced_accuracy']} | "
            f"macro_f1={summary[crop]['macro_f1']} | T={summary[crop]['temperature']} | "
            f"test_ece={summary[crop]['test_ece_cal']}",
            flush=True,
        )

    out_summary = os.path.join(E3_OUT_DIR, vcfg["subdir"], f"{args.variant}_evaluation_summary.json")
    with open(out_summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"{args.variant.upper()}_EVALUATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
