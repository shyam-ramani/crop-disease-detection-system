# 15 — Revised Stage 3 Experimental Matrix (Design Only — Post C1–C9 Closure)

**Date:** 2026-12-28  
**Supersedes (without deleting):** [03-experimental-matrix.md](03-experimental-matrix.md)  
**Execution status:** **NOT AUTHORIZED**

| Experiment ID | Hypothesis | Independent Variable *(single factor)* | Controlled Variables | Dataset / Split | Primary Independent Metrics *(no combined hide)* | Gate(s) | Priority |
|---|---|---|---|---|---|---|---|
| **`S3-E1b`** *(new model fit)* | **H1, H4** | Linear source-ID probe (`L2` logistic regression) fitted on **frozen** Stage 2 embeddings with **strict probe `train`/`val` split** | Frozen `X3-A` checkpoints; pre-fixed `C` (no `val` tuning) | `D1`, `D2` `train`/`val` *(no locked test)* | Held-out probe source AUROC & accuracy *(proves decodability, not causality)* | **G1** | **P0** |
| **`S3-E4a`** *(protocol)* | **H3, H4** | Blind external agricultural expert review | Stratified sample; no model labels shown | `Ripon`/`SAR-CLD` `bacterial_blight` + `groundnut` `early_leaf_spot ↔ healthy` | Inter-rater agreement, publisher-label error rate | **G1, G4** | **P0** *(data)* |
| **`S3-E5a`** | **H5** | Fine-tune depth/LR: `head-only` vs `last-3-blocks` vs `ft_lr=5e-5` (**save both `last.pt` & `best_val_loss.pt`**) | `efficientnet_b0`, `x3_pre_1`, light aug, `bs=16`, FP32, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) *(flag `D2 val` = cotton-only!)* | Separate `D1` & `D2` `bacterial_blight` recall/FN, cluster-bootstrap 95% CI, `val_loss`, NLL/ECE | **G1, G2** | **P0** |
| **`S3-E1a`** | **H1, H4** | Source-balanced sampling **with capped oversampling (`≤ 3×` rare-cell cap)** & logged duplicate-exposure counts | Same `efficientnet_b0` recipe, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` `bacterial_blight` recall, worst-source recall, rare-cell exposure log | **G1, G2** | **P0** |
| **`S3-E2a-geom`** | **H1, H2** | Geometry aug only (RRC 50–100%, flips, ±30° rot) | Same `efficientnet_b0` recipe, seeds `{42,43}` *(escalate to 3 if promising)* | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` `bacterial_blight` recall & crop-sliced F1 | **G1, G2** | **P0** |
| **`S3-E2a-photo`** | **H1** | Photometric aug only (brightness/contrast ±30%, sat ±25%, hue ±3%) | Same `efficientnet_b0` recipe, seeds `{42,43}` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` `bacterial_blight` recall & cross-source gap | **G1, G2** | **P0** |
| **`S3-E2a-blur`** | **H1** | Gaussian blur (20%) only | Same `efficientnet_b0` recipe, seeds `{42,43}` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` `bacterial_blight` recall | **G1, G2** | **P1** |
| **`S3-E2a-full`** | **H1, H2** | Combined augmentation package *(labeled as bundle test)* | Same `efficientnet_b0` recipe, seeds `{42,43,44}` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` `bacterial_blight` recall *(does not isolate single transform)* | **G2** | **P1** *(if screening preferred)* |
| **`S3-E2b`** | **H2** | Background-only diagnostic (**non-silhouette fill**: inpaint / global mean+noise) | QC'd masks (`≥ 50/source`), seeds `{42,43}` | `D1`, `D2` *(diagnostic only — NEVER production)* | Source predictability & blight accuracy above chance | **G1** | **P0** *(mask-gated)* |
| **`S3-E2c`** | **H2, H3** | Foreground-only classification | Same QC'd masks, seeds `{42,43}` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` blight recall delta vs `X3-A` | **G1, G2** | **P1** *(mask-gated)* |
| **`S3-E3a`** | **H1, H3** | Synthetic perturbation suite (eval-only: brightness, shadow, blur, JPEG, crop) | Frozen Stage 2 & P0 winners | `D1`, `D2` `val`/`dev_test` | Flip rate, confidence shift, degradation curve *(NOT real field proof)* | **G3** | **P1** |
| **`S3-E2d` / `E2f` / `E5b`** | **H1, H5** | Color norm / compression norm / LS+class weights | Same recipe, seed `42`–`43` | `D1`, `D2` (`split_v1`) | Separate `D1`/`D2` metrics + NLL/ECE | **G1, G2** | **P2** |

### Independent Non-Cascading Gates
- **G1 (Source-bias diagnosis):** `S3-E1b` + `S3-E2b` (mask-QC'd) + directional `E5a`/`E1a`/`E2a-*`.
- **G2 (Cross-source improvement):** Cluster-bootstrapped paired 95% CI excluding 0 on **both** `D1` & `D2` `cotton/bacterial_blight` independently + clears `t`-adjusted MDE (`D1 ≥ +0.071`, `D2 ≥ +0.092` at `n=3`) with no hidden regression.
- **G3 (Robustness improvement):** `S3-E3a` perturbation stability (reported strictly separately from G2).
- **G4 (Agricultural field validation):** Independent Gujarat field photos + external expert labels.
- **G5 (Production-readiness consideration):** G1–G4 + licences/ImageNet + OOD/wrong-crop rejection + calibration + `x3_pre_1` service compatibility + formal approval.
