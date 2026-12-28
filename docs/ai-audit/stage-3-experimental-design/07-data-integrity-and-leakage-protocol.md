# 07 — Data Integrity, Leakage Prevention & Artifact Preservation Protocol

**Design Status:** PROPOSAL ONLY — NOT EXECUTED

---

## 1. Ten Leakage Vectors & Required Controls

| # | Leakage Vector | Required Control in Stage 3 |
|---|---|---|
| 1 | **Source-level leakage** | Held-out collection never appears in `train`, `val`, LR tuning, or `T` calibration. |
| 2 | **Farm-level separation** | Unavailable in current publisher metadata — **disclose explicitly** as a limitation until Gujarat field metadata is collected. |
| 3 | **Collection-session separation** | Keep shooting runs/units together (`10361` runs, `SAR-CLD` camera days). |
| 4 | **Camera-day separation** | Preserve `SAR-CLD` whole-day splits (already enforced in `split_v1`). |
| 5 | **Near-duplicate leakage** | Retain quarantine exclusions (902 near-dup/buffer, 173 series-gap, 68 label-conflict, 2 exact-dup). |
| 6 | **Preprocessing leakage** | Use deterministic `x3_pre_1` with verified fingerprint (`27c63636b5a74490...`). Fit any normalization stats (e.g., E2d) strictly on `train` only. |
| 7 | **Augmentation leakage** | Apply augmentations strictly on-the-fly inside `train` only; zero augmented copies in `val`/`dev_test`. |
| 8 | **Validation-based selection leakage** | If selecting `best_val_loss.pt`, keep `dev_test` completely blind to checkpoint choice; also always record `last.pt`. |
| 9 | **Test-set repeated inspection** | **Locked test manifests remain completely untouched throughout Stage 3.** |
| 10 | **Metadata leakage** | Strip filenames, EXIF dates, and source IDs from all model inputs. |

---

## 2. Split Taxonomy (Strict Isolation)
- **`train`** (`split_v1`): model weight updates only.
- **`val`** (`split_v1`): epoch monitoring, temperature scaling `T`, early stopping comparisons.
- **`dev_test`** (`D1`/`D2` folds): cross-source hypothesis testing & ablation comparison (4 classes only).
- **`locked_test`** (`ml/experiments/v3_shared_x3/data/locked_test_manifest.csv`): **UNOPENED — forbidden in Stage 3.**
- **External field data** (Gujarat farmer photos): **NOT YET AVAILABLE** — required before conclusively claiming real-world generalization.

---

## 3. Artifact Preservation & Provenance Schema
- **Frozen (never overwrite):** Stage 1 (`D:\SmartCropHealth_X3_Runs\stage1\`), Stage 2 (`stage2\`), `ml/models/` (V1), `ml/v3_candidate/` (X0–X2), `ml/experiments/e1..e10/`, locked X3 manifests, `ai-service/`.
- **New isolated Stage 3 storage:** `D:\SmartCropHealth_X3_Runs\stage3\<exp_id>\<exp_id>_<fold>_seed<seed>\`
- **Naming convention:** `S3-<workstream>_<variant>_<fold>_seed<seed>` (e.g., `S3-E5a_last3_D1_seed42`).
- **Mandatory `metrics.json` provenance fields:** `experiment_id`, `hypothesis`, `dataset_version`, `dataset_sources`, `split_manifest_sha256`, `architecture`, `init_weights_sha256`, `config_sha256`, `seed`, `hyperparams`, `metrics`, `checkpoint_sha256`, `software_versions`, `hardware_snapshot`, `locked_test_touched: false`.
