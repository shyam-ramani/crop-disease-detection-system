# 28 — Experiment E4 Implementation Report (Groundnut Focal Loss)

## 1. Scope & Isolation
Experiment **E4 (Focal Loss, `gamma=2.0`, `alpha=class_weights`)** was implemented and executed **for Groundnut only** under `ml/experiments/e4/`, reusing the exact **E1** Groundnut dataset manifest (`ml/experiments/e1/data/groundnut/metadata.csv`), preprocessing (`load_rgb_exif` + `Resize(256, BILINEAR) → CenterCrop(224)`), and online training-only augmentation (`RandomHorizontalFlip(p=0.5)` + `ReflectRotate(±10°)`).

- **Cotton:** Untouched (experimental reference remains **E3-A**).
- **Not Executed:** E5 and E6.
- **Protection of Existing Artifacts:** `E0`, `E1`, `E2`, and `E3` checkpoints, manifests, raw/processed datasets, Member 2 modules, and frontend/backend code remain untouched.

---

## 2. Focal Loss & Alpha Weighting Verification

- **Formula Implemented (`ml/experiments/e4/train_e4.py`):**
  ```python
  ce = F.cross_entropy(logits, targets, reduction="none")
  pt = torch.exp(-ce)
  alpha_t = self.alpha[targets]
  loss = (alpha_t * ((1.0 - pt) ** self.gamma) * ce).mean()
  ```
- **Gamma:** `2.0`
- **Alpha Normalization:** Exact E1 inverse-square-root class weights normalized to mean `1.0`:
  - `alternaria_leaf_spot`: `0.9336`
  - `early_leaf_spot`: `0.6644`
  - `healthy`: `0.5058`
  - `late_leaf_spot`: `0.7535`
  - `leaf_spot_combined`: `0.9520`
  - `nutrition_deficiency`: `1.0909`
  - `rosette_virus`: `2.0364`
  - `rust`: `1.0635`
- **Minority-Class Weighting Note:** Using inverse-sqrt weights (mean `1.0`, max `2.0364` on `rosette_virus`) rather than raw `1/N` avoids extreme gradient amplification on `rosette_virus` (`66` train images) when combined with `(1 - p_t)^2`.

---

## 3. Training Configuration & Duration
- **Manifest:** `ml/experiments/e1/data/groundnut/metadata.csv` (`3,326` train / `712` val / `715` test, SHA-256 `b7f650084267fd1b...`).
- **Model & Schedule:** `EfficientNet-B0` (`IMAGENET1K_V1`), `seed=42`, `batch_size=32`, `num_workers=2`, `AdamW(weight_decay=1e-4)`, `Stage 1 = 4` epochs (`lr=1e-3`), `Stage 2 = 12` epochs (`lr=2e-4`, `CosineAnnealingLR`, early stopping `patience=4`).
- **GPU:** `NVIDIA GeForce GTX 1650` (`torch 2.6.0+cu124`)
- **Best Epoch / Duration:** Epoch **`15`** (`best_val_macro_f1 = 0.9235`), `16` epochs run, elapsed **`2,899.77s`** (~48.3 min).

---

## 4. Files Created & Reproduction Commands
- `ml/experiments/e4/__init__.py`
- `ml/experiments/e4/train_e4.py`
- `ml/experiments/e4/evaluate_e4.py`
- `ml/experiments/e4/outputs/groundnut/{groundnut_efficientnet_b0_e4_best.pt, config.json, history.csv, evaluation.json, confusion_matrix.png, training_curves.png}`

```powershell
ml\.venv\Scripts\python.exe ml\experiments\e4\train_e4.py --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e4\evaluate_e4.py
```
