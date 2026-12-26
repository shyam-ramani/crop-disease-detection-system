"""Reproducible, leakage-free preprocessing pipeline for Cotton and Groundnut."""

import csv
import hashlib
import os
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageEnhance, ImageOps

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_blur_score, compute_dhash

SEED = 42
TARGET_SIZE = (224, 224)
BLUR_THRESHOLD = 35.0
DARK_LUMA_THRESHOLD = 35.0
OVEREXPOSED_LUMA_THRESHOLD = 225.0
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

_BLOCK_SHIFTS_MASKS = [
    (53, 0x7FF), (42, 0x7FF), (31, 0x7FF),
    (20, 0x7FF), (10, 0x3FF), (0, 0x3FF),
]

SOURCES = {
    "cotton": [
        (
            "mendeley_sar_cld_2024",
            "CC BY 4.0 (DOI: 10.17632/b3jy2p6k8w.2)",
            os.path.join("ml", "datasets", "raw", "cotton", "mendeley_sar_cld_2024", "extracted", "Original_Dataset", "Original Dataset"),
        ),
        (
            "mendeley_cotton_ripon",
            "CC BY 4.0 (DOI: 10.17632/t9hgvk2h9p.1)",
            os.path.join("ml", "datasets", "raw", "cotton", "mendeley_cotton_ripon", "extracted", "Cotton_Original_Dataset", "Cotton_Original_Dataset"),
        ),
    ],
    "groundnut": [
        (
            "groundnut_mendeley_1720",
            "CC BY 4.0 (DOI: 10.17632/x6x5jkk873.1)",
            os.path.join("ml", "datasets", "raw", "groundnut", "mendeley_1720", "extracted", "A novel groundnut leaf dataset for detection and classification of groundnut leaf diseases"),
        ),
        (
            "groundnut_mendeley_10361",
            "CC BY 4.0 (DOI: 10.17632/22p2vcbxfk.3)",
            os.path.join("ml", "datasets", "raw", "groundnut", "mendeley_10361", "extracted", "Dataset of groundnut plant leaf images for classification and detection", "Raw_Data"),
        ),
    ],
}

LABEL_MAP = {
    "cotton": {
        "Healthy Leaf": ("healthy", "healthy"),
        "Bacterial Blight": ("bacterial_blight", "bacterial_disease"),
        "Curl Virus": ("curl_virus", "viral_disease"),
        "Herbicide Growth Damage": ("herbicide_growth_damage", "abiotic_stress"),
        "Leaf Hopper Jassids": ("leaf_hopper_jassids", "pest_or_mite"),
        "Leaf Redding": ("leaf_reddening", "mixed_or_uncertain"),
        "Leaf Variegation": ("leaf_variegation", "mixed_or_uncertain"),
        "Alternaria Leaf Spot": ("alternaria_leaf_spot", "fungal_disease"),
        "Fusarium Wilt": ("fusarium_wilt", "fungal_disease"),
        "Verticillium Wilt": ("verticillium_wilt", "fungal_disease"),
    },
    "groundnut": {
        "HEALTHY": ("healthy", "healthy"),
        "healthy leaf": ("healthy", "healthy"),
        "RUST": ("rust", "fungal_disease"),
        "rust": ("rust", "fungal_disease"),
        "ALTERNARIA LEAF SPOT": ("alternaria_leaf_spot", "fungal_disease"),
        "ROSETTE": ("rosette_virus", "viral_disease"),
        "LEAF SPOT (EARLY AND LATE)": ("leaf_spot_combined", "fungal_disease"),
        "early_leaf_spot": ("early_leaf_spot", "fungal_disease"),
        "late leaf spot": ("late_leaf_spot", "fungal_disease"),
        "nutrition deficiency": ("nutrition_deficiency", "abiotic_stress"),
    },
}


