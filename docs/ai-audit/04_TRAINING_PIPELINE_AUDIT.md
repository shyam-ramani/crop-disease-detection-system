# 04 — Training Pipeline Audit

> **Status:** Verified directly from `ml/training/train_baseline.py`, `ml/training/dataset.py`, `ml/datasets/reports/preprocessing-report.md`, and `ml/evaluation/*_history.csv`.

## 1. Does Real Training Code Exist?

**Yes.** Complete, reproducible PyTorch training code exists in:
- `ml/training/dataset.py` — Loads verified `ml/datasets/processed/{crop}/metadata.csv`, enforces zero augmented images in `val`/`test` via `AssertionError`.
- `ml/training/train_baseline.py` — Two-stage transfer learning trainer supporting `resnet18` and `efficientnet_b0`.
- `ml/datasets/audit_scripts/prepare_cotton_groundnut.py` — Preprocessing, deduplication, splitting, and offline training augmentation.

## 2. Verified Training Hyperparameters (Both Models)

| Parameter | Cotton (`efficientnet_b0`) | Groundnut (`efficientnet_b0`) |
| --- | --- | --- |
| Architecture | `torchvision.models.efficientnet_b0` | `torchvision.models.efficientnet_b0` |
| Pretrained Weights | `EfficientNet_B0_Weights.IMAGENET1K_V1` | `EfficientNet_B0_Weights.IMAGENET1K_V1` |
| Transfer Learning | Yes — 2-stage fine-tuning | Yes — 2-stage fine-tuning |
| Stage 1 (Head Only) | `4` epochs, frozen backbone, only `classifier` trainable, `AdamW(lr=1e-3, weight_decay=1e-4)` | Same |
| Stage 2 (Fine-Tune) | Up to `12` epochs, `features[5:]` + `classifier` trainable, `AdamW(lr=2e-4, weight_decay=1e-4)`, `CosineAnnealingLR(T_max=12)` | Same |
| Early Stopping Patience | `4` epochs (on `val_macro_f1`) | `4` epochs (on `val_macro_f1`) |
| Actual Epochs Run | `13` (stopped after epoch 13; best epoch = **`9`**) | `16` (completed all 16; best epoch = **`16`**) |
| Batch Size | `32` | `32` |
| Loss Function | `nn.CrossEntropyLoss` with inverse-sqrt normalized class weights | Same |
| Class Weights | `[1.2765, 0.7962, 0.808, 0.9424, 0.8148, 1.003, 1.1171, 0.6986, 1.5602, 0.9831]` | `[0.9323, 0.6646, 0.5056, 0.7537, 0.9522, 1.0911, 2.0368, 1.0637]` |
| Random Seed | `42` (`cudnn.deterministic = True`, `benchmark = False`) | `42` |
| Input Dimensions | `224 × 224` RGB (`Image.Resampling.LANCZOS`, JPEG q=95) | Same |
| Normalization | `[0, 1]` + ImageNet mean `[0.485, 0.456, 0.406]`, std `[0.229, 0.224, 0.225]` | Same |
| Data Augmentation | **Offline only (1× copy per train image):** random horizontal flip (`p=0.5`), `±12°` rotation, `±8%` brightness/contrast. **No online augmentation** during epochs! | Same |
| Train / Val / Test Split | `4,592` (`2,296` orig + `2,296` aug) / `493` / `492` | `6,656` (`3,328` orig + `3,328` aug) / `713` / `712` |
| Checkpoint Selection | Best `val_macro_f1` | Best `val_macro_f1` |
| Training Device | `cuda` (exact GPU model: **UNKNOWN**) | `cuda` (exact GPU model: **UNKNOWN**) |
| Training Duration | **UNKNOWN** (not logged to disk) | **UNKNOWN** (not logged to disk) |

## 3. Training Dynamics Observed from History CSVs

- **Cotton (`cotton_efficientnet_b0_history.csv`):**
  - Epoch 1 (S1): `train_loss=1.0416`, `val_acc=0.8438`, `val_macro_f1=0.8378`
  - Epoch 4 (S1 end): `train_loss=0.3340`, `val_acc=0.9067`, `val_macro_f1=0.9076`
  - Epoch 9 (S2 best): `train_loss=0.0123`, `train_acc=0.9976`, `val_loss=0.0375`, `val_acc=0.9919`, `val_macro_f1=0.9909`
  - Epoch 10–13: `train_acc` reaches `0.9993` (`train_loss=0.0061`) while `val_loss` rises from `0.0315` → `0.0505` → `0.0488` (**mild overfitting**).
- **Groundnut (`groundnut_efficientnet_b0_history.csv`):**
  - Epoch 1 (S1): `train_loss=1.1554`, `val_acc=0.7461`, `val_macro_f1=0.7502`
  - Epoch 4 (S1 end): `train_loss=0.5874`, `val_acc=0.8135`, `val_macro_f1=0.8282`
  - Epoch 16 (S2 best): `train_loss=0.0060`, `train_acc=0.9986`, `val_loss=0.1658`, `val_acc=0.9509`, `val_macro_f1=0.9611`
  - Large gap between `train_loss` (`0.0060`) and `val_loss` (`0.1658`) indicates **significant memorization** of the training set, consistent with lack of online augmentation, dropout, MixUp/CutMix, or label smoothing.

## 4. Pipeline Weaknesses

1. **No online augmentation:** Repeating the exact same static `_aug1.jpg` copy across 16 epochs lets the network memorize images (`train_acc = 99.86%`).
2. **Weak regularization:** No `RandomResizedCrop`, color jitter, RandAugment, MixUp/CutMix, label smoothing, or weight decay tuning beyond `1e-4`.
3. **No mixed precision (`AMP`):** Not using `torch.cuda.amp.autocast` slows training on GPUs.
4. **No experiment tracking / elapsed time logging:** `elapsed_sec` is only printed to stdout, not saved to `_config.json` or MLflow.
5. **Single seed (`42`):** No k-fold cross-validation or multi-seed variance estimates.
6. **Hardware metadata missing:** Exact GPU model, PyTorch/CUDA versions, and training duration are `UNKNOWN`.
