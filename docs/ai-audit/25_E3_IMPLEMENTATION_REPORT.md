# 25 — Experiment E3 Implementation Report

## 1. Scope & Isolation
Experiment **E3 (Training Optimization: Label Smoothing & Discriminative Learning Rates)** was implemented in isolation under `ml/experiments/e3/`, reusing the exact **E1** dataset manifests (`ml/experiments/e1/data/{cotton,groundnut}/metadata.csv`), preprocessing (`load_rgb_exif` + `Resize(256, BILINEAR) → CenterCrop(224)`), and online training-only augmentation (`RandomHorizontalFlip(p=0.5)` + `ReflectRotate(±10°)`).

- **Executed:**
  - **E3-A** (`label_smoothing = 0.05`, Stage 2 uniform LR `2e-4`) for Cotton & Groundnut.
  - **E3-B** (`label_smoothing = 0.0`, Stage 2 discriminative LRs: `features[5:] = 5e-5`, `classifier = 2e-4`) for Cotton & Groundnut.
- **Not Executed:**
  - **E3-C (Combined):** Per the E3 plan gating rule, E3-C was **not executed** because E3-B underperformed E1 on both Cotton (`-0.0042` Macro F1) and Groundnut (`-0.0119` Macro F1). Combining a regressing backbone LR with E3-A is not justified.
  - **E4, E5, E6:** Not executed.
- **Protection of Existing Artifacts:** `E0` (`ml/models/*`), `E1` (`ml/experiments/e1/outputs/*`), `E2` (`ml/experiments/e2/outputs/*`), raw/processed datasets, Member 2 modules, and frontend/backend code remain untouched. No checkpoint was promoted to production.

---

## 2. Pre-Training Verification Against E1
Verified before training:
- **Cotton manifest:** `ml/experiments/e1/data/cotton/metadata.csv` (`10` classes, `2,275` train / `490` val / `486` test, SHA-256 `bd5ce019a952b7c9...`).
- **Groundnut manifest:** `ml/experiments/e1/data/groundnut/metadata.csv` (`8` classes, `3,326` train / `712` val / `715` test, SHA-256 `b7f650084267fd1b...`).
- **Hyperparameters:** `EfficientNet-B0` (`IMAGENET1K_V1`), `seed=42`, `batch_size=32`, `num_workers=2`, `AdamW(weight_decay=1e-4)`, `Stage 1 = 4` epochs (`lr=1e-3`), `Stage 2 = 12` epochs (`CosineAnnealingLR`, early stopping `patience=4` on `val_macro_f1`).

---

## 3. Files Created
- `ml/experiments/e3/__init__.py`
- `ml/experiments/e3/train_e3.py`
- `ml/experiments/e3/evaluate_e3.py`
- `ml/experiments/e3/outputs/e3a_label_smoothing/{cotton,groundnut}/` (`*_e3a_best.pt`, `config.json`, `history.csv`, `evaluation.json`, `confusion_matrix.png`, `training_curves.png`) + `e3a_evaluation_summary.json`
- `ml/experiments/e3/outputs/e3b_discriminative_lr/{cotton,groundnut}/` (`*_e3b_best.pt`, `config.json`, `history.csv`, `evaluation.json`, `confusion_matrix.png`, `training_curves.png`) + `e3b_evaluation_summary.json`

---

## 4. Training Duration & GPU Info (`NVIDIA GeForce GTX 1650`, `torch 2.6.0+cu124`)

| Run | Best Epoch | Epochs Run | Elapsed Time | Checkpoint Path |
| --- | ---: | ---: | ---: | --- |
| **E3-A Cotton** | 10 | 14 *(early stop)* | `312.87s` (~5.2 min) | `ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt` |
| **E3-A Groundnut** | 15 | 16 | `2,803.62s` (~46.7 min) | `ml/experiments/e3/outputs/e3a_label_smoothing/groundnut/groundnut_efficientnet_b0_e3a_best.pt` |
| **E3-B Cotton** | 11 | 15 *(early stop)* | `336.31s` (~5.6 min) | `ml/experiments/e3/outputs/e3b_discriminative_lr/cotton/cotton_efficientnet_b0_e3b_best.pt` |
| **E3-B Groundnut** | 15 | 16 | `2,310.07s` (~38.5 min) | `ml/experiments/e3/outputs/e3b_discriminative_lr/groundnut/groundnut_efficientnet_b0_e3b_best.pt` |

---

## 5. Reproduction Commands
```powershell
# E3-A
ml\.venv\Scripts\python.exe ml\experiments\e3\train_e3.py --variant e3a --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e3\evaluate_e3.py --variant e3a

# E3-B
ml\.venv\Scripts\python.exe ml\experiments\e3\train_e3.py --variant e3b --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e3\evaluate_e3.py --variant e3b
```