def inspect_raw_file(args: tuple) -> dict:
    crop, source_ds, license_str, orig_class, unified_class, bio_cat, path = args
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    sha256 = h.hexdigest()

    flags = []
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.load()
            w, h_px = im.size
            fmt = im.format or ""
            mode = im.mode
            dhash = compute_dhash(im)
            blur = round(compute_blur_score(im), 2)
            gray = im.convert("L")
            gray.thumbnail((128, 128), Image.Resampling.BILINEAR)
            px = list(gray.getdata())
            mean_luma = round(sum(px) / max(1, len(px)), 2)
            corrupted = False
            err = ""
    except Exception as e:
        return {
            "crop": crop, "source_dataset": source_ds, "license": license_str,
            "orig_class": orig_class, "unified_class": unified_class, "bio_cat": bio_cat,
            "path": path, "sha256": sha256, "dhash": None, "width": 0, "height": 0,
            "format": "", "mode": "", "blur_score": 0.0, "mean_luma": 0.0,
            "corrupted": True, "flags": "corrupted", "error": str(e),
        }

    if blur < BLUR_THRESHOLD:
        flags.append("blurry_candidate")
    if mean_luma < DARK_LUMA_THRESHOLD:
        flags.append("dark_candidate")
    if mean_luma > OVEREXPOSED_LUMA_THRESHOLD:
        flags.append("overexposed_candidate")
    if min(w, h_px) < 64:
        flags.append("extremely_small")

    return {
        "crop": crop, "source_dataset": source_ds, "license": license_str,
        "orig_class": orig_class, "unified_class": unified_class, "bio_cat": bio_cat,
        "path": path, "sha256": sha256, "dhash": dhash, "width": w, "height": h_px,
        "format": fmt, "mode": mode, "blur_score": blur, "mean_luma": mean_luma,
        "corrupted": corrupted, "flags": ";".join(flags), "error": err,
    }


