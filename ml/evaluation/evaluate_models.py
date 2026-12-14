"""Evaluate saved Cotton and Groundnut models on untouched test splits."""

import json
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from torch.utils.data import DataLoader

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.training.dataset import MetadataImageDataset, get_eval_transform, load_metadata_splits
from ml.training.train_baseline import build_model


def measure_latency_ms(model: torch.nn.Module, device: torch.device, runs: int = 100) -> float:
    model.eval()
    dummy = torch.randn(1, 3, 224, 224, device=device)
    with torch.no_grad():
        for _ in range(15):
            _ = model(dummy)
        if device.type == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(runs):
            _ = model(dummy)
        if device.type == "cuda":
            torch.cuda.synchronize()
        t1 = time.perf_counter()
    return round(((t1 - t0) / runs) * 1000.0, 3)


def plot_confusion_matrix(cm: np.ndarray, class_names: list, title: str, out_path: str) -> None:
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


def evaluate_model(crop: str, arch: str, device: torch.device) -> dict:
    ckpt_path = os.path.join(_REPO_ROOT, "ml", "models", f"{crop}_{arch}_best.pt")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    class_names = ckpt["class_names"]

    meta_classes, splits = load_metadata_splits(_REPO_ROOT, crop)
    assert class_names == meta_classes, "Checkpoint class_names mismatch metadata.csv"

    test_ds = MetadataImageDataset(splits["test"], transform=get_eval_transform())
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False, num_workers=2)

    model = build_model(arch, len(class_names)).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    all_preds, all_targets = [], []
    with torch.no_grad():
        for imgs, targets in test_loader:
            imgs = imgs.to(device)
            logits = model(imgs)
            all_preds.extend(logits.argmax(dim=1).cpu().tolist())
            all_targets.extend(targets.tolist())

    acc = accuracy_score(all_targets, all_preds)
    mp, mr, mf1, _ = precision_recall_fscore_support(all_targets, all_preds, average="macro", zero_division=0)
    per_p, per_r, per_f1, per_sup = precision_recall_fscore_support(all_targets, all_preds, average=None, zero_division=0)
    cm = confusion_matrix(all_targets, all_preds)
    cls_report = classification_report(all_targets, all_preds, target_names=class_names, digits=4, zero_division=0)

    cm_png = os.path.join(_REPO_ROOT, "ml", "evaluation", f"{crop}_{arch}_cm.png")
    plot_confusion_matrix(cm, class_names, f"{crop.title()} — {arch} Test Confusion Matrix", cm_png)

    model_mb = round(os.path.getsize(ckpt_path) / (1024 * 1024), 2)
    params_m = round(sum(p.numel() for p in model.parameters()) / 1e6, 2)
    latency_ms = measure_latency_ms(model, device)

    return {
        "crop": crop,
        "arch": arch,
        "best_epoch": ckpt["epoch"],
        "val_macro_f1": round(float(ckpt["val_macro_f1"]), 4),
        "test_samples": len(all_targets),
        "accuracy": round(float(acc), 4),
        "macro_precision": round(float(mp), 4),
        "macro_recall": round(float(mr), 4),
        "macro_f1": round(float(mf1), 4),
        "model_mb": model_mb,
        "params_m": params_m,
        "latency_ms": latency_ms,
        "class_names": class_names,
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
        "cm_png": os.path.relpath(cm_png, _REPO_ROOT),
    }


def write_crop_eval_md(crop: str, results: list, out_path: str) -> None:
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"# {crop.title()} Baseline Model Evaluation (Untouched Test Set)\n\n")
        f.write("| Model | Best Epoch | Val Macro F1 | Test Acc | Macro Prec | Macro Recall | Macro F1 | Size (MB) | Params (M) | Latency (ms/img) |\n")
        f.write("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n")
        for r in results:
            f.write(
                f"| `{r['arch']}` | {r['best_epoch']} | {r['val_macro_f1']:.4f} | {r['accuracy']:.4f} | "
                f"{r['macro_precision']:.4f} | {r['macro_recall']:.4f} | **{r['macro_f1']:.4f}** | "
                f"{r['model_mb']} | {r['params_m']} | {r['latency_ms']} |\n"
            )
        f.write("\n")
        for r in results:
            f.write(f"## {r['arch']}\n\n")
            f.write(f"- Confusion matrix: `{r['cm_png']}`\n\n")
            f.write("```text\n" + r["classification_report"] + "\n```\n\n")
        if crop == "cotton":
            f.write("## Special Label Notes\n")
            f.write("- `leaf_reddening` and `leaf_variegation` are uncertain/mixed stress labels (not confirmed infectious diseases).\n")
            f.write("- `herbicide_growth_damage` is abiotic stress.\n")
        elif crop == "groundnut":
            f.write("## Special Label Notes\n")
            f.write("- `leaf_spot_combined` is kept separate from `early_leaf_spot` and `late_leaf_spot`.\n")
            f.write("- `rosette_virus` has limited original samples (`15` test images); monitor its per-class F1 carefully.\n")


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    eval_dir = os.path.join(_REPO_ROOT, "ml", "evaluation")
    os.makedirs(eval_dir, exist_ok=True)

    all_results = {}
    for crop in ("cotton", "groundnut"):
        res_list = [evaluate_model(crop, arch, device) for arch in ("resnet18", "efficientnet_b0")]
        all_results[crop] = res_list
        write_crop_eval_md(crop, res_list, os.path.join(eval_dir, f"{crop}-evaluation.md"))

    comp_path = os.path.join(eval_dir, "model-comparison.md")
    with open(comp_path, "w", encoding="utf-8") as f:
        f.write("# Cotton & Groundnut Baseline Model Comparison\n\n")
        f.write(f"- **Evaluation Device:** `{device}`\n")
        f.write("- **Limitations:** High test-set accuracy on curated research datasets does not guarantee real-world generalization across unseen farm lighting, camera sensors, or regional varieties.\n\n")
        f.write("| Crop | Architecture | Test Acc | Macro F1 | Size (MB) | Latency (ms/img) |\n")
        f.write("| --- | --- | ---: | ---: | ---: | ---: |\n")
        for crop in ("cotton", "groundnut"):
            for r in all_results[crop]:
                f.write(f"| {crop.title()} | `{r['arch']}` | {r['accuracy']:.4f} | **{r['macro_f1']:.4f}** | {r['model_mb']} | {r['latency_ms']} |\n")

    with open(os.path.join(eval_dir, "evaluation_summary.json"), "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)
    print("EVALUATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
