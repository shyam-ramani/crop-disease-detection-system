"""Experiment E1 dataset preparation with strict cross-class conflict quarantine.

Does NOT modify:
- ml/datasets/raw/*
- ml/datasets/processed/*
- ml/datasets/reports/*
- ml/models/*

All outputs are written strictly under ml/experiments/e1/data/.
"""

import csv
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Tuple

from PIL import Image, ImageOps

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_dhash
from ml.datasets.audit_scripts.prepare_cotton_groundnut import (
    IMAGE_EXTS,
    LABEL_MAP,
    SEED,
    SOURCES,
    group_near_duplicates,
)

E1_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data")


def inspect_raw_exif(args: tuple) -> dict:
    crop, source_ds, license_str, orig_class, unified_class, bio_cat, path = args
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    sha256 = h.hexdigest()

    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            w, h_px = im.size
            fmt = im.format or ""
            mode = im.mode
            dhash = compute_dhash(im)
        return {
            "crop": crop,
            "source_dataset": source_ds,
            "license": license_str,
            "orig_class": orig_class,
            "unified_class": unified_class,
            "bio_cat": bio_cat,
            "path": path,
            "rel_path": os.path.relpath(path, _REPO_ROOT),
            "sha256": sha256,
            "dhash": dhash,
            "width": w,
            "height": h_px,
            "format": fmt,
            "mode": mode,
            "corrupted": False,
        }
    except Exception as exc:
        return {
            "crop": crop,
            "source_dataset": source_ds,
            "license": license_str,
            "orig_class": orig_class,
            "unified_class": unified_class,
            "bio_cat": bio_cat,
            "path": path,
            "rel_path": os.path.relpath(path, _REPO_ROOT),
            "sha256": sha256,
            "dhash": None,
            "width": 0,
            "height": 0,
            "format": "",
            "mode": "",
            "corrupted": True,
            "error": str(exc),
        }


