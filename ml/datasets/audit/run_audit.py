"""Main runner for the non-destructive Smart Crop Health dataset audit."""

import csv
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List

# Ensure repo root is on sys.path when invoked as a script
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.class_analysis import classify_condition
from ml.datasets.audit.discovery import (
    IMAGE_EXTENSIONS,
    DatasetSpec,
    _dir_size,
    discover_datasets,
    infer_split_and_class,
)
from ml.datasets.audit.duplicates import (
    detect_split_leakage,
    find_exact_duplicates,
    find_near_duplicates,
)
from ml.datasets.audit.image_analyzer import (
    BLUR_LAPLACIAN_THRESHOLD,
    EXTREMELY_SMALL_MIN_SIDE,
    ImageRecord,
    analyze_image,
)

LICENSE_METADATA = {
    "chilli_kaggle": {
        "name": "Chilli Plant Diseases Dataset",
        "source_url": "https://www.kaggle.com/datasets/ravindubandara3002/chilli-plant-diseases-dataset",
        "authors": "Ravindu Bandara",
        "license": "CC0 (stated on Kaggle; no LICENSE file inside archive)",
        "published_count": "~1K RGB raw / 6,755 in Data Explorer",
        "attribution": "Public Domain (CC0); cite Ravindu Bandara / Kaggle",
        "status": "NEEDS_VERIFICATION (no LICENSE file bundled in download)",
    },
    "chilli_mendeley": {
        "name": "chilli dataset (Mendeley)",
        "source_url": "https://data.mendeley.com/datasets/tf9dtfz9m6/2",
        "authors": "Aishwarya M P, Padmanabha Reddy",
        "license": "CC BY 4.0",
        "published_count": "3 archives (cropped, cropped_resized, resized_raw images)",
        "attribution": "Required (CC BY 4.0, DOI: 10.17632/tf9dtfz9m6.2)",
        "status": "VERIFIED (Mendeley metadata)",
    },
    "chilli_preexisting_loose": {
        "name": "Pre-existing Chilli Mendeley folders (loose under raw/chilli/)",
        "source_url": "https://data.mendeley.com/datasets/tf9dtfz9m6/2 (inferred duplicate)",
        "authors": "Aishwarya M P, Padmanabha Reddy",
        "license": "CC BY 4.0 (same source as chilli_mendeley)",
        "published_count": "N/A (pre-existing local extraction)",
        "attribution": "Duplicate of chilli_mendeley",
        "status": "DUPLICATE_OF_CHILLI_MENDELEY",
    },
    "groundnut_mendeley_10361": {
        "name": "Dataset of Groundnut Plant Leaf Images for Classification and Detection",
        "source_url": "https://data.mendeley.com/datasets/22p2vcbxfk/3",
        "authors": "Aishwarya Manvikar, Padmanabha Reddy",
        "license": "CC BY 4.0",
        "published_count": "10,361 augmented/cropped (from 3,059 raw)",
        "attribution": "Required (CC BY 4.0, DOI: 10.17632/22p2vcbxfk.3)",
        "status": "VERIFIED (Mendeley metadata; 1-image count discrepancy)",
    },
    "groundnut_mendeley_1720": {
        "name": "A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases",
        "source_url": "https://data.mendeley.com/datasets/x6x5jkk873/1",
        "authors": "Buddhadev Sasmal, Arunita Das, Krishnagopal Dhal, Belal Saheb, Ruba Abu Khurma",
        "license": "CC BY 4.0",
        "published_count": "1,720",
        "attribution": "Required (CC BY 4.0, DOI: 10.17632/x6x5jkk873.1)",
        "status": "VERIFIED (exact match)",
    },
    "wheat_mendeley_leaf": {
        "name": "Wheat Leaf Dataset",
        "source_url": "https://data.mendeley.com/datasets/wgd66f8n6h/1",
        "authors": "Hawi Getachew",
        "license": "CC BY 4.0",
        "published_count": "407",
        "attribution": "Required (CC BY 4.0, DOI: 10.17632/wgd66f8n6h.1)",
        "status": "VERIFIED (exact match)",
    },
    "wheat_mendeley_nitrogen_leaf_rust": {
        "name": "Wheat Nitrogen Deficiency and Leaf Rust",
        "source_url": "https://data.mendeley.com/datasets/th422bg4yd/1",
        "authors": "Sunny Arya, Biswabiplab Singh",
        "license": "CC BY 4.0",
        "published_count": "1,159 reported (859 WheatLeafRust + 300 Ndeficient)",
        "attribution": "Required (CC BY 4.0, DOI: 10.17632/th422bg4yd.1)",
        "status": "VERIFIED (1,459 actual: Ndeficient has 600, not 300)",
    },
    "plantdoc": {
        "name": "PlantDoc",
        "source_url": "https://github.com/pratikkayal/PlantDoc-Dataset",
        "authors": "Davinder Singh, Naman Jain, Pranjali Jain, Pratik Kayal, Sudhakar Kumawat, Nipun Batra",
        "license": "CC BY 4.0 (verified in LICENSE.txt)",
        "published_count": "2,598 claimed in README (2,578 in git HEAD)",
        "attribution": "Required (CC BY 4.0, DOI: 10.1145/3371158.3371196)",
        "status": "VERIFIED_WITH_WINDOWS_SKIPPED_FILES (87 ?-named + 6 case-colliding skipped)",
    },
}


