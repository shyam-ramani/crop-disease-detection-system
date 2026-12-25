# Experiment E5-B1 Implementation Report: Image Quality Gate & Source-Aware OOD Evaluation

**Date:** 2026-12-21  
**Scope:** Isolated E5-B1 under `ml/experiments/e5b1/` (E0–E4 and E5-A preserved untouched)  
**Status:** Implemented, Unit-Tested & Executed (Experimental Only — Not Promoted to Production)

---

## 1. Files Created

| File | Purpose |
| :--- | :--- |
| [ml/experiments/e5b1/__init__.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/__init__.py) | Package initialization for isolated E5-B1 experiment |
| [ml/experiments/e5b1/blur_metrics.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/blur_metrics.py) | `224x224` model-resolution `float64` Laplacian variance, Tenengrad, FFT high-frequency energy, and `val/`-only threshold calibration |
| [ml/experiments/e5b1/run_e5b1.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/run_e5b1.py) | Part A (`224x224` Quality Gate) + Part B (Robust vs Z-Score fusion, per-crop, per-source, and Leave-One-Source-Out OOD evaluation) |
| [ml/experiments/e5b1/test_e5b1.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/test_e5b1.py) | 5 unit tests covering blur metrics, E1 preprocessing consistency, threshold calibration, source aggregation, and test-set isolation |
| [ml/experiments/e5b1/outputs/e5b1_evaluation_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/outputs/e5b1_evaluation_summary.json) | Complete measured E5-B1 JSON outputs |

---

## 2. Part A — Blur Metric & Preprocessing Implementation

- **Model-Resolution Alignment (`preprocess_224_rgb`):** Applies `ImageOps.exif_transpose` (via `load_rgb_exif`), `RGB` conversion, `Resize(256, BILINEAR)`, and `CenterCrop(224)` — matching `get_e1_eval_transform()` spatial geometry before tensor normalization.
- **Unclamped Sharpness Metrics (`float64` grayscale in `[0, 255]`):**
  1. `laplacian_variance_float64`: 3×3 Laplacian (`[0,1,0; 1,-4,1; 0,1,0]`) via `scipy.ndimage.convolve(..., mode="reflect")`, eliminating Pillow's `uint8` `[0, 255]` clamping.
  2. `tenengrad_score`: Mean squared Sobel gradient magnitude `(Gx^2 + Gy^2).mean()` via `scipy.ndimage.sobel(..., mode="reflect")`.
  3. `fft_high_freq_energy`: Fraction of 2D FFT power outside central `low_freq_ratio = 0.05` radius.
- **Validation-Only Calibration:** Thresholds (`val_p1`, `val_p2`, `val_p5`) are calibrated strictly on clean `val/` ID images (`Cotton = 490`, `Groundnut = 712`), and the best blur metric is selected using `ood_val` (`val_p2`) without touching `test/` or `poor_quality ood_test/`.

---

## 3. Part B — OOD Evaluation Improvements

- **Score Normalization Comparison:** Compares E5-A `Combined_ZScore` (mean/std) against `Combined_Robust` (median/IQR) under identical 5-fold Group-Stratified CV (`val/` + `ood_val/`).
- **Per-Crop & Per-Source Breakdowns:** Reports AUROC, AUPR-OOD, FPR@95TPR, and OOD Detection Rate across all 4 OOD crops (`chilli`, `wheat`, `tomato`, `plantdoc_other`) and all 7 source datasets (`chilli_mendeley_cropped`, `chilli_mendeley_resized_raw`, `plantdoc`, `tomato_mendeley_khan`, `tomato_mendeley_real_world`, `wheat_mendeley_leaf`, `wheat_mendeley_nitrogen_leaf_rust`).
- **Leave-One-Source-Out (LOSO) Validation:** For each of the 7 sources $s$, calibrates CV fusion weight $w$, normalization statistics, and `threshold_val95` strictly on `val/` + `ood_val[source != s]`, then evaluates on `test/` vs. the unseen source $s$ (`ood_test[source == s]` and full unseen `ood_val + ood_test` for $s$).
- **Non-Plant & Unknown Disease:** Kept explicitly as `INSUFFICIENT_DATA_ON_DISK` (`n = 0`).

---

## 4. Unit Test & Execution Verification

```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b1/test_e5b1.py
ml\.venv\Scripts\python.exe ml\experiments\e5b1\run_e5b1.py
```

- **Unit Tests:** `5/5` passed (`Ran 5 tests in 0.169s - OK`) after tuning `fft_high_freq_energy(low_freq_ratio=0.05)` so periodic `block=8` checkerboards do not fall inside the excluded low-frequency disc.
- **Experiment Execution:** `run_e5b1.py` completed with exit code `0` (`E5B1_EVALUATION_COMPLETE`).
