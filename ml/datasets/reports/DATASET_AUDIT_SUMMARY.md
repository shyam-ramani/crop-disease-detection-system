# Smart Crop Health — Complete Dataset Audit Summary

- **Total Datasets Inspected:** 8
- **Total Images Audited:** 54,210
- **Total Corrupted / Unreadable Images:** 0
- **Within-Dataset Exact Duplicate Groups (SHA-256):** 673 (1,465 files)
- **Near-Duplicate Clusters (dHash <= 5):** 2,507 (9,252 files)
- **Cross-Dataset Exact Duplicate Groups:** 13,981
- **Cross-Dataset Near-Duplicate Clusters:** 882
- **Thresholds:** `BLUR_LAPLACIAN_THRESHOLD=35.0`, `EXTREMELY_SMALL_MIN_SIDE=64px`

## Per-Dataset Evaluation & Recommendations

| Dataset ID | Images | Corrupted | Exact Dup Groups | Near-Dup Clusters | Recommendation | Rationale |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `chilli_kaggle` | 6,755 | 0 | 555 | 392 | **NEEDS MANUAL REVIEW** | 6,755 images, heavy augmentation in train (up to 2,000/class) vs 10/class in test/valid; no bundled LICENSE file; 'Yellowish' label needs review. |
| `chilli_mendeley` | 13,983 | 0 | 2 | 871 | **SUITABLE WITH CLEANING** | Use only un-augmented subsets (cropped=532 or resized_raw_images=1,932); exclude cropped_resized/augment (10,987) to prevent leakage. |
| `chilli_preexisting_loose` | 13,983 | 0 | 2 | 871 | **NOT RECOMMENDED** | Redundant pre-existing copy of chilli_mendeley directly under raw/chilli/; exclude from training to avoid 100% cross-dataset duplication. |
| `groundnut_mendeley_10361` | 13,418 | 0 | 9 | 927 | **SUITABLE WITH CLEANING** | Use Raw_Data (3,058 original 1200x800 images across 5 classes, including abiotic nutrition deficiency) with fresh splits; exclude augmented Groundnut_Leaf_dataset (10,360) for unbiased eval. |
| `groundnut_mendeley_1720` | 1,720 | 0 | 24 | 252 | **SUITABLE** | 1,720 clean 4624x3472 field JPGs across 5 classes (West Bengal); 0 corrupted; CC BY 4.0. |
| `wheat_mendeley_leaf` | 407 | 0 | 1 | 2 | **SUITABLE WITH CLEANING** | 407 clean DSLR field JPGs (Ethiopia, 3 classes); small size & varied cropped dimensions require fresh stratified splitting. |
| `wheat_mendeley_nitrogen_leaf_rust` | 1,459 | 0 | 69 | 7 | **SUITABLE** | 1,459 clean field JPGs (IARI India) across 2 sub-datasets (WheatLeafRust=859, Ndeficient=600 abiotic stress) with preserved train/val/test splits. |
| `plantdoc` | 2,485 | 0 | 11 | 71 | **SUITABLE WITH CLEANING** | 2,485 clean multi-crop images (CC BY 4.0); severe imbalance (Tomato two spotted spider mites=2 in train, 0 in test); 87 ?-named files skipped on Windows. |
