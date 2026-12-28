# 10 — Stage 3 Approval & Scientific Decision Document

**Project:** Smart Crop Health  
**Date:** 2026-12-28  
**Current Stage:** Stage 2 **COMPLETE** → Stage 3 **DESIGN ONLY**

---

## 1. Why Stage 3 Is Needed
Stage 1 and Stage 2 proved that the current baseline **`X3-A` (`efficientnet_b0`)** fails systematically to generalize **`cotton/bacterial_blight`** across independent collections (**`D1`: `0.66% ± 0.76%` recall; `D2`: `0.00% ± 0.00%` recall** across seeds `42, 43, 44`), despite strong familiar-source accuracy (`E3-A`: `97.13%` macro F1 on `n=486` single-crop test). All 10 baseline runs (`Stage 1 + Stage 2`) also hit their best `val_loss` at **Ep 2–4** before overfitting to `99.2%–99.8%` training accuracy.

Stage 3 intends to **establish the causal reason** for this cross-source collapse — *not* chase higher familiar-source accuracy.

---

## 2. Essential First Wave (Minimum Recommended Set)
1. **Diagnostics (no retraining):** `S3-E1b` (linear source-id probe on frozen Stage 2 embeddings) + `S3-E4a` (blind expert-review package).
2. **Core P0 training ablations (`D1`, `D2`, `efficientnet_b0`, FP32, `bs=16`):**
   - `S3-E5a` (frozen / last-3-blocks / `ft_lr=5e-5` + save `best_val_loss.pt`)
   - `S3-E1a` (source-balanced sampling `1/√n_c · 1/√n_{c,s}`)
   - `S3-E2a` (strong natural domain augmentation)
   - `S3-E2b` (background-only diagnostic, 2 seeds, *requires validated leaf masks*)

---

## 3. Experimental Decision Framework (Possible Outcomes)

| Outcome | Triggering Evidence | Recommended Next Action |
|---|---|---|
| **A — Source bias confirmed** | High `S3-E1b` source-id AUROC + substantial cross-source gap reduced by `S3-E1a` / `S3-E2a` / `S3-E2d` | Adopt source-invariant training & color/augmentation pipeline; add clean multi-source data. |
| **B — Background shortcut supported** | `S3-E2b` background-only achieves well above chance + `S3-E2c` foreground improves recall | Investigate validated leaf-ROI cropping/segmentation and diverse field-background data collection. |
| **C — Disease appearance shift** | Low background signal, foreground features fail across sources, expert review (`S3-E4a`) confirms phenotype or label differences | Prioritize diverse multi-region, multi-stage field data collection with expert annotation. |
| **D — No single dominant explanation** | Multiple hypotheses show partial/mixed effects | Run a narrow, targeted follow-up combining only individually validated effects. |
| **E — Insufficient evidence** | Mask quality fails, expert review reveals unusable labels, or sample counts prove too small | Pause model training and collect verified independent field photos first. |

---

## 4. Final Scientific Review (12 Required Questions)

1. **Strongest evidence of source bias:** `cotton/bacterial_blight` gets `0.66%` (`D1`) and `0.00%` (`D2`) recall across 3 seeds, and mispredictions go overwhelmingly to *training-source-only* classes (`fusarium_wilt` in `D1`, SAR-CLD-only classes in `D2`).
2. **Conclusions supported by actual experiments:** (a) Baseline collapse on `cotton/bacterial_blight` is systematic, not seed noise; (b) `val_loss` degrades monotonically after Ep 2–4 across all 10 Stage 1/2 runs; (c) `efficientnet_b0` outperforms `resnet18` on `full` `val` F1, `val` loss, `D2` F1, and checkpoint size.
3. **Conclusions that remain hypotheses:** Whether background shortcuts, lighting/color shift, symptom distribution shift, or label inconsistency is the *primary* cause.
4. **Why EfficientNet-B0 fails across sources despite good in-distribution scores:** High-capacity fine-tuning (`lr=2e-4`, 9 epochs, light aug) rapidly memorizes camera/lighting/background signatures correlated with single-source classes (12/16 classes are single-source).
5. **Smallest useful Stage 3 experiment set:** `S3-E1b` + `S3-E4a` diagnostics, followed by `S3-E5a` (freeze/lower-LR), `S3-E1a` (source-balanced), and `S3-E2a` (strong aug) on `D1`/`D2`.
6. **Highest expected information gain:** **`S3-E5a` + `S3-E1b`** — cheapest way to test whether representation collapse (H5) and encoded source identity (H1) drive the failure.
7. **Missing data:** Gujarat field photos (`0`), expert-verified labels (`0`), unseen tests for `8/16` classes, `val` photos for `4/16` classes, and a 3rd independent cotton collection for mixed-source holdout testing.
8. **What could invalidate the evaluation:** Unverified/mislabeled `bacterial_blight` images, leaky leaf masks in `E2b`/`E2c`, or accidental access to `locked_test_manifest.csv`.
9. **How locked-test leakage is prevented:** Stage 3 scripts read only `train`/`val` from `cleaned_manifest.csv`; every `metrics.json` records `locked_test_touched: false`; locked CSV hashes stay verified.
10. **What would justify rejecting the current modeling approach:** If *all* P0 ablations (`E5a`, `E1a`, `E2a`) fail to lift cross-source `bacterial_blight` recall meaningfully above `~0–6%` despite verified labels.
11. **What would justify collecting additional real-world images:** **Already justified** — zero Gujarat field photos and 8 classes with zero unseen tests prevent claiming real-world generalization under any model.
12. **Evidence required before any production consideration:** Resolved dataset licences + ImageNet commercial-use decision, expert-verified Gujarat field validation set, proven unknown-disease & wrong-crop rejection, calibrated probabilities (NLL/ECE), `x3_pre_1` service parity, and formal approval governance.

---

## 5. Missing Prerequisites Before Execution
- Explicit Project Lead authorization for Wave 0 / Wave 1.
- Free system RAM ≥ **1.50 GB** and sleep disabled for long sequential runs.
- Leaf segmentation mask generator & manual QC (required *only* before `S3-E2b`/`S3-E2c`).
- Agricultural expert availability (required for `S3-E4a`).

---

## Final Approval Gate

**Status: `DESIGN COMPLETE — RECOMMENDED FOR HUMAN APPROVAL`**

*(Execution is NOT authorized. No training, scripts, evaluations, or production changes have been performed.)*
