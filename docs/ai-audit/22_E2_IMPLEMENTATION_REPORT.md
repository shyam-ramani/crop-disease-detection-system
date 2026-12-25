# 22 — Experiment E2 Implementation Report

## 1. Scope & Isolation
Experiment **E2 (Stronger Medically Reasonable Online Augmentation)** was implemented and executed in complete isolation under `ml/experiments/e2/`, reusing the exact **E1** dataset manifests (`ml/experiments/e1/data/{cotton,groundnut}/metadata.csv`) without modifying raw datasets, baseline `E0` checkpoints, `E1` checkpoints, Member 2's modules, or frontend/backend code.

- **Executed:** Experiment **E2** (`Cotton` and `Groundnut`, `EfficientNet-B0`, `seed=42`).
- **Not Executed:** Experiments **E3, E4, E5, E6**.

---

## 2. Manifest & Safety Verification
- **Cotton Manifest:** `ml/experiments/e1/data/cotton/metadata.csv` (`3,251` rows; `2,275` train / `490` val / `486` test; SHA-256 `bd5ce019a952b7c9...`; `0` split overlap; `0` static augmented rows).
- **Groundnut Manifest:** `ml/experiments/e1/data/groundnut/metadata.csv` (`4,753` rows; `3,326` train / `712` val / `715` test; SHA-256 `b7f650084267fd1b...`; `0` split overlap; `0` static augmented rows).

---

## 3. Transformation Configuration (Only Experimental Difference vs. E1)

1. **Image Loading & Orientation:** `load_rgb_exif()` (`ImageOps.exif_transpose(im).convert("RGB")`, applied once).
2. **Training-Only Online Augmentation (`get_e2_train_transform()`):**
   1. `RandomResizedCrop(size=224, scale=(0.75, 1.0), ratio=(0.85, 1.15), interpolation=BILINEAR)`
   2. `ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10, hue=0.015)`
   3. `RandomHorizontalFlip(p=0.5)`
   4. `ReflectRotate(max_degrees=10.0, padding_mode='reflect', interpolation='BILINEAR')`
   5. `ToTensor()` + ImageNet normalization (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`)
3. **Validation & Test (`get_e2_eval_transform()`):** Unaugmented `Resize(256, BILINEAR) → CenterCrop(224) → ToTensor() → ImageNet Normalize`.

---

## 4. Training Configuration & Hardware
- **GPU:** `NVIDIA GeForce GTX 1650` (`torch 2.6.0+cu124`)
- **Architecture:** `EfficientNet-B0` (`IMAGENET1K_V1`)
- **Schedule:** Stage 1 (`4` epochs frozen backbone, `AdamW lr=1e-3`) → Stage 2 (`12` epochs `features[5:] + classifier`, `AdamW lr=2e-4`, `CosineAnnealingLR`, early stopping `patience=4` on `val_macro_f1`).
- **Dataloader:** `batch_size=32`, `num_workers=2`, `seed=42` (deterministic cuDNN + seeded worker init).
- **Duration:** Cotton = **`375.94s`** (`6m 30s`, early stopped at epoch `14`, best epoch `10`); Groundnut = **`3,050.4s`** (`51m 9s`, ran all `16` epochs, best epoch `13`).

---

## 5. Exact Files Created
- `ml/experiments/e2/__init__.py`
- `ml/experiments/e2/transforms.py`
- `ml/experiments/e2/train_e2.py`
- `ml/experiments/e2/evaluate_e2.py`
- `ml/experiments/e2/outputs/cotton/{cotton_efficientnet_b0_e2_best.pt, config.json, history.csv, evaluation.json, confusion_matrix.png, training_curves.png}`
- `ml/experiments/e2/outputs/groundnut/{groundnut_efficientnet_b0_e2_best.pt, config.json, history.csv, evaluation.json, confusion_matrix.png, training_curves.png}`
- `ml/experiments/e2/outputs/e2_evaluation_summary.json`

---

## 6. Reproduction Commands
```powershell
ml\.venv\Scripts\python.exe ml\experiments\e2\train_e2.py --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e2\evaluate_e2.py
```