def collect_tasks(specs: List[DatasetSpec]) -> tuple[list, dict]:
    """Collect image analysis tasks and empty-directory counts per dataset."""
    tasks = []
    empty_dirs_by_ds: Dict[str, List[str]] = defaultdict(list)

    for spec in specs:
        for scan_root in spec.scan_roots:
            for dp, dn, fn in os.walk(scan_root):
                if ".git" in dp.split(os.sep):
                    continue
                if not dn and not fn:
                    empty_dirs_by_ds[spec.dataset_id].append(os.path.relpath(dp, spec.root_path))
                for f in fn:
                    ext = os.path.splitext(f)[1].lower()
                    if ext not in IMAGE_EXTENSIONS:
                        continue
                    full_path = os.path.join(dp, f)
                    rel_path = os.path.relpath(full_path, spec.root_path)
                    rel_dir = os.path.relpath(dp, spec.root_path)
                    sub_ds, split, cls_name = infer_split_and_class(spec.dataset_id, rel_dir)
                    tasks.append((spec.dataset_id, sub_ds, split, cls_name, full_path, rel_path))
    return tasks, empty_dirs_by_ds


def run_audit(raw_root: str, reports_dir: str) -> None:
    os.makedirs(reports_dir, exist_ok=True)
    specs = discover_datasets(raw_root)
    tasks, empty_dirs_by_ds = collect_tasks(specs)
    print(f"Discovered {len(specs)} datasets, {len(tasks)} image files to audit...")

    workers = min(8, os.cpu_count() or 4)
    records: List[ImageRecord] = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for rec in pool.map(analyze_image, tasks, chunksize=64):
            records.append(rec)

    by_ds: Dict[str, List[ImageRecord]] = defaultdict(list)
    for r in records:
        by_ds[r.dataset_id].append(r)

    # 1. dataset-inventory.csv
    inv_path = os.path.join(reports_dir, "dataset-inventory.csv")
    with open(inv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "dataset_id", "crop", "total_images", "num_classes", "extensions",
            "modes", "min_width", "max_width", "min_height", "max_height",
            "top_dimensions", "archive_bytes", "extracted_image_bytes",
            "empty_dirs_count", "corrupted_count", "flagged_count", "root_path", "notes",
        ])
        for spec in specs:
            recs = by_ds.get(spec.dataset_id, [])
            valid = [r for r in recs if not r.corrupted]
            exts = dict(Counter(r.extension for r in recs))
            modes = dict(Counter(r.mode for r in valid))
            dims = Counter((r.width, r.height) for r in valid)
            widths = [r.width for r in valid] or [0]
            heights = [r.height for r in valid] or [0]
            arch_bytes = sum(os.path.getsize(p) for p in spec.archive_paths if os.path.exists(p))
            ext_bytes = sum(r.file_size for r in recs)
            classes = {(r.sub_dataset, r.class_name) for r in recs}
            corrupted_cnt = sum(1 for r in recs if r.corrupted)
            flagged_cnt = sum(1 for r in recs if r.flags)
            w.writerow([
                spec.dataset_id, spec.crop, len(recs), len(classes), str(exts),
                str(modes), min(widths), max(widths), min(heights), max(heights),
                str(dims.most_common(5)), arch_bytes, ext_bytes,
                len(empty_dirs_by_ds.get(spec.dataset_id, [])),
                corrupted_cnt, flagged_cnt, spec.root_path, spec.notes,
            ])

    # 2. class-distribution.csv
    cls_path = os.path.join(reports_dir, "class-distribution.csv")
    with open(cls_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "dataset_id", "sub_dataset", "split", "class_name",
            "image_count", "pct_within_dataset", "condition_category", "review_note",
        ])
        for spec in specs:
            recs = by_ds.get(spec.dataset_id, [])
            ds_total = len(recs) or 1
            counts = Counter((r.sub_dataset, r.split, r.class_name) for r in recs)
            for (sub_ds, split, cls_name), cnt in sorted(counts.items()):
                cat, note = classify_condition(spec.dataset_id, cls_name)
                w.writerow([
                    spec.dataset_id, sub_ds, split, cls_name,
                    cnt, f"{(cnt / ds_total) * 100:.2f}%", cat, note,
                ])

    # 3. image-integrity.csv
    int_path = os.path.join(reports_dir, "image-integrity.csv")
    with open(int_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "dataset_id", "sub_dataset", "split", "class_name", "rel_path",
            "extension", "actual_format", "width", "height", "mode",
            "file_size", "blur_score", "corrupted", "flags", "error_message",
        ])
        for r in records:
            if r.corrupted or r.flags:
                w.writerow([
                    r.dataset_id, r.sub_dataset, r.split, r.class_name, r.rel_path,
                    r.extension, r.actual_format, r.width, r.height, r.mode,
                    r.file_size, r.blur_score, r.corrupted, r.flags, r.error_message,
                ])

    # 4. Duplicate & leakage detection
    within_exact, cross_exact = find_exact_duplicates(records)
    near_clusters = find_near_duplicates(records, max_hamming=5)
    leakage = detect_split_leakage(records, near_clusters)

    # exact-duplicates.csv
    exact_path = os.path.join(reports_dir, "exact-duplicates.csv")
    with open(exact_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "group_id", "dataset_id", "sub_dataset", "split", "class_name",
            "sha256", "file_size", "rel_path", "file_path",
        ])
        for gid, grp in enumerate(within_exact, 1):
            for r in grp:
                w.writerow([
                    gid, r.dataset_id, r.sub_dataset, r.split, r.class_name,
                    r.sha256, r.file_size, r.rel_path, r.file_path,
                ])

    # near-duplicates.csv (within-dataset or mixed; cross-dataset also logged in cross-dataset-duplicates.csv)
    near_path = os.path.join(reports_dir, "near-duplicates.csv")
    cross_near = []
    with open(near_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "cluster_id", "max_hamming_dist", "dataset_id", "sub_dataset", "split",
            "class_name", "dhash_hex", "sha256", "width", "height", "rel_path", "file_path",
        ])
        for cid, members, max_d in near_clusters:
            if len({m.dataset_id for m in members}) > 1:
                cross_near.append((cid, members, max_d))
            for m in members:
                w.writerow([
                    cid, max_d, m.dataset_id, m.sub_dataset, m.split,
                    m.class_name, f"{m.dhash:016x}", m.sha256, m.width, m.height,
                    m.rel_path, m.file_path,
                ])

    # cross-dataset-duplicates.csv
    cross_path = os.path.join(reports_dir, "cross-dataset-duplicates.csv")
    with open(cross_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "group_id", "match_type", "datasets_involved", "dataset_id", "sub_dataset",
            "split", "class_name", "sha256", "dhash_hex", "rel_path", "file_path",
        ])
        gid = 1
        for grp in cross_exact:
            ds_list = "|".join(sorted({r.dataset_id for r in grp}))
            for r in grp:
                dh = f"{r.dhash:016x}" if r.dhash is not None else ""
                w.writerow([
                    gid, "exact_sha256", ds_list, r.dataset_id, r.sub_dataset,
                    r.split, r.class_name, r.sha256, dh, r.rel_path, r.file_path,
                ])
            gid += 1
        for _, members, max_d in cross_near:
            ds_list = "|".join(sorted({m.dataset_id for m in members}))
            for m in members:
                w.writerow([
                    gid, f"near_dhash_dist<={max_d}", ds_list, m.dataset_id, m.sub_dataset,
                    m.split, m.class_name, m.sha256, f"{m.dhash:016x}", m.rel_path, m.file_path,
                ])
            gid += 1

    # 5. dataset-leakage-report.md
    leak_path = os.path.join(reports_dir, "dataset-leakage-report.md")
    with open(leak_path, "w", encoding="utf-8") as f:
        f.write("# Dataset Leakage Investigation Report\n\n")
        f.write("## 1. Cross-Split Leakage (Within-Dataset `train` / `val` / `test`)\n\n")
        f.write("| Dataset ID | Exact SHA-256 Split Leaks | Near-Duplicate Split Leaks (dHash <= 5) |\n")
        f.write("| --- | ---: | ---: |\n")
        for spec in specs:
            info = leakage.get(spec.dataset_id, {"exact_split_leaks": 0, "near_split_leaks": 0, "examples": []})
            f.write(f"| `{spec.dataset_id}` | {info['exact_split_leaks']} | {info['near_split_leaks']} |\n")
        f.write("\n### Sample Cross-Split Leakage Findings\n\n")
        for spec in specs:
            info = leakage.get(spec.dataset_id)
            if info and info["examples"]:
                f.write(f"#### `{spec.dataset_id}`\n")
                for ex in info["examples"]:
                    f.write(f"- {ex}\n")
                f.write("\n")

        f.write("## 2. Augmented / Cropped / Resized Derivative Leakage\n\n")
        f.write("- **`chilli_kaggle`:** Contains `Chilli Plant Diseases Dataset(Augmented)` (`6,755` images; `train/` has up to 2,000 augmented images per class while `test/` and `valid/` have 10–54). Augmented images may share source photographs.\n")
        f.write("- **`chilli_mendeley`:** Contains three representations of the same source collection (`cropped/` = 532, `cropped_resized/` = 11,519 including `augment/` and `resized_cropped_chilly/`, `resized_raw_images/` = 1,932). **CRITICAL:** `cropped_resized/augment/` and `cropped_resized/resized_cropped_chilly/` must NEVER be combined into train/test splits without source-image grouping.\n")
        f.write("- **`chilli_preexisting_loose`:** Exact duplicate of `chilli_mendeley` extracted directly under `ml/datasets/raw/chilli/`.\n")
        f.write("- **`groundnut_mendeley_10361`:** Contains both `Raw_Data/` (`3,058` images, `1200x800`) and `Groundnut_Leaf_dataset/` (`10,360` images, `256x256`, `9,336` `dr_*` augmented images). **CRITICAL:** `Groundnut_Leaf_dataset/train` and `test` were generated from the same `Raw_Data` pool; use `Raw_Data/` with fresh grouped splits for unbiased evaluation.\n")
        f.write("- **`groundnut_mendeley_1720`:** Original `4624x3472` field images (no pre-generated augmentation folders).\n")
        f.write("- **`wheat_mendeley_leaf`:** `407` original/cropped field images (no train/test split).\n")
        f.write("- **`wheat_mendeley_nitrogen_leaf_rust`:** Pre-split `train`/`val`/`test` in `WheatLeafRust` (`859`) and `Ndeficient` (`600`); check table above for any exact/near duplicates across splits.\n")
        f.write("- **`plantdoc`:** Pre-split `train`/`test` across 28/27 classes; check table above for any exact/near duplicates across splits.\n\n")
        f.write("## 3. Cross-Dataset Duplicate Summary\n\n")
        f.write(f"- **Exact SHA-256 cross-dataset groups:** {len(cross_exact)}\n")
        f.write(f"- **Near-duplicate (dHash <= 5) cross-dataset clusters:** {len(cross_near)}\n")
        f.write("- See `cross-dataset-duplicates.csv` for full file-level mappings.\n")

    # 6. license-audit.md
    lic_path = os.path.join(reports_dir, "license-audit.md")
    with open(lic_path, "w", encoding="utf-8") as f:
        f.write("# License & Source Verification Audit\n\n")
        f.write("| Dataset ID | Name | License | Authors | Published Count | Actual Images | Status |\n")
        f.write("| --- | --- | --- | --- | --- | ---: | --- |\n")
        for spec in specs:
            meta = LICENSE_METADATA[spec.dataset_id]
            cnt = len(by_ds.get(spec.dataset_id, []))
            f.write(
                f"| `{spec.dataset_id}` | {meta['name']} | {meta['license']} | {meta['authors']} | "
                f"{meta['published_count']} | {cnt} | {meta['status']} |\n"
            )
        f.write("\n## Notes & Flags\n\n")
        f.write("- **`chilli_kaggle`:** Kaggle page states `CC0`, but no `LICENSE` file is bundled inside the downloaded KaggleHub directory. Confirm terms on Kaggle before commercial redistribution.\n")
        f.write("- **`plantdoc`:** `LICENSE.txt` verified on disk as **CC BY 4.0**. README claims `2,598` images; `git HEAD` has `2,578` dataset entries; `2,485` extracted on Windows (`87` `?`-named files + `6` case-colliding files skipped).\n")
        f.write("- **All Mendeley datasets (`chilli_mendeley`, `groundnut_mendeley_10361`, `groundnut_mendeley_1720`, `wheat_mendeley_leaf`, `wheat_mendeley_nitrogen_leaf_rust`):** Licensed under **CC BY 4.0** with attribution required.\n")

    # 7. DATASET_AUDIT_SUMMARY.md
    total_imgs = len(records)
    total_corrupted = sum(1 for r in records if r.corrupted)
    total_within_exact_files = sum(len(g) for g in within_exact)
    total_near_files = sum(len(m) for _, m, _ in near_clusters)

    sum_path = os.path.join(reports_dir, "DATASET_AUDIT_SUMMARY.md")
    with open(sum_path, "w", encoding="utf-8") as f:
        f.write("# Smart Crop Health — Complete Dataset Audit Summary\n\n")
        f.write(f"- **Total Datasets Inspected:** {len(specs)}\n")
        f.write(f"- **Total Images Audited:** {total_imgs:,}\n")
        f.write(f"- **Total Corrupted / Unreadable Images:** {total_corrupted}\n")
        f.write(f"- **Within-Dataset Exact Duplicate Groups (SHA-256):** {len(within_exact):,} ({total_within_exact_files:,} files)\n")
        f.write(f"- **Near-Duplicate Clusters (dHash <= 5):** {len(near_clusters):,} ({total_near_files:,} files)\n")
        f.write(f"- **Cross-Dataset Exact Duplicate Groups:** {len(cross_exact):,}\n")
        f.write(f"- **Cross-Dataset Near-Duplicate Clusters:** {len(cross_near):,}\n")
        f.write(f"- **Thresholds:** `BLUR_LAPLACIAN_THRESHOLD={BLUR_LAPLACIAN_THRESHOLD}`, `EXTREMELY_SMALL_MIN_SIDE={EXTREMELY_SMALL_MIN_SIDE}px`\n\n")

        f.write("## Per-Dataset Evaluation & Recommendations\n\n")
        f.write("| Dataset ID | Images | Corrupted | Exact Dup Groups | Near-Dup Clusters | Recommendation | Rationale |\n")
        f.write("| --- | ---: | ---: | ---: | ---: | --- | --- |\n")

        within_exact_by_ds = Counter()
        for grp in within_exact:
            within_exact_by_ds[grp[0].dataset_id] += 1
        near_by_ds = Counter()
        for _, members, _ in near_clusters:
            for dsid in {m.dataset_id for m in members}:
                near_by_ds[dsid] += 1

        recs_eval = {
            "chilli_kaggle": ("NEEDS MANUAL REVIEW", "6,755 images, heavy augmentation in train (up to 2,000/class) vs 10/class in test/valid; no bundled LICENSE file; 'Yellowish' label needs review."),
            "chilli_mendeley": ("SUITABLE WITH CLEANING", "Use only un-augmented subsets (cropped=532 or resized_raw_images=1,932); exclude cropped_resized/augment (10,987) to prevent leakage."),
            "chilli_preexisting_loose": ("NOT RECOMMENDED", "Redundant pre-existing copy of chilli_mendeley directly under raw/chilli/; exclude from training to avoid 100% cross-dataset duplication."),
            "groundnut_mendeley_10361": ("SUITABLE WITH CLEANING", "Use Raw_Data (3,058 original 1200x800 images across 5 classes, including abiotic nutrition deficiency) with fresh splits; exclude augmented Groundnut_Leaf_dataset (10,360) for unbiased eval."),
            "groundnut_mendeley_1720": ("SUITABLE", "1,720 clean 4624x3472 field JPGs across 5 classes (West Bengal); 0 corrupted; CC BY 4.0."),
            "wheat_mendeley_leaf": ("SUITABLE WITH CLEANING", "407 clean DSLR field JPGs (Ethiopia, 3 classes); small size & varied cropped dimensions require fresh stratified splitting."),
            "wheat_mendeley_nitrogen_leaf_rust": ("SUITABLE", "1,459 clean field JPGs (IARI India) across 2 sub-datasets (WheatLeafRust=859, Ndeficient=600 abiotic stress) with preserved train/val/test splits."),
            "plantdoc": ("SUITABLE WITH CLEANING", "2,485 clean multi-crop images (CC BY 4.0); severe imbalance (Tomato two spotted spider mites=2 in train, 0 in test); 87 ?-named files skipped on Windows."),
        }

        for spec in specs:
            recs = by_ds.get(spec.dataset_id, [])
            corr = sum(1 for r in recs if r.corrupted)
            ex_g = within_exact_by_ds[spec.dataset_id]
            nr_c = near_by_ds[spec.dataset_id]
            rating, reason = recs_eval[spec.dataset_id]
            f.write(f"| `{spec.dataset_id}` | {len(recs):,} | {corr} | {ex_g:,} | {nr_c:,} | **{rating}** | {reason} |\n")

    print("AUDIT_COMPLETE")
    print(f"TOTAL_IMAGES: {total_imgs}, CORRUPTED: {total_corrupted}")
    print(f"WITHIN_EXACT_GROUPS: {len(within_exact)}, CROSS_EXACT_GROUPS: {len(cross_exact)}")
    print(f"NEAR_CLUSTERS: {len(near_clusters)}, CROSS_NEAR_CLUSTERS: {len(cross_near)}")
    for spec in specs:
        recs = by_ds.get(spec.dataset_id, [])
        print(f"  {spec.dataset_id}: {len(recs)} images, corrupted={sum(1 for r in recs if r.corrupted)}, flagged={sum(1 for r in recs if r.flags)}")


if __name__ == "__main__":
    raw = os.path.join(_REPO_ROOT, "ml", "datasets", "raw")
    rep = os.path.join(_REPO_ROOT, "ml", "datasets", "reports")
    run_audit(raw, rep)
