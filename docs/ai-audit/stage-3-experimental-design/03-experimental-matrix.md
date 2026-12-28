# 03 — Stage 3 Experimental Matrix (Design Only)

**Note:** No experiment below is authorized for execution. Priorities reflect **information gain per GTX 1650 compute hour** on the smallest set of experiments capable of separating H1–H5.

| Experiment ID | Hypothesis | Independent Variable | Controlled Variables | Dataset / Split | Key Metrics | Priority |
|---|---|---|---|---|---|---|
| **S3-E5a** | **H5** | Fine-tune strategy: **Frozen backbone (head-only, Ep 3–12)** vs **last-3-blocks unfreeze** vs **`ft_lr=5e-5`** (also save `best_val_loss.pt`) | `efficientnet_b0`, `x3_pre_1`, light aug, `bs=16`, FP32, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | `bacterial_blight` recall & FN, crop-sliced macro F1, `val_loss`, NLL/ECE, cross-source gap | **P0** |
| **S3-E1a** | **H1, H4** | **Source-balanced sampling** (`1/√n_c · 1/√n_{c,s}`) vs uniform epoch sampling | `efficientnet_b0`, `x3_pre_1`, light aug, `bs=16`, FP32, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | Per-source macro F1, `bacterial_blight` recall (both directions), worst-source recall | **P0** |
| **S3-E2a** | **H1, H2** | **Strong natural domain augmentation** (RRC 50–100%, flips, ±30° rot, brightness/contrast ±30%, sat ±25%, hue ±3%, light blur 20%) | `efficientnet_b0`, `x3_pre_1`, `bs=16`, FP32, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | Cross-source `bacterial_blight` recall, `D1`/`D2` combined mean recall vs `0.3701` bar, cross-crop error rate | **P0** |
| **S3-E2b** | **H2** | **Background-only diagnostic** (masked foreground leaf → zero/mean fill) | Same `efficientnet_b0` head/ft recipe, seeds `{42,43}` | `D1`, `D2` *(diagnostic only — never production)* | Source-predictability accuracy, `bacterial_blight` accuracy above chance | **P0** |
| **S3-E2c** | **H2, H3** | **Foreground-only classification** (leaf segmentation mask; requires validated mask quality check first) | Same `efficientnet_b0` recipe, seeds `{42,43}` | `D1`, `D2` (`split_v1`) | `bacterial_blight` recall delta vs `X3-A`, false-negative rate | **P1** |
| **S3-E2d** | **H1** | **Color & illumination normalization** (e.g., per-image gray-world / CLAHE / luminance norm) | Same `efficientnet_b0` recipe, seeds `{42,43}` | `D1`, `D2` (`split_v1`) | Per-source F1 gap, `bacterial_blight` recall | **P1** |
| **S3-E2e** | **H1** | **Controlled background perturbation** (eval-only synthetic backdrop swap on `val`/`dev_test`) | Frozen Stage 2 `X3-A` checkpoints | `D1`, `D2` `dev_test` *(no retrain)* | Prediction flip rate, confidence drop, consistency | **P1** |
| **S3-E3a** | **H1, H3** | **Acquisition-condition perturbation suite** (brightness, shadow, blur, JPEG q50–95, resize) | Frozen Stage 2 `X3-A` & Stage 3 P0 winners | `D1`, `D2` `val`/`dev_test` *(no retrain)* | Flip rate by perturbation type, degradation curve | **P1** |
| **S3-E4a** | **H3, H4** | **Blind expert review protocol** (sample `Ripon` vs `SAR-CLD` `bacterial_blight` + `groundnut` `early_leaf_spot ↔ healthy`) | No training; protocol only | Stratified sample of `train`/`val` *(no locked test)* | Inter-rater agreement, publisher-label error rate | **P0** *(data)* |
| **S3-E1b** | **H1, H4** | **Mixed-source source-id classifier diagnostic** (predict `source` from penultimate embeddings of `X3-A`) | Frozen Stage 2 `X3-A` checkpoints *(no retrain)* | `D1`, `D2` `train`/`val` | Linear-probe source AUROC & accuracy (measures shortcut strength) | **P0** |
| **S3-E2f** | **H1** | **Resolution/compression normalization ablation** (JPEG q75/q85/q92, pre-resize interpolation) | Same `efficientnet_b0` recipe, seed `42` | `D1`, `D2` (`split_v1`) | Per-source F1 delta | **P2** |
| **S3-E5b** | **H5** | **Label smoothing (`0.05`) + class-weighted CE** *(justified only if E5a/E1a/E2a show positive direction)* | Same `efficientnet_b0` recipe, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | `bacterial_blight` FN rate, calibrated NLL/ECE | **P2** |

### Smallest High-Information P0 Set (Recommended First Wave)
1. **Non-training diagnostics first (fast, ~15 min total):** `S3-E1b` (source-id linear probe on frozen Stage 2 embeddings) + `S3-E4a` (blind expert-review package).
2. **Minimum training ablations on `D1` & `D2` (3 seeds each):** `S3-E5a` (freeze/lower-LR + `best_val_loss`), `S3-E1a` (source-balanced sampling), `S3-E2a` (strong natural augmentation), and `S3-E2b` (background-only diagnostic, 2 seeds).
