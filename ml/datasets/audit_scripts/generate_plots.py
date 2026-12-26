"""Generate audit visualizations under ml/datasets/reports/plots/."""

import os
from collections import Counter, defaultdict
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ml.datasets.audit.discovery import DatasetSpec
from ml.datasets.audit.image_analyzer import ImageRecord


def generate_all_plots(
    specs: List[DatasetSpec],
    records: List[ImageRecord],
    plots_dir: str,
) -> List[str]:
    """Generate all dataset audit plots and return list of created file paths."""
    os.makedirs(plots_dir, exist_ok=True)
    created: List[str] = []

    by_ds: Dict[str, List[ImageRecord]] = defaultdict(list)
    by_crop: Dict[str, List[ImageRecord]] = defaultdict(list)
    for r in records:
        by_ds[r.dataset_id].append(r)
        if r.dataset_id != "chilli_preexisting_loose":
            crop_name = next((s.crop for s in specs if s.dataset_id == r.dataset_id), "unknown")
            by_crop[crop_name].append(r)

    # 1. Dataset-wise image count comparison
    fig, ax = plt.subplots(figsize=(12, 6))
    ds_ids = [s.dataset_id for s in specs]
    counts = [len(by_ds[d]) for d in ds_ids]
    colors = ["#d9534f" if d == "chilli_preexisting_loose" else "#2b7bba" for d in ds_ids]
    bars = ax.barh(ds_ids[::-1], counts[::-1], color=colors[::-1])
    ax.set_xlabel("Total Image Files")
    ax.set_title("Dataset-Wise Image Count Comparison (Red = Redundant Pre-Existing Copy)")
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 150, bar.get_y() + bar.get_height() / 2, f"{int(w):,}", va="center", fontsize=8)
    ax.set_xlim(0, max(counts or [1]) * 1.15)
    plt.tight_layout()
    p1 = os.path.join(plots_dir, "dataset_image_counts.png")
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    created.append(p1)

    # 2. Class-wise image distribution per crop (excluding redundant loose chilli copy)
    for crop_name, recs in sorted(by_crop.items()):
        cls_counts = Counter(f"{r.dataset_id.split('_', 1)[0]} | {r.class_name}" if crop_name == "multi_crop" else r.class_name for r in recs)
        items = sorted(cls_counts.items(), key=lambda x: x[1], reverse=True)[:30]
        labels = [k for k, _ in items][::-1]
        vals = [v for _, v in items][::-1]
        fig, ax = plt.subplots(figsize=(11, max(4, 0.35 * len(labels) + 1.5)))
        bars = ax.barh(labels, vals, color="#3b8d61")
        ax.set_xlabel("Image Count")
        ax.set_title(f"Class-Wise Image Distribution — {crop_name.replace('_', ' ').title()}")
        for bar in bars:
            w = bar.get_width()
            ax.text(w + max(vals) * 0.01, bar.get_y() + bar.get_height() / 2, f"{int(w):,}", va="center", fontsize=8)
        ax.set_xlim(0, max(vals or [1]) * 1.15)
        plt.tight_layout()
        p_crop = os.path.join(plots_dir, f"class_distribution_{crop_name}.png")
        fig.savefig(p_crop, dpi=150)
        plt.close(fig)
        created.append(p_crop)

    # 3. Class imbalance ratio (max_class / min_class) per dataset
    imb_labels = []
    imb_ratios = []
    for s in specs:
        if s.dataset_id == "chilli_preexisting_loose":
            continue
        recs = by_ds[s.dataset_id]
        cc = Counter(r.class_name for r in recs)
        if len(cc) >= 2:
            mx = max(cc.values())
            mn = max(1, min(cc.values()))
            imb_labels.append(s.dataset_id)
            imb_ratios.append(mx / mn)
    fig, ax = plt.subplots(figsize=(11, 5))
    bars = ax.barh(imb_labels[::-1], imb_ratios[::-1], color="#e67e22")
    ax.set_xlabel("Imbalance Ratio (Largest Class / Smallest Class)")
    ax.set_title("Class Imbalance Ratio by Dataset (Lower = More Balanced)")
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 1, bar.get_y() + bar.get_height() / 2, f"{w:.1f}x", va="center", fontsize=8)
    ax.set_xlim(0, max(imb_ratios or [1]) * 1.15)
    plt.tight_layout()
    p3 = os.path.join(plots_dir, "class_imbalance_ratios.png")
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    created.append(p3)

    # 4. Top image dimensions distribution (unique datasets)
    dim_counts = Counter(
        f"{r.width}x{r.height}"
        for r in records
        if not r.corrupted and r.dataset_id != "chilli_preexisting_loose"
    )
    top_dims = dim_counts.most_common(12)[::-1]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh([d for d, _ in top_dims], [c for _, c in top_dims], color="#6c5ce7")
    ax.set_xlabel("Image Count")
    ax.set_title("Top 12 Image Dimensions Across Unique Datasets")
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 150, bar.get_y() + bar.get_height() / 2, f"{int(w):,}", va="center", fontsize=8)
    ax.set_xlim(0, max([c for _, c in top_dims] or [1]) * 1.15)
    plt.tight_layout()
    p4 = os.path.join(plots_dir, "image_dimensions_distribution.png")
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    created.append(p4)

    return created
