# Complete Dataset Audit Report — Smart Crop Health

## 1. Executive Metrics

- **Crops Audited:** Chilli, Groundnut, Wheat, Tomato, Cotton (+ PlantDoc multi-crop)
- **Total Image Files Scanned:** 70,819 (`56,836` unique excluding `chilli_preexisting_loose`)
- **Corrupted / Unreadable Images:** 0
- **Quality-Flagged Images (blur < 35.0, non-RGB, small < 64px, etc.):** 1503
- **Within-Dataset Exact Duplicate Groups (SHA-256):** 1,482
- **Cross-Dataset Exact Duplicate Groups (SHA-256):** 13,981
- **Similar Image Clusters (dHash <= 5):** 4,049

## 2. Per-Dataset Integrity, Duplicates & Leakage

| Dataset ID | Images | Corrupted | Flagged | Within Exact Groups | Near-Dup Clusters | Exact Split Leaks | Near Split Leaks | Suitability |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `chilli_kaggle` | 6,755 | 0 | 0 | 555 | 392 | 264 | 25 | **Requires manual verification** |
| `chilli_mendeley` | 13,983 | 0 | 45 | 2 | 871 | 0 | 2 | **Moderate** |
| `chilli_preexisting_loose` | 13,983 | 0 | 45 | 2 | 871 | 0 | 2 | **Poor** |
| `groundnut_mendeley_10361` | 13,418 | 0 | 27 | 9 | 927 | 0 | 0 | **Good** |
| `groundnut_mendeley_1720` | 1,720 | 0 | 0 | 24 | 252 | 0 | 0 | **Excellent** |
| `wheat_mendeley_leaf` | 407 | 0 | 0 | 1 | 2 | 0 | 0 | **Moderate** |
| `wheat_mendeley_nitrogen_leaf_rust` | 1,459 | 0 | 0 | 69 | 8 | 1 | 4 | **Excellent** |
| `tomato_mendeley_real_world` | 1,030 | 0 | 0 | 2 | 12 | 0 | 0 | **Moderate** |
| `tomato_mendeley_khan` | 106 | 0 | 0 | 0 | 7 | 0 | 0 | **Poor** |
| `cotton_mendeley_sar_cld_2024` | 9,137 | 0 | 1 | 585 | 1472 | 0 | 0 | **Excellent** |
| `cotton_mendeley_ripon` | 6,336 | 0 | 1373 | 222 | 52 | 0 | 0 | **Good** |
| `plantdoc` | 2,485 | 0 | 12 | 11 | 71 | 10 | 4 | **Moderate** |

## 3. Special Case & Label Audit Findings

- **Chilli:** `chilli_mendeley` contains `2,464` un-augmented images (`cropped=532`, `resized_raw_images=1,932`) alongside `11,519` `cropped_resized` images (`10,987` augmented). `chilli_kaggle` has `264` exact train/test leaks and extreme split skew.
- **Groundnut:** `groundnut_mendeley_10361` contains `3,058` original `1200x800` images (`Raw_Data/`) and `10,360` `256x256` cropped/augmented images (`Groundnut_Leaf_dataset/`). `nutrition deficiency` is classified as **abiotic stress**, separate from fungal diseases.
- **Wheat:** `wheat_mendeley_nitrogen_leaf_rust` separates `Ndeficient` (`600` images, **abiotic stress**) from `WheatLeafRust` (`859` images, fungal). `1` exact `test`/`val` duplicate exists in `WheatLeafRust` (`test/control/73.jpg` == `val/control/38.jpg`).
- **Tomato:** `mendeley_tomato_real_world` (`1,030` images) is a YOLO bounding-box detection dataset (Healthy vs. Diseased); `mendeley_tomato_khan` (`106` images) has severe imbalance (`1`–`65`/class).
- **Cotton:** Both `mendeley_sar_cld_2024` (`2,137` original + `7,000` augmented) and `mendeley_cotton_ripon` (`1,373` original + `4,963` augmented) cleanly separate original photos from augmented copies. `Herbicide Growth Damage` is **abiotic stress**; `Leaf Hopper Jassids` is **pest**.
- **PlantDoc:** Multi-crop dataset (`13` plant species, `28` train / `27` test classes, `2,485` images on disk; `87` `?`-named + `6` case-colliding files skipped on Windows). Contains `10` exact cross-split leaks.
