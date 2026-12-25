# E5-B2 Training Implementation Report: Initial 4-Class Crop/Leaf Gate

**Date:** 2026-12-25  
**Scope:** Isolated `MobileNetV3-Small` 4-class Crop/Leaf Gate under `ml/experiments/e5b2/`  
**Status:** Implemented, Unit-Tested & Executed (Experimental Only — Not Integrated into Production)

---

## 1. Files Created

| File | Purpose |
| :--- | :--- |
| [ml/experiments/e5b2/prepare_gate_data.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/prepare_gate_data.py) | Builds and verifies the 4-class `gate_manifest.csv` + `gate_stress_manifest.csv` with SHA-256 and `dHash <= 5` deduplication |
| [ml/experiments/e5b2/train_gate.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/train_gate.py) | Trains and evaluates `unweighted` and `weighted` `MobileNetV3-Small` variants with validation-only temperature scaling |
| [ml/experiments/e5b2/test_gate_training.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_gate_training.py) | 4 unit tests covering label mapping, preprocessing determinism, sqrt class weights, and split safeguards |
| [ml/experiments/e5b2/data/gate_manifest.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/gate_manifest.csv) | Verified `15,850`-image 4-class manifest (`0` SHA-256 / `dup_group_id` overlap) |
| [ml/experiments/e5b2/data/gate_stress_manifest.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/gate_stress_manifest.csv) | Isolated stress-test manifest holding excluded `np_00446` (`blurry_candidate`) |
| [ml/experiments/e5b2/outputs/reproducibility_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/reproducibility_config.json) | Exact seed, architecture, preprocessing, and training configuration |
| [ml/experiments/e5b2/outputs/e5b2_gate_comparison.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/e5b2_gate_comparison.json) | Full evaluation metrics, confusion matrices, safety rates, source breakdowns, and latency benchmarks |

---

## 2. Dataset Verification & Safeguards (`n = 15,850`)

- **Split Totals:** `train = 10,435`, `val = 2,251`, `test = 3,164` (`0` corrupt images, `104` exact/cross-dataset `other_crop_leaf` duplicates skipped, `sha256_overlap_across_splits = 0`, `dup_group_overlap_across_splits = 0`).
- **Excluded Blurry Candidate:** `np_00446` (`non_plant`, `wikimedia_commons:environment`, `blur_score_raw = 31.95`) was excluded from `gate_manifest.csv` and preserved in `gate_stress_manifest.csv`.
- **SoilClass Session Isolation:** All `180` `mendeley_soilclass:soil_ground` images remain strictly in `train` (`0` in `val`/`test`).

### 2.1 Class & Source Distribution by Split

| Class | Source Dataset | Train | Val | Test | Total |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `cotton_leaf` | `mendeley_cotton_ripon` | 787 | 170 | 167 | 1,124 |
| `cotton_leaf` | `mendeley_sar_cld_2024` | 1,488 | 320 | 319 | 2,127 |
| `groundnut_leaf` | `groundnut_mendeley_10361` | 2,140 | 458 | 460 | 3,058 |
| `groundnut_leaf` | `groundnut_mendeley_1720` | 1,186 | 254 | 255 | 1,695 |
| `other_crop_leaf` | `chilli_mendeley_resized_raw` | 1,352 | 290 | 290 | 1,932 |
| `other_crop_leaf` | `plantdoc` *(excl. Bell_pepper)* | 1,648 | 353 | 353 | 2,354 |
| `other_crop_leaf` | `tomato_mendeley_khan` | 74 | 16 | 16 | 106 |
| `other_crop_leaf` | `tomato_mendeley_real_world` | 720 | 154 | 154 | 1,028 |
| `other_crop_leaf` | `wheat_mendeley_leaf` | 284 | 61 | 61 | 406 |
| `other_crop_leaf` | `wheat_mendeley_nitrogen_leaf_rust` | 431 | 12 | 927 | 1,370 |
| `non_plant` | `mendeley_soilclass:soil_ground` | 180 | 0 | 0 | 180 |
| `non_plant` | `wikimedia_commons:soil_ground` | 22 | 4 | 6 | 32 |
| `non_plant` | `wikimedia_commons:hands_tools` | 60 | 54 | 69 | 183 |
| `non_plant` | `wikimedia_commons:environment` | 28 | 58 | 48 | 134 |
| `non_plant` | `wikimedia_commons:other_objects` | 35 | 47 | 39 | 121 |
| **Total** | | **10,435** | **2,251** | **3,164** | **15,850** |

---

## 3. Model, Preprocessing & Training Setup

- **Architecture:** `mobilenet_v3_small` (`MobileNet_V3_Small_Weights.IMAGENET1K_V1`, 4-class head, `1,521,956` parameters, `5.94 MB` checkpoint).
- **Preprocessing:** `ImageOps.exif_transpose -> RGB`; `get_e1_eval_transform()` (`Resize(256, BILINEAR) -> CenterCrop(224) -> ToTensor -> ImageNetNormalize`) for val/test; `get_e1_train_transform()` for training.
- **Schedule (Seed `42`):** Stage 1 (`3` epochs frozen backbone, `lr=1e-3`) + Stage 2 (`10` max epochs full fine-tune, `lr=2e-4`, `CosineAnnealingLR`, early stopping `patience=4` on `val_macro_f1`).
- **Imbalance Ablation:** Compared `unweighted` (`[1.0, 1.0, 1.0, 1.0]`) against `weighted` sqrt-inverse-frequency (`[0.7717, 0.6383, 0.5482, 2.0418]`).

---

## 4. Reproduction Commands & Unit Test Status

```powershell
ml\.venv\Scripts\python.exe ml\experiments\e5b2\prepare_gate_data.py
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_gate_training.py
ml\.venv\Scripts\python.exe ml\experiments\e5b2\train_gate.py
```

- **Unit Tests (`test_gate_training.py`):** `4/4` passed (`0.290s`).
- **Training & Evaluation (`train_gate.py`):** Exited with code `0` (`E5B2_TRAINING_COMPLETE`).
