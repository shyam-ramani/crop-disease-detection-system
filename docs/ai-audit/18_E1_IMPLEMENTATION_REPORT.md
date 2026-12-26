# 18 — Experiment E1 Implementation Report

## 1. Scope & Isolation
Experiment **E1 (Clean Preprocessing + Conflict Quarantine + Online Baseline Augmentation)** was implemented in isolation under `ml/experiments/e1/` without modifying raw datasets (`ml/datasets/raw/*`), baseline processed datasets (`ml/datasets/processed/*`), baseline checkpoints (`ml/models/*`), or baseline evaluation reports (`ml/evaluation/*`).

### Experiments Executed vs. Not Executed
- **Executed:** Experiment **E1** (dataset preparation + conflict quarantine + 2-stage EfficientNet-B0 training + untouched test evaluation + validation-only temperature scaling) for **Cotton** and **Groundnut**.
- **Not Executed:** Experiments **E2, E3, E4, E5, E6** (per strict E1-only scope).

---

## 2. Implemented Changes

### A. Consistent Image Orientation (`ImageOps.exif_transpose`)
- **Training / Validation / Testing:** `ml/experiments/e1/transforms.py` (`load_rgb_exif()`) opens each original image, applies `ImageOps.exif_transpose(im)` **exactly once**, and converts to `RGB`.
- **Inference:** Updated `ml/inference/predictor.py` (`_prepare_image()`) to apply `ImageOps.exif_transpose(im).convert("RGB")`, matching `ai-service/app/utils/image_validation.py`. When `ai-service` passes an already-transposed `PIL.Image` (EXIF `Orientation` tag stripped), `ImageOps.exif_transpose()` is a safe no-op.

### B. Consistent Preprocessing (`Resize(256, BILINEAR) → CenterCrop(224)`)
- **Shared Eval/Inference Transform:** `transforms.Resize(256, interpolation=InterpolationMode.BILINEAR)` → `transforms.CenterCrop(224)` → `transforms.ToTensor()` → ImageNet normalization (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`).
- **Inference Parity:** `ml/inference/predictor.py` reads `config["preprocessing"]`; when `crop_strategy == "CenterCrop"`, it constructs the exact same `Resize(256, BILINEAR) → CenterCrop(224)` pipeline, while remaining 100% backward compatible with E0 (`Resize((224, 224))`). Verified by `ai-service/tests` (`8 passed`).

### C. Cross-Class Duplicate Conflict Quarantine
- Implemented in `ml/experiments/e1/prepare_e1.py`:
  - Computes SHA-256 for all raw original images (`3,510` Cotton, `4,778` Groundnut).
  - Any SHA-256 hash appearing under **more than one** `unified_class` has **all** of its copies quarantined (neither copy is retained in `train`, `val`, or `test`).
  - Same-class exact duplicates are deterministically deduplicated to 1 canonical copy (`same_class_duplicates_excluded.csv`).
  - Near-duplicate groups (`dHash <= 5`) are kept intact within a single split (`0` cross-split leaks).
  - Audit logs saved to:
    - `ml/experiments/e1/data/quarantined_conflicts.csv`
    - `ml/experiments/e1/data/quarantined_conflicts.json`
    - `ml/experiments/e1/data/e1_dataset_summary.json`

### D. Online Training-Only Augmentation (No Static `_aug1.jpg`)
- `static_augmented_files = 0` for both Cotton and Groundnut (`metadata.csv` asserts `is_augmented == False` for all rows).
- Training-only transforms (`get_e1_train_transform()`): `RandomHorizontalFlip(p=0.5)` + `ReflectRotate(max_degrees=10.0)` using `TF.pad(..., padding_mode="reflect")` + `TF.rotate(..., interpolation=InterpolationMode.BILINEAR)` + `TF.center_crop()` to eliminate black triangular corner artifacts.
- Validation and test transforms (`get_e1_eval_transform()`) apply **zero** augmentation.

---

## 3. Files Created / Modified
- **Modified:** `ml/inference/predictor.py` (EXIF orientation + config-driven `Resize(256) → CenterCrop(224)` support; E0 backward compatible).
- **Created:**
  - `ml/experiments/e1/transforms.py`
  - `ml/experiments/e1/prepare_e1.py`
  - `ml/experiments/e1/train_e1.py`
  - `ml/experiments/e1/evaluate_e1.py`
  - `ml/experiments/e1/data/*` (manifests, split metadata, quarantine logs)
  - `ml/experiments/e1/outputs/{cotton,groundnut}/*` (checkpoints, configs, histories, confusion matrices, training curves, evaluation JSONs)

---

## 4. Exact Commands to Reproduce E1
From `C:\Users\Lenovo\smart-crop-health`:

```powershell
# 1. Prepare E1 datasets & conflict quarantine
ml\.venv\Scripts\python.exe ml\experiments\e1\prepare_e1.py

# 2. Train Cotton and Groundnut E1 EfficientNet-B0 models (seed=42)
ml\.venv\Scripts\python.exe ml\experiments\e1\train_e1.py --crops cotton groundnut

# 3. Evaluate on untouched E1 test splits & fit validation-only temperature scaling
ml\.venv\Scripts\python.exe ml\experiments\e1\evaluate_e1.py

# 4. Verify E0 backward compatibility in ai-service
ai-service\venv\Scripts\python.exe -m pytest ai-service\tests -v
```
