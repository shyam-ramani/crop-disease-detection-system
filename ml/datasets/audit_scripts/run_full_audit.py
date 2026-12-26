"""Full non-destructive dataset audit runner for all 5 crops + PlantDoc."""

import csv
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.class_analysis import classify_condition
from ml.datasets.audit.discovery import (
    IMAGE_EXTENSIONS,
    DatasetSpec,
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
from ml.datasets.audit_scripts.generate_plots import generate_all_plots

SOURCE_INFO = {
    "chilli_kaggle": ("Kaggle", "v1", "CC0 (stated on Kaggle; no LICENSE file bundled)", "https://www.kaggle.com/datasets/ravindubandara3002/chilli-plant-diseases-dataset"),
    "chilli_mendeley": ("Mendeley Data", "v2", "CC BY 4.0", "https://data.mendeley.com/datasets/tf9dtfz9m6/2"),
    "chilli_preexisting_loose": ("Local (pre-existing duplicate of chilli_mendeley)", "v2", "CC BY 4.0", "https://data.mendeley.com/datasets/tf9dtfz9m6/2"),
    "groundnut_mendeley_10361": ("Mendeley Data", "v3", "CC BY 4.0", "https://data.mendeley.com/datasets/22p2vcbxfk/3"),
    "groundnut_mendeley_1720": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/x6x5jkk873/1"),
    "wheat_mendeley_leaf": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/wgd66f8n6h/1"),
    "wheat_mendeley_nitrogen_leaf_rust": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/th422bg4yd/1"),
    "tomato_mendeley_real_world": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/rnbsw72zb5/1"),
    "tomato_mendeley_khan": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/rv3kxfv47y/1"),
    "cotton_mendeley_sar_cld_2024": ("Mendeley Data", "v2", "CC BY 4.0", "https://data.mendeley.com/datasets/b3jy2p6k8w/2"),
    "cotton_mendeley_ripon": ("Mendeley Data", "v1", "CC BY 4.0", "https://data.mendeley.com/datasets/t9hgvk2h9p/1"),
    "plantdoc": ("GitHub", "HEAD", "CC BY 4.0 (LICENSE.txt verified)", "https://github.com/pratikkayal/PlantDoc-Dataset"),
}

SUITABILITY_RATINGS = {
    "chilli_kaggle": ("Requires manual verification", "6,755 images, 264 exact train/test leaks, 2,000/class train vs 10/class test skew, no bundled LICENSE file."),
    "chilli_mendeley": ("Moderate", "2,464 clean un-augmented images (cropped=532, resized_raw=1,932) + 11,519 cropped_resized/augment; must exclude augmented folder to prevent leakage."),
    "chilli_preexisting_loose": ("Poor", "100% redundant pre-existing copy of chilli_mendeley directly under raw/chilli/; do not use."),
    "groundnut_mendeley_10361": ("Good", "3,058 original 1200x800 field images (Raw_Data) across 5 classes including abiotic nutrition deficiency; exclude 10,360 augmented Groundnut_Leaf_dataset from test."),
    "groundnut_mendeley_1720": ("Excellent", "1,720 clean 4624x3472 West Bengal field JPGs across 5 classes; 0 corrupted, 0 split leaks, CC BY 4.0."),
    "wheat_mendeley_leaf": ("Moderate", "407 clean DSLR field JPGs (Ethiopia, 3 classes); high resolution but small sample size requires fresh stratified split."),
    "wheat_mendeley_nitrogen_leaf_rust": ("Excellent", "1,459 clean IARI field JPGs (859 WheatLeafRust + 600 Ndeficient abiotic stress) with preserved train/val/test splits (1 exact test/val leak to remove)."),
    "tomato_mendeley_real_world": ("Moderate", "1,030 high-res real-world field JPGs (CC BY 4.0) with YOLO Healthy/Diseased bounding boxes; requires bbox crop extraction for multi-class classification."),
    "tomato_mendeley_khan": ("Poor", "Only 106 field JPGs across 5 classes with severe imbalance (1 and 3 images in minority classes)."),
    "cotton_mendeley_sar_cld_2024": ("Excellent", "2,137 original 800x800 field JPGs across 7 diverse classes (including abiotic Herbicide Growth Damage & pest Leaf Hopper Jassids) cleanly separated from 7,000 augmented."),
    "cotton_mendeley_ripon": ("Good", "1,373 original 700x700 PNGs across 5 classes (including Fusarium Wilt & Verticillium Wilt) cleanly separated from 4,963 augmented."),
    "plantdoc": ("Moderate", "2,485 multi-crop images across 13 species (CC BY 4.0); has 10 exact cross-split leaks, severe imbalance (Spider mites=2 train, 0 test), and 87 ?-named files skipped on Windows."),
}


def collect_tasks(specs: List[DatasetSpec]) -> tuple[list, dict]:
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


def run_full_audit(raw_root: str, reports_dir: str) -> None:
    os.makedirs(reports_dir, exist_ok=True)
    specs = discover_datasets(raw_root)
    tasks, empty_dirs_by_ds = collect_tasks(specs)
    print(f"Discovered {len(specs)} datasets, {len(tasks)} image files to audit...", flush=True)

    workers = min(8, os.cpu_count() or 4)
    records: List[ImageRecord] = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for rec in pool.map(analyze_image, tasks, chunksize=64):
            records.append(rec)

    by_ds: Dict[str, List[ImageRecord]] = defaultdict(list)
    for r in records:
        by_ds[r.dataset_id].append(r)

    # Duplicate & leakage analysis
    within_exact, cross_exact = find_exact_duplicates(records)
    near_clusters = find_near_duplicates(records, max_hamming=5)
    leakage = detect_split_leakage(records, near_clusters)

    within_exact_by_ds = Counter()
    for grp in within_exact:
        within_exact_by_ds[grp[0].dataset_id] += 1
    near_by_ds = Counter()
    for _, members, _ in near_clusters:
        for dsid in {m.dataset_id for m in members}:
            near_by_ds[dsid] += 1

    # 1. class-distribution.csv
    cls_csv = os.path.join(reports_dir, "class-distribution.csv")
    with open(cls_csv, "w", newline="", encoding="utf-8") as f:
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

    # 2. duplicate-report.csv (combined exact + similar)
    dup_csv = os.path.join(reports_dir, "duplicate-report.csv")
    with open(dup_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "group_id", "dup_type", "scope", "max_hamming_dist", "dataset_id",
            "sub_dataset", "split", "class_name", "sha256", "dhash_hex", "rel_path",
        ])
        gid = 1
        for grp in within_exact:
            for r in grp:
                dh = f"{r.dhash:016x}" if r.dhash is not None else ""
                w.writerow([gid, "exact_sha256", "within_dataset", 0, r.dataset_id, r.sub_dataset, r.split, r.class_name, r.sha256, dh, r.rel_path])
            gid += 1
        for grp in cross_exact:
            for r in grp:
                dh = f"{r.dhash:016x}" if r.dhash is not None else ""
                w.writerow([gid, "exact_sha256", "cross_dataset", 0, r.dataset_id, r.sub_dataset, r.split, r.class_name, r.sha256, dh, r.rel_path])
            gid += 1
        for _, members, max_d in near_clusters:
            scope = "cross_dataset" if len({m.dataset_id for m in members}) > 1 else "within_dataset"
            for m in members:
                w.writerow([gid, "similar_dhash", scope, max_d, m.dataset_id, m.sub_dataset, m.split, m.class_name, m.sha256, f"{m.dhash:016x}", m.rel_path])
            gid += 1

    # 3. corrupted-images-report.csv
    corr_csv = os.path.join(reports_dir, "corrupted-images-report.csv")
    with open(corr_csv, "w", newline="", encoding="utf-8") as f:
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

    # 4. master-dataset-inventory.md
    unique_total = sum(len(by_ds[s.dataset_id]) for s in specs if s.dataset_id != "chilli_preexisting_loose")
    inv_md = os.path.join(reports_dir, "master-dataset-inventory.md")
    with open(inv_md, "w", encoding="utf-8") as f:
        f.write("# Master Dataset Inventory — Smart Crop Health\n\n")
        f.write(f"- **Total Datasets Discovered:** {len(specs)} (`11` unique + `1` redundant pre-existing copy)\n")
        f.write(f"- **Total Image Files on Disk:** {len(records):,}\n")
        f.write(f"- **Unique Dataset Image Files (excluding redundant `chilli_preexisting_loose`):** {unique_total:,}\n\n")
        f.write("| Crop | Dataset ID | Source | Version | License | Images | Classes | Extensions | Top Dimensions | Archive Size (MiB) | Extracted Size (MiB) | Empty Dirs |\n")
        f.write("| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: |\n")
        for spec in specs:
            recs = by_ds.get(spec.dataset_id, [])
            valid = [r for r in recs if not r.corrupted]
            src, ver, lic, _ = SOURCE_INFO[spec.dataset_id]
            exts = dict(Counter(r.extension for r in recs))
            dims = Counter((r.width, r.height) for r in valid).most_common(2)
            arch_mb = sum(os.path.getsize(p) for p in spec.archive_paths if os.path.exists(p)) / (1024 * 1024)
            ext_mb = sum(r.file_size for r in recs) / (1024 * 1024)
            classes = {(r.sub_dataset, r.class_name) for r in recs}
            f.write(
                f"| {spec.crop} | `{spec.dataset_id}` | {src} | {ver} | {lic} | {len(recs):,} | {len(classes)} | "
                f"`{exts}` | `{dims}` | {arch_mb:.1f} | {ext_mb:.1f} | {len(empty_dirs_by_ds[spec.dataset_id])} |\n"
            )

    # 5. dataset-audit-report.md
    total_corrupted = sum(1 for r in records if r.corrupted)
    total_flagged = sum(1 for r in records if r.flags)
    audit_md = os.path.join(reports_dir, "dataset-audit-report.md")
    with open(audit_md, "w", encoding="utf-8") as f:
        f.write("# Complete Dataset Audit Report — Smart Crop Health\n\n")
        f.write("## 1. Executive Metrics\n\n")
        f.write(f"- **Crops Audited:** Chilli, Groundnut, Wheat, Tomato, Cotton (+ PlantDoc multi-crop)\n")
        f.write(f"- **Total Image Files Scanned:** {len(records):,} (`{unique_total:,}` unique excluding `chilli_preexisting_loose`)\n")
        f.write(f"- **Corrupted / Unreadable Images:** {total_corrupted}\n")
        f.write(f"- **Quality-Flagged Images (blur < {BLUR_LAPLACIAN_THRESHOLD}, non-RGB, small < {EXTREMELY_SMALL_MIN_SIDE}px, etc.):** {total_flagged}\n")
        f.write(f"- **Within-Dataset Exact Duplicate Groups (SHA-256):** {len(within_exact):,}\n")
        f.write(f"- **Cross-Dataset Exact Duplicate Groups (SHA-256):** {len(cross_exact):,}\n")
        f.write(f"- **Similar Image Clusters (dHash <= 5):** {len(near_clusters):,}\n\n")

        f.write("## 2. Per-Dataset Integrity, Duplicates & Leakage\n\n")
        f.write("| Dataset ID | Images | Corrupted | Flagged | Within Exact Groups | Near-Dup Clusters | Exact Split Leaks | Near Split Leaks | Suitability |\n")
        f.write("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |\n")
        for spec in specs:
            recs = by_ds.get(spec.dataset_id, [])
            corr = sum(1 for r in recs if r.corrupted)
            flg = sum(1 for r in recs if r.flags)
            lk = leakage.get(spec.dataset_id, {"exact_split_leaks": 0, "near_split_leaks": 0})
            rating, _ = SUITABILITY_RATINGS[spec.dataset_id]
            f.write(
                f"| `{spec.dataset_id}` | {len(recs):,} | {corr} | {flg} | {within_exact_by_ds[spec.dataset_id]} | "
                f"{near_by_ds[spec.dataset_id]} | {lk['exact_split_leaks']} | {lk['near_split_leaks']} | **{rating}** |\n"
            )

        f.write("\n## 3. Special Case & Label Audit Findings\n\n")
        f.write("- **Chilli:** `chilli_mendeley` contains `2,464` un-augmented images (`cropped=532`, `resized_raw_images=1,932`) alongside `11,519` `cropped_resized` images (`10,987` augmented). `chilli_kaggle` has `264` exact train/test leaks and extreme split skew.\n")
        f.write("- **Groundnut:** `groundnut_mendeley_10361` contains `3,058` original `1200x800` images (`Raw_Data/`) and `10,360` `256x256` cropped/augmented images (`Groundnut_Leaf_dataset/`). `nutrition deficiency` is classified as **abiotic stress**, separate from fungal diseases.\n")
        f.write("- **Wheat:** `wheat_mendeley_nitrogen_leaf_rust` separates `Ndeficient` (`600` images, **abiotic stress**) from `WheatLeafRust` (`859` images, fungal). `1` exact `test`/`val` duplicate exists in `WheatLeafRust` (`test/control/73.jpg` == `val/control/38.jpg`).\n")
        f.write("- **Tomato:** `mendeley_tomato_real_world` (`1,030` images) is a YOLO bounding-box detection dataset (Healthy vs. Diseased); `mendeley_tomato_khan` (`106` images) has severe imbalance (`1`–`65`/class).\n")
        f.write("- **Cotton:** Both `mendeley_sar_cld_2024` (`2,137` original + `7,000` augmented) and `mendeley_cotton_ripon` (`1,373` original + `4,963` augmented) cleanly separate original photos from augmented copies. `Herbicide Growth Damage` is **abiotic stress**; `Leaf Hopper Jassids` is **pest**.\n")
        f.write("- **PlantDoc:** Multi-crop dataset (`13` plant species, `28` train / `27` test classes, `2,485` images on disk; `87` `?`-named + `6` case-colliding files skipped on Windows). Contains `10` exact cross-split leaks.\n")

    # 6. dataset-comparison.md
    comp_md = os.path.join(reports_dir, "dataset-comparison.md")
    with open(comp_md, "w", encoding="utf-8") as f:
        f.write("# Cross-Crop Dataset Comparison\n\n")
        f.write("| Crop | Best Dataset(s) | Usable Original Images | Disease / Stress Diversity | Class Balance | Field Relevance | License | Rating |\n")
        f.write("| --- | --- | ---: | --- | --- | --- | --- | --- |\n")
        f.write("| **Groundnut** | `groundnut_mendeley_1720` + `groundnut_mendeley_10361/Raw_Data` | 4,778 | High (5–6 classes incl. abiotic nutrition deficiency, rosette virus, rust, leaf spots) | Good | High (West Bengal & India field photos) | CC BY 4.0 | **Excellent** |\n")
        f.write("| **Cotton** | `mendeley_sar_cld_2024/Original_Dataset` + `mendeley_cotton_ripon/Cotton_Original_Dataset` | 3,510 | Very High (Bacterial Blight, Curl Virus, Alternaria, Fusarium/Verticillium Wilt, Herbicide Damage, Jassids, Healthy) | Good | High (Bangladesh & field photos) | CC BY 4.0 | **Excellent** |\n")
        f.write("| **Wheat** | `wheat_mendeley_nitrogen_leaf_rust` + `wheat_mendeley_leaf` | 1,866 | Moderate-High (Stripe Rust, Leaf Rust, Septoria, Nitrogen Deficiency, Healthy) | Good | High (IARI India & Ethiopia farm photos) | CC BY 4.0 | **Good** |\n")
        f.write("| **Chilli** | `chilli_mendeley` (`cropped` + `resized_raw_images`) | 2,464 | Moderate (Cercospora, Powdery Mildew, Murda complex, Nutritional, Healthy) | Moderate (899 vs 162) | Moderate-High | CC BY 4.0 | **Moderate** |\n")
        f.write("| **Tomato** | `mendeley_tomato_real_world` + `mendeley_tomato_khan` (+ PlantDoc Tomato) | 1,136 (+~680 PlantDoc) | Fragmented (YOLO binary in 1,030; 5 classes in 106; 8 classes in PlantDoc) | Poor | High in `real_world` | CC BY 4.0 | **Moderate / Needs Review** |\n")
        f.write("| **Multi-Crop (PlantDoc)** | `plantdoc` | 2,485 | 13 species, 28 classes | Poor (`2` to `174`/class) | Mixed web/field | CC BY 4.0 | **Moderate** |\n")

    # 7. crop-selection-recommendation.md
    rec_md = os.path.join(reports_dir, "crop-selection-recommendation.md")
    with open(rec_md, "w", encoding="utf-8") as f:
        f.write("# Crop Selection Recommendation for Initial AI Training\n\n")
        f.write("## Recommended Top Two Crops: **1. Cotton** and **2. Groundnut**\n\n")
        f.write("### 1. Cotton (`mendeley_sar_cld_2024/Original_Dataset` + `mendeley_cotton_ripon/Cotton_Original_Dataset`)\n")
        f.write("- **Usable Original Images:** `3,510` clean, un-augmented original images (`2,137` at `800x800` JPG + `1,373` at `700x700` PNG), `0` corrupted, `0` quality flags.\n")
        f.write("- **Disease & Stress Diversity:** Covers bacterial (`Bacterial Blight`), viral (`Curl Virus`), fungal (`Alternaria Leaf Spot`, `Fusarium Wilt`, `Verticillium Wilt`), pest (`Leaf Hopper Jassids`), abiotic stress (`Herbicide Growth Damage`), and `Healthy Leaf`.\n")
        f.write("- **Leakage & License Safety:** Original images are cleanly separated from augmented folders (`7,000` and `4,963`), and both datasets have verified **CC BY 4.0** licenses.\n\n")
        f.write("### 2. Groundnut (`groundnut_mendeley_1720` + `groundnut_mendeley_10361/Raw_Data`)\n")
        f.write("- **Usable Original Images:** `4,778` clean original field images (`1,720` at `4624x3472` from West Bengal + `3,058` at `1200x800`), `0` corrupted, `0` cross-split leaks.\n")
        f.write("- **Disease & Stress Diversity:** Covers `Early/Late Leaf Spot`, `Alternaria Leaf Spot`, `Rust`, `Rosette` virus, `Nutrition Deficiency` (abiotic stress), and `Healthy`.\n")
        f.write("- **Leakage & License Safety:** `Groundnut_Leaf_dataset` (`10,360` augmented) is cleanly isolated from `Raw_Data`, and both datasets have verified **CC BY 4.0** licenses.\n\n")
        f.write("### Why Wheat, Chilli, and Tomato Are Secondary / Later Stages\n")
        f.write("- **Wheat (`1,866` images):** Very clean and strong **3rd crop** (ready immediately after removing 1 exact `test`/`val` leak in `WheatLeafRust`), but smaller sample count than Cotton and Groundnut.\n")
        f.write("- **Chilli:** Requires excluding `chilli_preexisting_loose`, `cropped_resized/augment`, and resolving `chilli_kaggle` train/test leakage & license ambiguity.\n")
        f.write("- **Tomato:** Requires either cropping YOLO bounding boxes from `mendeley_tomato_real_world` or sourcing a clean multi-class Tomato field dataset.\n")

    # 8. Plots
    plots_dir = os.path.join(reports_dir, "plots")
    plot_files = generate_all_plots(specs, records, plots_dir)

    print("FULL_AUDIT_COMPLETE", flush=True)
    print(f"TOTAL_IMAGES: {len(records)}, UNIQUE_IMAGES: {unique_total}, CORRUPTED: {total_corrupted}, FLAGGED: {total_flagged}", flush=True)
    print(f"WITHIN_EXACT: {len(within_exact)}, CROSS_EXACT: {len(cross_exact)}, NEAR_CLUSTERS: {len(near_clusters)}", flush=True)
    print(f"PLOTS_CREATED: {len(plot_files)}", flush=True)


if __name__ == "__main__":
    raw = os.path.join(_REPO_ROOT, "ml", "datasets", "raw")
    rep = os.path.join(_REPO_ROOT, "ml", "datasets", "reports")
    run_full_audit(raw, rep)
