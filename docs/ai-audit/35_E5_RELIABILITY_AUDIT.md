# E5-A Reliability Audit

**Date:** 2026-12-21  
**Audited Artifacts:**
- [run_e5.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/run_e5.py)
- [prepare_ood.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/prepare_ood.py)
- [image_analyzer.py](file:///c:/Users/Lenovo/smart-crop-health/ml/datasets/audit/image_analyzer.py)
- [e5_evaluation_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/outputs/e5_evaluation_summary.json)
- [ood_dataset_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/data/ood_dataset_summary.json)
- [33_E5_IMPLEMENTATION_REPORT.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/33_E5_IMPLEMENTATION_REPORT.md)
- [34_E5_EVALUATION_RESULTS.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/34_E5_EVALUATION_RESULTS.md)

---

## 1. Metric Verification Against `e5_evaluation_summary.json`

All metrics reported in `34_E5_EVALUATION_RESULTS.md` and the prompt match `ml/experiments/e5/outputs/e5_evaluation_summary.json` exactly:

- **Cotton (`Combined`, `w = 0.50`, `diag_0.01`, `Energy_T`, `threshold_val95 = 1.6579`):**
  - `AUROC = 0.9633`, `AUPR = 0.9363`, `FPR@95TPR = 0.1461`, `ID FRR = 0.0288`, `OOD DR = 0.6491`, `Coverage = 0.9712`, `Selective Acc = 0.9725`, `Selective Macro F1 = 0.9764`, `AURC = 0.0055`.
- **Groundnut (`Combined`, `w = 0.50`, `diag_0.01`, `Energy_T`, `threshold_val95 = 1.2783`):**
  - `AUROC = 0.9688`, `AUPR = 0.9318`, `FPR@95TPR = 0.1455`, `ID FRR = 0.0545`, `OOD DR = 0.8354`, `Coverage = 0.9455`, `Selective Acc = 0.9349`, `Selective Macro F1 = 0.9495`, `AURC = 0.0298`.
- **Image Quality Gate (`blur_min = 35.0`, `luma_min = 35.0`, `luma_max = 225.0`):**
  - Cotton: `0.7083` poor-quality rejection (`blur: 0.125`, `dark: 1.0`, `overexposed: 1.0`), `0.0` clean ID false rejection.
  - Groundnut: `0.6500` poor-quality rejection (`blur: 0.0`, `dark: 1.0`, `overexposed: 0.95`), `0.0` clean ID false rejection.

---

## 2. Score Direction & Threshold Definitions

In `run_e5.py` (lines 143–169), **higher scores uniformly indicate higher anomaly / OOD likelihood** across all five detectors:
- **`MSP`:** $1 - \max_c \text{softmax}(z / T)_c \in [0, 1]$
- **`Energy_Raw` / `Energy_T`:** $-T \cdot \log \sum_c \exp(z_c / T)$
- **`Mahalanobis`:** $\min_c (h - \mu_c)^\top \Sigma^{-1} (h - \mu_c)$ on 1280-D `avgpool(features(x))`
- **`Combined`:** $w \cdot z(\text{Energy}_T) + (1 - w) \cdot z(\text{Mahalanobis})$

**Decision Rule:** Samples with `score > threshold` are rejected as OOD; samples with `score <= threshold` are accepted as ID. Operating thresholds (`threshold_val95`) are calibrated as the mean 95th percentile of out-of-fold `val/` ID scores across the 5 CV folds (targeting 95% ID retention / 5% ID FRR).

---

## 3. Relationship Between `FPR@95TPR` and `OOD Detection Rate`

In `compute_ood_metrics()` (`run_e5.py` lines 161–169):
- **`fpr_at_95tpr`** is **threshold-free** with respect to `threshold_val95`: it finds the 5th percentile of `ood_test` scores (`tau_95ood`, i.e., 95% OOD True Positive Rate) and measures the fraction of clean `test/` ID images falsely rejected (`(id_scores > tau_95ood).mean()`). Lower is better.
- **`ood_detection_rate`** is **operating-point dependent**: it applies the fixed `val/`-calibrated `threshold_val95` and measures `(ood_scores > threshold_val95).mean()`. Higher is better.

This explains why Groundnut `Energy_T` has `AUROC = 0.8303` and `ood_detection_rate = 0.5155` at `threshold_val95 = -2.3634`, yet **`FPR@95TPR = 1.0000`**: the bottom 5% tail of unsupported-crop Groundnut `Energy_T` scores overlaps with even the most confident ID Groundnut images, so achieving 95% OOD recall with `Energy_T` alone would reject 100% of clean ID images. Adding Mahalanobis (`Combined`) cuts `FPR@95TPR` from `1.0000` to `0.1455`.

---

## 4. Calibration Fold Isolation & Duplicate-Group Separation

- **ID `val/` Fold Isolation:** `assign_group_stratified_folds()` (`run_e5.py` lines 95–110) groups `val_rows` by `(unified_class, dup_group_id)` before greedy balanced assignment. No `dup_group_id` can span multiple folds.
  - Cotton `val` (`490`): `[101, 101, 98, 98, 92]`
  - Groundnut `val` (`712`): `[145, 145, 143, 141, 138]`
- **OOD Disjointness:** `prepare_ood.py` filters `unsupported_crop` against all Cotton/Groundnut `train/val/test` SHA-256 hashes and `dHash <= 5`, and against already-selected OOD images (`seen_ood_shas`, `seen_ood_dhashes <= 5`), then splits 50/50 into `ood_val` (`318`) and `ood_test` (`322`).

---

## 5. Verification of Test-Set Isolation

Confirmed in `run_e5.py` lines 250–324:
- Mahalanobis class means and covariance precision matrices are fit exclusively on `train/`.
- Covariance shrinkage (`diag_0.01`), Energy variant (`Energy_T`), fusion weight (`w = 0.50`), z-score normalization statistics (`e_mu_final`, `e_sd_final`, `m_mu_final`, `m_sd_final`), and `threshold_val95` are computed exclusively from `val/` and `ood_val/`.
- `test/` and `ood_test/` are evaluated in a single final pass (lines 326–372).

---

## 6. Inspection of Combined Energy + Mahalanobis Fusion

- **CV Leakage Check:** Inside the 5-fold CV loop (`lines 301–309`), `e_mu, e_sd, m_mu, m_sd` are computed strictly on `val_folds != k` and applied to held-out `val_folds == k` and `ood_val_folds == k`. No held-out fold statistics leak into normalization.
- **Limitation Observed:** `Combined` uses sample `mean` and `std` for z-scoring. Because 1280-D Mahalanobis distances are positive and right-skewed (`threshold_val95 = 4764.9978` Cotton, `2972.2379` Groundnut), extreme ID outliers inflate `m_sd` and compress typical Mahalanobis differences. Robust scaling (median/IQR) or quantile mapping should be tested in E5-B.

---

## 7. Selective Accuracy, Coverage, and AURC Verification

Verified in `compute_selective_metrics()` (`run_e5.py` lines 181–206):
- `coverage = (id_scores <= threshold).mean()` on clean ID `test/` only.
- `selective_acc` and `selective_macro_f1` are computed strictly on accepted clean ID `test/` samples (`id_targets[accepted], id_preds[accepted]`), preventing OOD rejection from artificially inflating disease accuracy.
- `AURC` sorts ID `test/` samples by ascending anomaly score (`np.argsort(id_scores)`), computes cumulative error risk `cumsum(errors) / arange(1, N+1)`, and takes the mean. Calculation is mathematically sound.

---

## 8. Separation of Poor-Quality Evaluation

Verified: `quality_gate` (`run_e5.py` lines 374–387) is evaluated separately from `unsupported_crop` OOD detection. `poor_quality_ood_only` is logged in a separate JSON key (`line 370`) and never merged into `unsupported_crop` AUROC/AUPR/FPR@95TPR.

---

## 9. Methodological Limitations & Potential Metric Inflation Risks

1. **Critical Blur Metric Bug (`0.0%` Groundnut / `12.5%` Cotton Blur Detection):**
   - `compute_blur_score()` in `ml/datasets/audit/image_analyzer.py` (lines 57–66) downscales images to a `256x256` thumbnail **before** applying Pillow's `uint8` `ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128)`.
   - Meanwhile, `prepare_ood.py` applied `GaussianBlur(radius=6.0)` at **original resolution** (often 3000×4000px for Groundnut). Downscaling a 3000px image to 256px shrinks a `radius=6.0` blur to sub-pixel width, restoring apparent edge sharpness above `35.0`. Additionally, Pillow's `uint8` kernel clamps Laplacian responses to `[0, 255]`.
2. **Same-Source `ood_val` / `ood_test` Split:**
   - Although SHA-256 and `dHash <= 5` prevent near-duplicate leakage, `ood_val` and `ood_test` are drawn 50/50 from the **same** 7 Mendeley/PlantDoc directories. Therefore, `ood_test` measures same-domain held-out generalization rather than cross-domain/unseen-camera OOD generalization.
3. **Aggregated `unsupported_crop` Reporting:**
   - `e5_evaluation_summary.json` reports a single aggregate score across all 322 `ood_test` images without per-crop (`chilli`, `wheat`, `tomato`, `plantdoc_other`) or per-source (`chilli_mendeley_cropped` vs `plantdoc`, etc.) breakdown, masking whether easy lab/cropped sources inflate aggregate AUROC.
4. **Missing OOD Categories:**
   - `non_plant` (`0` images) and `unknown_disease` (`0` images) remain `INSUFFICIENT_DATA_ON_DISK`.
5. **No Dedicated Crop/Leaf Identification Gate:**
   - Without a dedicated crop/leaf gate, the disease OOD detector alone must absorb both non-target crops and non-leaf inputs.
