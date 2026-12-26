# Experiment E5-A Implementation Report: Post-Hoc OOD Detection

**Date:** 2026-12-21  
**Scope:** Isolated E5-A post-hoc Out-of-Distribution (OOD) detection under `ml/experiments/e5/`  
**Status:** Implemented & Executed (Experimental Only — Not Promoted to Production)

---

## 1. Pre-Implementation Verification

### 1.1 Frozen Classifier Checkpoints

Both disease classifiers were kept completely frozen (no retraining, no weight edits, no production inference edits):

| Crop | Experiment | Checkpoint Path | SHA-256 | Classes | Val Temp ($T$) | Unfiltered Test Macro F1 |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| Cotton | E3-A | `ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt` | `a9ce83b1f8b1a8fb10178ddc77c2e7ed21c2380fa8c69de618a5198455f22a6f` | 10 | `0.6496` | `0.9713` |
| Groundnut | E4 | `ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt` | `9ab0cf2c62f4c76d2099ad2f0a461c96f1ac38446d323ca770d00b20570ce5ce` | 8 | `0.8007` | `0.9420` |

### 1.2 Embedding & Preprocessing Verification

- **Preprocessing:** Reuses `ml/experiments/e1/transforms.py` (`load_rgb_exif()` + `get_e1_eval_transform()`: `Resize(256, BILINEAR) -> CenterCrop(224) -> ToTensor -> ImageNet Normalize`).
- **Architecture & 1280-D Embedding:** EfficientNet-B0 penultimate features are extracted via `model.avgpool(model.features(imgs)).flatten(1)` (shape `(B, 1280)`), matching the classifier input before `model.classifier`.

---

## 2. Files Created

| File | Purpose |
| :--- | :--- |
| `ml/experiments/e5/__init__.py` | Package initialization for isolated E5-A experiment |
| `ml/experiments/e5/prepare_ood.py` | Builds disjoint `unsupported_crop` and paired `poor_quality` manifests and datasets |
| `ml/experiments/e5/run_e5.py` | Executes 5-fold Group-Stratified CV calibration, `train/` Mahalanobis fitting, single-pass `test/` + `ood_test/` evaluation, Quality Gate evaluation, and ROC plotting |
| `ml/experiments/e5/data/unsupported_crop_manifest.csv` | 640 CC BY 4.0 unsupported-crop images split into `ood_val` (318) and `ood_test` (322) |
| `ml/experiments/e5/data/poor_quality_manifest.csv` | 480 paired degraded images (`blur`, `dark`, `overexposed`) |
| `ml/experiments/e5/data/ood_dataset_summary.json` | Machine-readable OOD dataset counts and insufficiency flags |
| `ml/experiments/e5/outputs/e5_evaluation_summary.json` | Full E5-A CV selection, threshold, detector, Quality Gate, and sensitivity metrics |
| `ml/experiments/e5/outputs/cotton/ood_roc_unsupported_crop.png` | Cotton ROC curve comparison across all 5 detectors |
| `ml/experiments/e5/outputs/groundnut/ood_roc_unsupported_crop.png` | Groundnut ROC curve comparison across all 5 detectors |

---

## 3. OOD Dataset Preparation & Leakage Controls

### 3.1 Unsupported Crop Dataset (`640` images)

- **Sources:** `chilli` (`160`), `wheat` (`160`), `tomato` (`160`), and `plantdoc_other` excluding `Bell_pepper` (`160`) — all CC BY 4.0 sources on disk.
- **Disjointness:** Filtered against all Cotton and Groundnut `train/`, `val/`, and `test/` images using exact SHA-256 and perceptual `dHash <= 5`.
- **Partitioning:** Split 50/50 into `ood_val` (`318` images, assigned across 5 CV folds) and `ood_test` (`322` images, untouched until final single-pass evaluation).

### 3.2 Poor-Quality Dataset (`480` images)

- Paired from clean ID images (`val -> ood_val`, `test -> ood_test`) across 3 degradations (`blur`, `dark`, `overexposed`):
  - Cotton `ood_val`: `120`, Cotton `ood_test`: `120`
  - Groundnut `ood_val`: `120`, Groundnut `ood_test`: `120`
- Evaluated separately on the **Image Quality Gate** (`blur_min=35.0`, `luma_min=35.0`, `luma_max=225.0`), and also reported separately as an OOD-only stress test without merging into `unsupported_crop` OOD metrics.

### 3.3 Insufficient Categories

- `non_plant`: `0` images on disk (`INSUFFICIENT_DATA_ON_DISK`)
- `unknown_disease`: `0` images on disk (`INSUFFICIENT_DATA_ON_DISK`)
- No synthetic or fabricated results were generated for either missing category.

---

## 4. Leakage-Free Calibration Protocol (5-Fold Group-Stratified CV)

1. **ID Partition Counts:**
   - **Cotton:** `train = 2,275`, `val = 490` (5 `dup_group_id`-respecting folds: `[101, 101, 98, 98, 92]`), `test = 486`
   - **Groundnut:** `train = 3,326`, `val = 712` (5 `dup_group_id`-respecting folds: `[145, 145, 143, 141, 138]`), `test = 715`
2. **Mahalanobis Parameter Estimation (`train/` only):**
   - Class means $\mu_c$ and tied residual covariance $\Sigma$ computed strictly on `train/` 1280-D embeddings.
   - Compared Ledoit-Wolf shrinkage (`shrinkage = 0.078` for Cotton, `0.0393` for Groundnut) against diagonal shrinkage $\lambda \in \{0.01, 0.05, 0.10, 0.25\}$ using `np.linalg.pinv(..., hermitian=True)`.
   - Both crops selected `diag_0.01` on 5-fold CV (`0.9150` Cotton vs `0.9098` LW; `0.9239` Groundnut vs `0.9219` LW).
3. **Energy & Fusion Selection (CV on `val` + `ood_val` only):**
   - Compared `Energy_Raw` ($T=1.0$) vs `Energy_T` ($T=T_{\text{val}}$); both crops selected `Energy_T` (`0.9340` vs `0.9138` Cotton; `0.8672` vs `0.8646` Groundnut).
   - Fusion z-score standardized `Energy_T` and `Mahalanobis` using `train_fold` statistics and selected $w \in \{0.25, 0.50, 0.75\}$; both crops selected $w = 0.50$ (`0.9539` Cotton CV AUROC; `0.9732` Groundnut CV AUROC).
4. **Threshold Selection:**
   - Operating thresholds calibrated at 95% ID retention on out-of-fold `val` scores only; `test/` and `ood_test/` were evaluated in a single final pass.

---

## 5. Reproduction Commands

```powershell
ml\.venv\Scripts\python.exe ml\experiments\e5\prepare_ood.py
ml\.venv\Scripts\python.exe ml\experiments\e5\run_e5.py
```

- **Environment:** Python `.venv`, PyTorch `2.6.0+cu124` on NVIDIA GeForce GTX 1650, `scikit-learn`, `Pillow`, `matplotlib`.
- **Execution Note:** `run_e5.py` initially failed with `AttributeError: module 'numpy.linalg' has no attribute 'pinvh'` and was fixed to `np.linalg.pinv(..., hermitian=True)` before completing with exit code `0`.