def group_near_duplicates(items: List[dict], max_hamming: int = 5) -> None:
    """Assign dup_group_id to each item in-place using dHash pigeonhole bucketing."""
    buckets = [defaultdict(list) for _ in _BLOCK_SHIFTS_MASKS]
    for idx, it in enumerate(items):
        dh = it["dhash"]
        if dh is None:
            continue
        for b_idx, (shift, mask) in enumerate(_BLOCK_SHIFTS_MASKS):
            buckets[b_idx][(dh >> shift) & mask].append(idx)

    parent = list(range(len(items)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    seen = set()
    for b_map in buckets:
        for idxs in b_map.values():
            if len(idxs) < 2 or len(idxs) > 500:
                continue
            for i in range(len(idxs)):
                u = idxs[i]
                for j in range(i + 1, len(idxs)):
                    v = idxs[j]
                    key = (u, v) if u < v else (v, u)
                    if key in seen:
                        continue
                    seen.add(key)
                    if (items[u]["dhash"] ^ items[v]["dhash"]).bit_count() <= max_hamming:
                        union(u, v)

    root_to_gid = {}
    next_gid = 1
    for idx, it in enumerate(items):
        r = find(idx)
        if r not in root_to_gid:
            root_to_gid[r] = f"{it['crop'][:3].upper()}_G{next_gid:05d}"
            next_gid += 1
        it["dup_group_id"] = root_to_gid[r]


def assign_group_splits(items: List[dict]) -> None:
    """Assign train/val/test (70/15/15) respecting dup_group_id and stratifying by (unified_class, source_dataset)."""
    rng = random.Random(SEED)
    groups: Dict[str, List[dict]] = defaultdict(list)
    for it in items:
        groups[it["dup_group_id"]].append(it)

    # Bucket groups by their majority (unified_class, source_dataset)
    strata: Dict[Tuple[str, str], List[List[dict]]] = defaultdict(list)
    for grp in groups.values():
        key = (grp[0]["unified_class"], grp[0]["source_dataset"])
        strata[key].append(grp)

    for key in sorted(strata.keys()):
        grp_list = strata[key]
        rng.shuffle(grp_list)
        total_imgs = sum(len(g) for g in grp_list)
        target_train = round(total_imgs * 0.70)
        target_val = round(total_imgs * 0.15)

        counts = {"train": 0, "val": 0, "test": 0}
        for grp in grp_list:
            # Assign entire group to the split furthest behind its target
            if counts["train"] < target_train:
                sp = "train"
            elif counts["val"] < target_val:
                sp = "val"
            else:
                sp = "test"
            counts[sp] += len(grp)
            for it in grp:
                it["split"] = sp


def augment_moderate(rgb_img: Image.Image, seed_val: int) -> Image.Image:
    """Apply moderate, symptom-preserving augmentation (flip, small rotation, mild brightness/contrast)."""
    rng = random.Random(seed_val)
    out = rgb_img
    if rng.random() < 0.5:
        out = ImageOps.mirror(out)
    angle = rng.uniform(-12.0, 12.0)
    out = out.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=(0, 0, 0))
    b_factor = rng.uniform(0.92, 1.08)
    c_factor = rng.uniform(0.92, 1.08)
    out = ImageEnhance.Brightness(out).enhance(b_factor)
    out = ImageEnhance.Contrast(out).enhance(c_factor)
    return out


def process_and_save(args: tuple) -> List[dict]:
    it, out_root = args
    sp = it["split"]
    ucls = it["unified_class"]
    cls_dir = os.path.join(out_root, sp, ucls)
    os.makedirs(cls_dir, exist_ok=True)

    stem = f"{it['source_dataset']}_{os.path.splitext(os.path.basename(it['path']))[0]}_{it['sha256'][:8]}"
    out_file = os.path.join(cls_dir, f"{stem}.jpg")

    with Image.open(it["path"]) as im:
        rgb = im.convert("RGB").resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        rgb.save(out_file, format="JPEG", quality=95)

    rows = [{
        "processed_image_path": os.path.relpath(out_file, _REPO_ROOT),
        "original_image_path": os.path.relpath(it["path"], _REPO_ROOT),
        "crop": it["crop"],
        "unified_class": ucls,
        "original_class": it["orig_class"],
        "source_dataset": it["source_dataset"],
        "sha256": it["sha256"],
        "dup_group_id": it["dup_group_id"],
        "split": sp,
        "is_augmented": False,
        "license": it["license"],
    }]

    if sp == "train":
        aug_file = os.path.join(cls_dir, f"{stem}_aug1.jpg")
        aug_img = augment_moderate(rgb, int(it["sha256"][:8], 16))
        aug_img.save(aug_file, format="JPEG", quality=95)
        rows.append({
            "processed_image_path": os.path.relpath(aug_file, _REPO_ROOT),
            "original_image_path": os.path.relpath(it["path"], _REPO_ROOT),
            "crop": it["crop"],
            "unified_class": ucls,
            "original_class": it["orig_class"],
            "source_dataset": it["source_dataset"],
            "sha256": it["sha256"],
            "dup_group_id": it["dup_group_id"],
            "split": sp,
            "is_augmented": True,
            "license": it["license"],
        })
    return rows


def main() -> None:
    reports_dir = os.path.join(_REPO_ROOT, "ml", "datasets", "reports")
    plots_dir = os.path.join(reports_dir, "plots")
    os.makedirs(reports_dir, exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)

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

    print(f"Inspecting {len(tasks)} original images across Cotton & Groundnut...", flush=True)
    workers = min(8, os.cpu_count() or 4)
    inspected = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(inspect_raw_file, tasks, chunksize=64):
            inspected.append(res)

    # Quality review report
    q_path = os.path.join(reports_dir, "quality-review.csv")
    with open(q_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["crop", "source_dataset", "orig_class", "unified_class", "width", "height", "format", "mode", "blur_score", "mean_luma", "corrupted", "flags", "original_path"])
        for it in inspected:
            if it["corrupted"] or it["flags"]:
                w.writerow([it["crop"], it["source_dataset"], it["orig_class"], it["unified_class"], it["width"], it["height"], it["format"], it["mode"], it["blur_score"], it["mean_luma"], it["corrupted"], it["flags"], os.path.relpath(it["path"], _REPO_ROOT)])

    # Exact SHA-256 deduplication per crop (keep 1 canonical copy, exclude exact duplicates)
    kept_by_crop: Dict[str, List[dict]] = {"cotton": [], "groundnut": []}
    excluded_dups = []
    for crop in ("cotton", "groundnut"):
        seen_sha = {}
        for it in [x for x in inspected if x["crop"] == crop and not x["corrupted"]]:
            sha = it["sha256"]
            if sha in seen_sha:
                excluded_dups.append((crop, it["source_dataset"], it["orig_class"], sha, os.path.relpath(it["path"], _REPO_ROOT), os.path.relpath(seen_sha[sha]["path"], _REPO_ROOT)))
            else:
                seen_sha[sha] = it
                kept_by_crop[crop].append(it)

        group_near_duplicates(kept_by_crop[crop], max_hamming=5)
        assign_group_splits(kept_by_crop[crop])

    # Process & save images + metadata.csv
    all_meta = {"cotton": [], "groundnut": []}
    for crop in ("cotton", "groundnut"):
        out_root = os.path.join(_REPO_ROOT, "ml", "datasets", "processed", crop)
        os.makedirs(out_root, exist_ok=True)
        proc_tasks = [(it, out_root) for it in kept_by_crop[crop]]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for rows in pool.map(process_and_save, proc_tasks, chunksize=64):
                all_meta[crop].extend(rows)

        meta_path = os.path.join(out_root, "metadata.csv")
        with open(meta_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=[
                "processed_image_path", "original_image_path", "crop", "unified_class",
                "original_class", "source_dataset", "sha256", "dup_group_id",
                "split", "is_augmented", "license",
            ])
            w.writeheader()
            w.writerows(all_meta[crop])

    # Verify processed readability & zero leakage
    read_errors = 0
    for crop in ("cotton", "groundnut"):
        for row in all_meta[crop]:
            p = os.path.join(_REPO_ROOT, row["processed_image_path"])
            try:
                with Image.open(p) as im:
                    im.verify()
            except Exception:
                read_errors += 1

    # Write preprocessing-class-distribution.csv
    pcd_path = os.path.join(reports_dir, "preprocessing-class-distribution.csv")
    with open(pcd_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["crop", "unified_class", "train_orig", "train_aug", "train_total", "val", "test", "total_orig", "total_processed"])
        for crop in ("cotton", "groundnut"):
            classes = sorted({r["unified_class"] for r in all_meta[crop]})
            for ucls in classes:
                sub = [r for r in all_meta[crop] if r["unified_class"] == ucls]
                tr_o = sum(1 for r in sub if r["split"] == "train" and not r["is_augmented"])
                tr_a = sum(1 for r in sub if r["split"] == "train" and r["is_augmented"])
                va = sum(1 for r in sub if r["split"] == "val")
                te = sum(1 for r in sub if r["split"] == "test")
                w.writerow([crop, ucls, tr_o, tr_a, tr_o + tr_a, va, te, tr_o + va + te, tr_o + tr_a + va + te])

    # Plots
    for crop in ("cotton", "groundnut"):
        classes = sorted({r["unified_class"] for r in all_meta[crop]})
        tr_vals = [sum(1 for r in all_meta[crop] if r["unified_class"] == c and r["split"] == "train" and not r["is_augmented"]) for c in classes]
        va_vals = [sum(1 for r in all_meta[crop] if r["unified_class"] == c and r["split"] == "val") for c in classes]
        te_vals = [sum(1 for r in all_meta[crop] if r["unified_class"] == c and r["split"] == "test") for c in classes]
        x = range(len(classes))
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.bar(x, tr_vals, label="Train (Original)", color="#2b7bba")
        ax.bar(x, va_vals, bottom=tr_vals, label="Val", color="#f0ad4e")
        ax.bar(x, te_vals, bottom=[a + b for a, b in zip(tr_vals, va_vals)], label="Test", color="#5cb85c")
        ax.set_xticks(list(x))
        ax.set_xticklabels(classes, rotation=30, ha="right", fontsize=8)
        ax.set_ylabel("Original Image Count")
        ax.set_title(f"{crop.title()} — Group-Stratified 70/15/15 Split Distribution")
        ax.legend()
        plt.tight_layout()
        fig.savefig(os.path.join(plots_dir, f"preprocessing_{crop}_splits.png"), dpi=150)
        plt.close(fig)

    # Leakage verification report
    leak_md = os.path.join(reports_dir, "leakage-verification.md")
    with open(leak_md, "w", encoding="utf-8") as f:
        f.write("# Leakage Verification Report — Cotton & Groundnut\n\n")
        for crop in ("cotton", "groundnut"):
            sha_splits = defaultdict(set)
            grp_splits = defaultdict(set)
            aug_in_val_test = sum(1 for r in all_meta[crop] if r["is_augmented"] and r["split"] in ("val", "test"))
            for r in all_meta[crop]:
                sha_splits[r["sha256"]].add(r["split"])
                grp_splits[r["dup_group_id"]].add(r["split"])
            cross_sha = sum(1 for s in sha_splits.values() if len(s) > 1)
            cross_grp = sum(1 for s in grp_splits.values() if len(s) > 1)
            f.write(f"## {crop.title()}\n")
            f.write(f"- **Exact SHA-256 crossing splits:** `{cross_sha}`\n")
            f.write(f"- **Near-duplicate groups (`dup_group_id`) crossing splits:** `{cross_grp}`\n")
            f.write(f"- **Augmented images in `val/` or `test/`:** `{aug_in_val_test}`\n")
            f.write(f"- **Processed image readability errors:** `{read_errors}`\n\n")
        f.write(f"## Excluded Exact SHA-256 Duplicates (`{len(excluded_dups)}` files)\n\n")
        for crop, src, cls, sha, ex_p, kept_p in excluded_dups[:50]:
            f.write(f"- `{crop}` | `{src}/{cls}` | `{ex_p}` (duplicate of `{kept_p}`, SHA-256 `{sha[:12]}...`)\n")
        if len(excluded_dups) > 50:
            f.write(f"- ... and {len(excluded_dups) - 50} more excluded exact duplicates.\n")

    # Label mapping report
    lm_md = os.path.join(reports_dir, "label-mapping.md")
    with open(lm_md, "w", encoding="utf-8") as f:
        f.write("# Proposed Unified Label Mapping — Cotton & Groundnut\n\n")
        for crop in ("cotton", "groundnut"):
            f.write(f"## {crop.title()}\n\n")
            f.write("| Source Dataset | Original Class | Unified Class | Biological / Stress Category | Original Count | Deduplicated Count |\n")
            f.write("| --- | --- | --- | --- | ---: | ---: |\n")
            orig_counts = Counter((x["source_dataset"], x["orig_class"]) for x in inspected if x["crop"] == crop)
            dedup_counts = Counter((x["source_dataset"], x["orig_class"]) for x in kept_by_crop[crop])
            for (src, ocls), ocnt in sorted(orig_counts.items()):
                ucls, bcat = LABEL_MAP[crop][ocls]
                f.write(f"| `{src}` | `{ocls}` | `{ucls}` | `{bcat}` | {ocnt} | {dedup_counts[(src, ocls)]} |\n")
            f.write("\n")
        f.write("## Notes for Manual Review\n")
        f.write("- **Cotton:** `Leaf Redding` (`leaf_reddening`) and `Leaf Variegation` (`leaf_variegation`) are kept separate from fungal/bacterial diseases. `Herbicide Growth Damage` is `abiotic_stress`; `Leaf Hopper Jassids` is `pest_or_mite`.\n")
        f.write("- **Groundnut:** `early_leaf_spot`, `late_leaf_spot`, and `leaf_spot_combined` (`LEAF SPOT (EARLY AND LATE)`) are kept separate to avoid guessing sub-labels. `nutrition_deficiency` is `abiotic_stress`.\n")

    # Split summary & Preprocessing report
    ss_md = os.path.join(reports_dir, "split-summary.md")
    pp_md = os.path.join(reports_dir, "preprocessing-report.md")
    with open(ss_md, "w", encoding="utf-8") as fs, open(pp_md, "w", encoding="utf-8") as fp:
        fs.write("# Split Summary — Cotton & Groundnut (70% / 15% / 15% Group-Stratified)\n\n")
        fp.write("# Preprocessing Report — Cotton & Groundnut\n\n")
        fp.write("- **Target Resolution:** `224x224` RGB (`Image.Resampling.LANCZOS`, JPEG quality=95)\n")
        fp.write("- **Normalization:** Stored as `[0, 255]` RGB uint8; apply standard `[0, 1]` + ImageNet mean/std normalization in PyTorch DataLoader.\n")
        fp.write("- **Training-Only Augmentation:** 1x moderate symptom-preserving copy (`_aug1.jpg`) per `train/` image (random horizontal flip p=0.5, ±12° rotation, ±8% brightness/contrast). `val/` and `test/` contain **0** augmented images.\n\n")
        for crop in ("cotton", "groundnut"):
            orig_total = sum(1 for r in all_meta[crop] if not r["is_augmented"])
            tr_o = sum(1 for r in all_meta[crop] if r["split"] == "train" and not r["is_augmented"])
            tr_a = sum(1 for r in all_meta[crop] if r["split"] == "train" and r["is_augmented"])
            va = sum(1 for r in all_meta[crop] if r["split"] == "val")
            te = sum(1 for r in all_meta[crop] if r["split"] == "test")
            fs.write(f"## {crop.title()} (`{orig_total}` deduplicated originals -> `{tr_o + tr_a + va + te}` total processed)\n")
            fs.write(f"- **Train:** `{tr_o}` originals ({tr_o/orig_total*100:.2f}%) + `{tr_a}` augmented = `{tr_o + tr_a}`\n")
            fs.write(f"- **Val:** `{va}` ({va/orig_total*100:.2f}%)\n")
            fs.write(f"- **Test:** `{te}` ({te/orig_total*100:.2f}%)\n\n")
            fp.write(f"## {crop.title()}\n- Raw inspected: `{sum(1 for x in inspected if x['crop']==crop)}` | Exact dups excluded: `{sum(1 for d in excluded_dups if d[0]==crop)}` | Deduplicated originals: `{orig_total}` | Total processed (with train aug): `{tr_o + tr_a + va + te}`\n\n")

    print("PREPROCESSING_COMPLETE", flush=True)
    print(f"READ_ERRORS: {read_errors}, EXCLUDED_EXACT_DUPS: {len(excluded_dups)}", flush=True)
    for crop in ("cotton", "groundnut"):
        orig_t = sum(1 for r in all_meta[crop] if not r["is_augmented"])
        tot_t = len(all_meta[crop])
        print(f"  {crop}: orig={orig_t}, total_processed={tot_t}", flush=True)


if __name__ == "__main__":
    main()
