"""Prepare leakage-free OOD datasets (unsupported_crop and poor_quality) for E5-A.

Strictly read-only on raw/processed datasets and E1-E4 artifacts.
All outputs are isolated under ml/experiments/e5/data/.
"""

import csv
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict
from typing import Dict, List, Tuple

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_dhash
from ml.experiments.e1.transforms import load_rgb_exif

SEED = 42
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
E5_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5", "data")

# Verified CC BY 4.0 unsupported crop sources on disk
UNSUPPORTED_SOURCES = [
    ("chilli", "chilli_mendeley_cropped", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "chilli", "mendeley", "cropped")),
    ("chilli", "chilli_mendeley_resized_raw", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "chilli", "mendeley", "resized_raw_images")),
    ("wheat", "wheat_mendeley_leaf", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "wheat", "mendeley_wheat_leaf", "extracted")),
    ("wheat", "wheat_mendeley_nitrogen_leaf_rust", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "wheat", "mendeley_nitrogen_leaf_rust", "extracted")),
    ("tomato", "tomato_mendeley_real_world", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "tomato", "mendeley_tomato_real_world", "extracted")),
    ("tomato", "tomato_mendeley_khan", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "tomato", "mendeley_tomato_khan", "extracted")),
    ("plantdoc_other", "plantdoc", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "plantdoc")),
]


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_id_hashes() -> Tuple[set, List[int]]:
    id_shas = set()
    id_dhashes = []
    for crop in ("cotton", "groundnut"):
        p = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
        with open(p, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                id_shas.add(r["sha256"])
                if r.get("dhash_hex"):
                    id_dhashes.append(int(r["dhash_hex"], 16))
    return id_shas, id_dhashes


def _is_near_id(dh: int, id_dhashes: List[int], max_dist: int = 5) -> bool:
    for ref in id_dhashes:
        if (dh ^ ref).bit_count() <= max_dist:
            return True
    return False


def build_unsupported_crop_manifest(id_shas: set, id_dhashes: List[int], target_per_crop: int = 160) -> List[dict]:
    rng = random.Random(SEED)
    by_crop: Dict[str, List[Tuple[str, str, str, str]]] = defaultdict(list)

    for crop_lbl, src_ds, lic, rel_dir in UNSUPPORTED_SOURCES:
        abs_dir = os.path.join(_REPO_ROOT, rel_dir)
        if not os.path.isdir(abs_dir):
            continue
        for dp, _, fn in os.walk(abs_dir):
            if ".git" in dp.split(os.sep):
                continue
            # Exclude PlantDoc root example image and ambiguous Bell_pepper
            if src_ds == "plantdoc":
                rel_p = os.path.relpath(dp, abs_dir)
                if rel_p == "." or "bell_pepper" in rel_p.lower():
                    continue
            for f in sorted(fn):
                if os.path.splitext(f)[1].lower() in IMAGE_EXTS:
                    by_crop[crop_lbl].append((crop_lbl, src_ds, lic, os.path.join(dp, f)))

    selected_items = []
    seen_ood_shas = set()
    seen_ood_dhashes: List[int] = []

    for crop_lbl in sorted(by_crop.keys()):
        candidates = by_crop[crop_lbl]
        rng.shuffle(candidates)
        kept = 0
        for _, src_ds, lic, path in candidates:
            if kept >= target_per_crop:
                break
            sha = _sha256_file(path)
            if sha in id_shas or sha in seen_ood_shas:
                continue
            try:
                with Image.open(path) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    dh = compute_dhash(im)
            except Exception:
                continue
            if _is_near_id(dh, id_dhashes, max_dist=5) or _is_near_id(dh, seen_ood_dhashes, max_dist=5):
                continue
            seen_ood_shas.add(sha)
            seen_ood_dhashes.append(dh)
            selected_items.append({
                "ood_category": "unsupported_crop",
                "ood_crop": crop_lbl,
                "source_dataset": src_ds,
                "license": lic,
                "sha256": sha,
                "dhash_hex": f"{dh:016x}",
                "image_path": os.path.relpath(path, _REPO_ROOT),
            })
            kept += 1

    # Stratified 50/50 split into ood_val (with 5 CV folds) and ood_test
    by_stratum: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for it in selected_items:
        by_stratum[(it["ood_crop"], it["source_dataset"])].append(it)

    manifest = []
    for key in sorted(by_stratum.keys()):
        grp = by_stratum[key]
        rng.shuffle(grp)
        half = len(grp) // 2
        val_part = grp[:half]
        test_part = grp[half:]
        for idx, it in enumerate(val_part):
            it["ood_split"] = "ood_val"
            it["cv_fold"] = idx % 5
            manifest.append(it)
        for it in test_part:
            it["ood_split"] = "ood_test"
            it["cv_fold"] = -1
            manifest.append(it)
    return manifest


def build_poor_quality_subset(crop: str, per_degradation_per_split: int = 40) -> List[dict]:
    """Generate paired poor-quality images strictly from val/ -> ood_val and test/ -> ood_test."""
    rng = random.Random(SEED + (1 if crop == "cotton" else 2))
    meta_path = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
    with open(meta_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    out_rows = []
    for id_split, ood_split in [("val", "ood_val"), ("test", "ood_test")]:
        pool = [r for r in rows if r["split"] == id_split]
        rng.shuffle(pool)
        n_need = min(len(pool), per_degradation_per_split * 3)
        chosen = pool[:n_need]

        out_dir = os.path.join(E5_DATA_DIR, "poor_quality", crop, ood_split)
        os.makedirs(out_dir, exist_ok=True)

        for idx, r in enumerate(chosen):
            deg_type = ("blur", "dark", "overexposed")[idx % 3]
            src_abs = os.path.join(_REPO_ROOT, r["original_image_path"])
            rgb = load_rgb_exif(src_abs)
            if deg_type == "blur":
                deg_img = rgb.filter(ImageFilter.GaussianBlur(radius=6.0))
            elif deg_type == "dark":
                deg_img = ImageEnhance.Brightness(rgb).enhance(0.12)
            else:
                deg_img = ImageEnhance.Brightness(rgb).enhance(3.2)

            out_name = f"{deg_type}_{idx:04d}_{r['sha256'][:8]}.jpg"
            out_abs = os.path.join(out_dir, out_name)
            deg_img.save(out_abs, format="JPEG", quality=92)
            out_rows.append({
                "ood_category": "poor_quality",
                "degradation_type": deg_type,
                "source_id_crop": crop,
                "source_id_split": id_split,
                "source_id_class": r["unified_class"],
                "ood_split": ood_split,
                "cv_fold": (idx % 5) if ood_split == "ood_val" else -1,
                "image_path": os.path.relpath(out_abs, _REPO_ROOT),
            })
    return out_rows


def main() -> None:
    os.makedirs(E5_DATA_DIR, exist_ok=True)
    id_shas, id_dhashes = _load_id_hashes()

    unsup_manifest = build_unsupported_crop_manifest(id_shas, id_dhashes, target_per_crop=160)
    unsup_csv = os.path.join(E5_DATA_DIR, "unsupported_crop_manifest.csv")
    with open(unsup_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ood_category", "ood_crop", "source_dataset", "license", "ood_split", "cv_fold", "sha256", "dhash_hex", "image_path"])
        w.writeheader()
        w.writerows(unsup_manifest)

    pq_all = []
    for crop in ("cotton", "groundnut"):
        pq_all.extend(build_poor_quality_subset(crop, per_degradation_per_split=40))
    pq_csv = os.path.join(E5_DATA_DIR, "poor_quality_manifest.csv")
    with open(pq_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ood_category", "degradation_type", "source_id_crop", "source_id_split", "source_id_class", "ood_split", "cv_fold", "image_path"])
        w.writeheader()
        w.writerows(pq_all)

    summary = {
        "unsupported_crop": {
            "total": len(unsup_manifest),
            "ood_val": sum(1 for r in unsup_manifest if r["ood_split"] == "ood_val"),
            "ood_test": sum(1 for r in unsup_manifest if r["ood_split"] == "ood_test"),
            "by_crop": dict(Counter(r["ood_crop"] for r in unsup_manifest)),
        },
        "poor_quality": {
            "total": len(pq_all),
            "by_crop_and_split": dict(Counter(f"{r['source_id_crop']}_{r['ood_split']}" for r in pq_all)),
        },
        "non_plant": {"total": 0, "status": "INSUFFICIENT_DATA_ON_DISK"},
        "unknown_disease": {"total": 0, "status": "INSUFFICIENT_DATA_ON_DISK"},
    }
    with open(os.path.join(E5_DATA_DIR, "ood_dataset_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("E5_OOD_PREP_DONE:", json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
