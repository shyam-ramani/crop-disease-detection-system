# 21 — Experiment E2 Plan: Medically Reasonable Online Augmentation

> **Status:** **PLANNED — DO NOT EXECUTE TRAINING UNTIL REVIEWED.**
> **Baseline Reference:** Experiment **E1** (`ml/experiments/e1/outputs/*`).

---

## 1. Motivation from E1 Audit

1. **Overfitting remains high in E1:** Groundnut reached `train_loss=0.0201` (`train_f1=0.9968`) vs. `val_loss=0.2884` (`val_f1=0.9261`).
2. **Peripheral lesion cropping risk:** E1's deterministic `Resize(256) → CenterCrop(224)` can crop out early lesions near leaf margins on `1200×800` (`3:2`) Groundnut images (`early_leaf_spot ↔ healthy` accounted for `33/56` errors).
3. **Paired split requirement:** `20_E1_COMPARATIVE_ANALYSIS.md` showed E0 and E1 had non-identical test splits (`82` Cotton / `96` Groundnut overlap). **E2 MUST reuse the exact E1 split manifests** (`ml/experiments/e1/data/{crop}/metadata.csv`) so E1 vs. E2 is a 100% paired comparison on identical `train`, `val`, and `test` images.

---

## 2. Augmentation Technique Evaluation (Medically Reasonable Selection)

| Technique | Decision | Parameters | Medical / Symptom Justification |
| --- | :---: | --- | --- |
| **RandomResizedCrop** | **INCLUDE** | `size=224, scale=(0.75, 1.0), ratio=(0.85, 1.15), interpolation=BILINEAR` | Forces scale & spatial invariance across leaf framing without cropping out small early lesions (`scale >= 0.75`). |
| **Mild ColorJitter** | **INCLUDE** | `brightness=0.15, contrast=0.15, saturation=0.10, hue=0.015` | Simulates smartphone exposure/lighting shifts. **Hue capped at `0.015`** and saturation at `0.10` so healthy green leaves are not shifted toward yellow chlorosis (`nutrition_deficiency` / `curl_virus` / `leaf_reddening`). |
| **RandomHorizontalFlip** | **KEEP (from E1)** | `p=0.5` | Leaf left/right orientation does not alter pathology. |
| **ReflectRotate** | **KEEP (from E1)** | `max_degrees=10.0, padding_mode='reflect'` | Mild angle invariance without black corner artifacts. |
| **RandAugment** | **EXCLUDE in E2** | — | Standard `RandAugment` includes `Solarize`, `Posterize`, `Invert`, `Shear`, and strong `Color`/`Contrast` swings that distort fungal lesion color, necrotic borders, and chlorosis. Defer to a separate ablation only if needed. |

**Validation & Test Transforms:** Strictly unaugmented (`Resize(256, BILINEAR) → CenterCrop(224) → ToTensor → ImageNet Normalize`), identical to E1.

---

## 3. Experimental Protocol & Isolation

- **Experiment Directory:** `ml/experiments/e2/` (completely separate from `ml/models/`, `ml/datasets/processed/`, and `ml/experiments/e1/outputs/`).
- **Dataset & Splits:** Read-only reuse of `ml/experiments/e1/data/{crop}/metadata.csv` (`Cotton: 2,275 / 490 / 486`; `Groundnut: 3,326 / 712 / 715`).
- **Class Mapping:** Unchanged (`10` Cotton classes, `8` Groundnut classes).
- **Model & Training Hyperparameters (Controlled vs. E1):**
  - Architecture: `EfficientNet-B0` (`IMAGENET1K_V1`)
  - Seed: `42` (deterministic cuDNN)
  - Stage 1 (frozen backbone): `4` epochs, `AdamW(lr=1e-3, weight_decay=1e-4)`
  - Stage 2 (`features[5:]` + classifier): `12` epochs, `AdamW(lr=2e-4, weight_decay=1e-4)`, `CosineAnnealingLR`, early stopping `patience=4` on `val_macro_f1`
  - Loss: `CrossEntropyLoss` with E1 inverse-sqrt class weights
- **Evaluation Protocol (Identical to E1):**
  - Fit scalar temperature `T` strictly on `val/` logits.
  - Evaluate once on the untouched E1 `test/` split: Accuracy, Balanced Accuracy, Macro Precision/Recall/F1, per-class P/R/F1, confusion matrix, training/validation loss curves, NLL & 10-bin ECE (raw & calibrated).
  - Direct paired comparison against **E1** on the identical test set.

---

## 4. Planned Files (To Be Created Upon Approval)
- `ml/experiments/e2/transforms.py` (E2 train transform + shared E1 eval transform)
- `ml/experiments/e2/train_e2.py`
- `ml/experiments/e2/evaluate_e2.py`
- `ml/experiments/e2/outputs/{cotton,groundnut}/` (checkpoints, configs, histories, plots, `evaluation.json`)