def assign_group_splits_e1(items: List[dict], seed: int = SEED) -> None:
    """Assign 70/15/15 train/val/test respecting dup_group_id and stratifying by majority (class, source)."""
    rng = random.Random(seed)
    groups: Dict[str, List[dict]] = defaultdict(list)
    for it in items:
        groups[it["dup_group_id"]].append(it)

    strata: Dict[Tuple[str, str], List[List[dict]]] = defaultdict(list)
    for grp in groups.values():
        # Majority class/source instead of arbitrarily trusting grp[0]
        key_counts = Counter((x["unified_class"], x["source_dataset"]) for x in grp)
        majority_key = sorted(key_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        strata[majority_key].append(grp)

    for key in sorted(strata.keys()):
        grp_list = strata[key]
        grp_list.sort(key=lambda g: sorted(x["sha256"] for x in g)[0])
        rng.shuffle(grp_list)
        total_imgs = sum(len(g) for g in grp_list)
        target_train = round(total_imgs * 0.70)
        target_val = round(total_imgs * 0.15)

        counts = {"train": 0, "val": 0, "test": 0}
        for grp in grp_list:
            if counts["train"] < target_train:
                sp = "train"
            elif counts["val"] < target_val:
                sp = "val"
            else:
                sp = "test"
            counts[sp] += len(grp)
            for it in grp:
                it["split"] = sp


def compute_split_hash(rows: List[dict]) -> str:
    payload = "\n".join(
        sorted(f"{r['split']}|{r['unified_class']}|{r['sha256']}" for r in rows)
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> None:
    os.makedirs(E1_DATA_DIR, exist_ok=True)
    tasks = []
    for crop, src_list in SOURCES.items():
        for src_ds, lic, rel_dir in src_list:
            abs_dir = os.path.join(_REPO_ROOT, rel_dir)
            for orig_cls in sorted(os.listdir(abs_dir)):
                cls_path = os.path.join(abs_dir, orig_cls)
                if not os.path.isdir(cls_path):
                    continue
                ucls, bio_cat = LABEL_MAP[crop][orig_cls]
                for fn in sorted(os.listdir(cls_path)):
                    if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                        tasks.append((crop, src_ds, lic, orig_cls, ucls, bio_cat, os.path.join(cls_path, fn)))

    print(f"[E1] Inspecting {len(tasks)} raw original images (read-only)...", flush=True)
    workers = min(8, os.cpu_count() or 4)
    inspected = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(inspect_raw_exif, tasks, chunksize=64):
            inspected.append(res)

    quarantine_records = []
    same_class_dups = []
    summary = {"seed": SEED, "crops": {}}

    for crop in ("cotton", "groundnut"):
        crop_items = [x for x in inspected if x["crop"] == crop and not x["corrupted"]]
        before_counts = dict(sorted(Counter(x["unified_class"] for x in crop_items).items()))

        # Group strictly by exact SHA-256 hash
        by_sha: Dict[str, List[dict]] = defaultdict(list)
        for it in crop_items:
            by_sha[it["sha256"]].append(it)

        kept = []
        conflicting_hashes = 0
        quarantined_files = 0
        same_class_excluded = 0

        for sha in sorted(by_sha.keys()):
            group = sorted(by_sha[sha], key=lambda x: x["rel_path"])
            distinct_labels = sorted({x["unified_class"] for x in group})
            if len(distinct_labels) > 1:
                # CONFLICT: Quarantine ALL copies. Do NOT pick alphabetically first label.
                conflicting_hashes += 1
                for x in group:
                    quarantined_files += 1
                    quarantine_records.append({
                        "crop": crop,
                        "sha256": sha,
                        "conflicting_labels": "|".join(distinct_labels),
                        "source_dataset": x["source_dataset"],
                        "original_class": x["orig_class"],
                        "unified_class": x["unified_class"],
                        "original_path": x["rel_path"],
                        "status": "QUARANTINED_CROSS_CLASS_CONFLICT",
                    })
            else:
                # Same-class exact duplicate handling: deterministically keep first sorted path.
                canonical = group[0]
                kept.append(canonical)
                for dup in group[1:]:
                    same_class_excluded += 1
                    same_class_dups.append({
                        "crop": crop,
                        "sha256": sha,
                        "unified_class": dup["unified_class"],
                        "kept_path": canonical["rel_path"],
                        "excluded_path": dup["rel_path"],
                    })

        # Ensure zero quarantined hashes ever enter kept
        quarantined_sha_set = {
            r["sha256"] for r in quarantine_records if r["crop"] == crop
        }
        assert not any(x["sha256"] in quarantined_sha_set for x in kept), "Quarantine leak!"

        after_counts = dict(sorted(Counter(x["unified_class"] for x in kept).items()))

        group_near_duplicates(kept, max_hamming=5)
        assign_group_splits_e1(kept, seed=SEED)

        # Verify split integrity
        sha_splits = defaultdict(set)
        grp_splits = defaultdict(set)
        mixed_near_dup_groups = 0
        grp_classes = defaultdict(set)
        for it in kept:
            sha_splits[it["sha256"]].add(it["split"])
            grp_splits[it["dup_group_id"]].add(it["split"])
            grp_classes[it["dup_group_id"]].add(it["unified_class"])
        cross_sha = sum(1 for s in sha_splits.values() if len(s) > 1)
        cross_grp = sum(1 for s in grp_splits.values() if len(s) > 1)
        mixed_near_dup_groups = sum(1 for s in grp_classes.values() if len(s) > 1)
        assert cross_sha == 0, f"{crop}: exact SHA cross-split leak!"
        assert cross_grp == 0, f"{crop}: near-dup cross-split leak!"

        crop_dir = os.path.join(E1_DATA_DIR, crop)
        os.makedirs(crop_dir, exist_ok=True)
        meta_path = os.path.join(crop_dir, "metadata.csv")
        rows = [
            {
                "original_image_path": x["rel_path"],
                "crop": x["crop"],
                "unified_class": x["unified_class"],
                "original_class": x["orig_class"],
                "source_dataset": x["source_dataset"],
                "sha256": x["sha256"],
                "dup_group_id": x["dup_group_id"],
                "split": x["split"],
                "is_augmented": False,
                "license": x["license"],
            }
            for x in kept
        ]
        with open(meta_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "original_image_path",
                    "crop",
                    "unified_class",
                    "original_class",
                    "source_dataset",
                    "sha256",
                    "dup_group_id",
                    "split",
                    "is_augmented",
                    "license",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)

        split_counts = dict(sorted(Counter(r["split"] for r in rows).items()))
        per_class_splits = {}
        for cls_name in sorted(after_counts.keys()):
            per_class_splits[cls_name] = {
                "before_quarantine": before_counts.get(cls_name, 0),
                "after_quarantine_and_dedup": after_counts[cls_name],
                "train": sum(1 for r in rows if r["unified_class"] == cls_name and r["split"] == "train"),
                "val": sum(1 for r in rows if r["unified_class"] == cls_name and r["split"] == "val"),
                "test": sum(1 for r in rows if r["unified_class"] == cls_name and r["split"] == "test"),
            }

        summary["crops"][crop] = {
            "raw_inspected": len(crop_items),
            "conflicting_hashes": conflicting_hashes,
            "quarantined_files": quarantined_files,
            "same_class_duplicates_excluded": same_class_excluded,
            "kept_unique_originals": len(kept),
            "mixed_class_near_dup_groups": mixed_near_dup_groups,
            "exact_sha_cross_split_leaks": cross_sha,
            "near_dup_cross_split_leaks": cross_grp,
            "static_augmented_files": 0,
            "split_counts": split_counts,
            "split_sha256": compute_split_hash(rows),
            "per_class": per_class_splits,
        }
        print(
            f"[E1] {crop}: raw={len(crop_items)} | conflict_hashes={conflicting_hashes} "
            f"(quarantined_files={quarantined_files}) | same_class_dups={same_class_excluded} | "
            f"kept={len(kept)} | splits={split_counts}",
            flush=True,
        )

    # Save quarantine audit CSV and JSON
    q_csv = os.path.join(E1_DATA_DIR, "quarantined_conflicts.csv")
    with open(q_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "crop",
                "sha256",
                "conflicting_labels",
                "source_dataset",
                "original_class",
                "unified_class",
                "original_path",
                "status",
            ],
        )
        writer.writeheader()
        writer.writerows(quarantine_records)

    q_json = os.path.join(E1_DATA_DIR, "quarantined_conflicts.json")
    with open(q_json, "w", encoding="utf-8") as f:
        json.dump(quarantine_records, f, indent=2)

    dup_csv = os.path.join(E1_DATA_DIR, "same_class_duplicates_excluded.csv")
    with open(dup_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["crop", "sha256", "unified_class", "kept_path", "excluded_path"],
        )
        writer.writeheader()
        writer.writerows(same_class_dups)

    summary_path = os.path.join(E1_DATA_DIR, "e1_dataset_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"[E1] Saved dataset audit reports to {E1_DATA_DIR}", flush=True)


if __name__ == "__main__":
    main()
