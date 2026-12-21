# 15 — Controlled Model Improvement Experiment Plan

> **Guiding Rule:** Change **one controlled factor at a time** against a fixed baseline. **Never** select a model using validation accuracy alone. Every model must be evaluated on **both** the internal untouched test set **and** the independent external `field_test/` set (see `16_REAL_WORLD_VALIDATION_PLAN.md`).

---

## 1. Evidence-Based Evaluation of 15 Candidate Techniques

| # | Technique | Recommend Now? | Justification Linked to Failure Analysis |
| ---: | --- | :---: | --- |
| 1 | **Online Data Augmentation** | **Yes (P0)** | Eliminates memorizing static `_aug1.jpg` copies & black rotation corners (`train_loss=0.006` on Groundnut). |
| 2 | **RandomResizedCrop** | **Yes (P0)** | Forces scale/translation invariance and breaks background/edge shortcuts. Use conservative scale `(0.75, 1.0)` so small lesions stay inside the crop. |
| 3 | **ColorJitter** | **Yes (P0)** | Addresses smartphone lighting, shadow, and white-balance shifts. Keep `hue` small (`<= 0.02`) to avoid turning healthy leaves yellow (chlorosis). |
| 4 | **RandAugment** | **Test (P2)** | Strong regularizer, but aggressive transforms (shear/solarize/posterize) can distort fungal symptoms. Test only as an ablation (`N=2, M=5`). |
| 5 | **MixUp** | **No (defer)** | Blending two leaf diseases creates biologically ambiguous hybrids (e.g., `0.5 healthy + 0.5 early_leaf_spot`). |
| 6 | **CutMix** | **Test carefully (P3)** | May help background invariance, but risks pasting a healthy patch over the sole disease lesion (label corruption). |
| 7 | **Label Smoothing (`0.05`)** | **Yes (P1)** | Directly mitigates upstream Mendeley label noise and softmax overconfidence (Szegedy et al., 2016; Müller et al., 2019). |
| 8 | **Class-Weighted Loss** *(current)* | **Keep baseline** | Current inverse-sqrt weights stabilize minority classes (`rosette_virus`, `leaf_variegation`). |
| 9 | **Focal Loss (`γ = 2`)** | **Test (P2)** | Directly targets hard examples like Groundnut `early_leaf_spot ↔ healthy` (`29/51` errors). |
| 10 | **Transfer Learning (ImageNet-1K)** *(current)* | **Keep** | Essential for `3k–5k` images/crop. |
| 11 | **Fine-Tuning Strategy (Gradual Unfreeze / Discriminative LR)** | **Test (P1)** | Current Stage 2 unfreezes `features[5:]` at uniform `2e-4`. Lower backbone LR (`5e-5`) + higher head LR (`2e-4`) may reduce overfitting. |
| 12 | **EfficientNet-B0 vs MobileNetV3-Large** | **Benchmark (P3)** | EfficientNet-B0 already achieves `~22–26 ms` CPU (`15.6 MB`). Benchmark MobileNetV3 only if targeting on-device Android/mobile deployment. |
| 13 | **Test-Time Augmentation (TTA)** | **Test (P2)** | 5-crop or flip TTA can reduce borderline `early_leaf_spot ↔ healthy` errors at `2–5×` latency cost (evaluate trade-off). |
| 14 | **Confidence Calibration (Temperature Scaling)** | **Keep & Re-fit (Every Exp)** | Must re-fit `T` strictly on `val/` after **every** model change (Guo et al., 2017). |
| 15 | **Out-of-Distribution Detection (Energy + Mahalanobis)** | **Yes (P0 — separate track)** | Softmax threshold alone fails on unknown diseases/crops. Add Energy score (Liu et al., 2020) and feature-space Mahalanobis distance (Lee et al., 2018). |

---

## 2. Controlled Experiment Matrix (Baseline vs. Improved)

All runs use: fixed `seed ∈ {42, 100, 2024}` (mean ± std), **mixed precision (`AMP`)**, logged to **MLflow** (or structured JSON/CSV).

| Exp ID | Hypothesis | Dataset | Exact Changes vs. Baseline (`E0`) | Compute Est. | Key Success Metrics | Potential Drawback |
| --- | --- | --- | --- | --- | --- | --- |
| **E0** | Reproducible reference baseline | Current processed `cotton` / `groundnut` | None (existing `efficientnet_b0` checkpoints) | 0 min (eval only) | Internal & External Macro F1, Balanced Acc, ECE, NLL, Latency | Known overfitting & EXIF bug |
| **E1** *(FIRST)* | Removing preprocessing bugs, black rotation corners, and cross-class duplicate conflicts improves real-world consistency and calibration | Cleaned Cotton & Groundnut originals (**quarantine ALL copies** of conflicting cross-class hashes; `0` static `_aug1.jpg`) | Fix `ImageOps.exif_transpose()` in training; unify `Resize(256) → CenterCrop(224)` with `BILINEAR` in both train & infer; use **online** flip + mild `±10°` affine (reflect pad, no black corners) | ~15–25 min / crop (single GPU) | External `field_test/` Macro F1, Groundnut `early_leaf_spot` recall, Cotton `verticillium_wilt` precision, ECE | Slight drop in inflated internal acc if hard duplicates removed |
| **E2** | Stronger photometric/spatial online augmentation reduces Groundnut memorization (`train_loss=0.006` vs `val_loss=0.166`) and narrows lab-to-field gap | Same cleaned sets as `E1` | Add `RandomResizedCrop(224, scale=(0.75, 1.0))` + `ColorJitter(brightness=0.2, contrast=0.2, saturation=0.15, hue=0.02)` + random slight blur (`p=0.15`) | ~20–30 min / crop | Val-loss gap reduction, External `field_test/` Macro F1 & Balanced Acc | Excessive jitter could mask subtle chlorosis |
| **E3** | Label smoothing + discriminative LR improve calibration and tolerate upstream label noise | Same as `E1` | Best of `E2` + `CrossEntropyLoss(label_smoothing=0.05)` + Stage 2 LR (`backbone=5e-5`, `head=2e-4`) | ~20–30 min / crop | Val/Test NLL & ECE, Macro F1, `early_leaf_spot` F1 | Slightly softer logits (requires re-fitting `T`) |
| **E4** | Focal Loss reduces `early_leaf_spot ↔ healthy` and `rust` false negatives | Same as `E1` | Best of `E3` replacing CE with `FocalLoss(gamma=2.0, alpha=class_weights)` | ~20–30 min / crop | Per-class Recall (`early_leaf_spot`, `rust`, `bacterial_blight`), Balanced Acc | Can degrade calibration; may over-focus on mislabeled samples |
| **E5** | Post-hoc OOD scoring (Energy + Mahalanobis) separates unsupported crops / non-leaf / unknown images far better than MSP softmax | Val ID + OOD benchmark (PlantDoc other crops + COCO/ImageNet non-leaf) | Extract penultimate embeddings from best checkpoint (`E3`/`E4`); compare MSP vs Energy (Liu 2020) vs Mahalanobis (Lee 2018) | ~5 min (no retrain) | **AUROC**, **FPR@95%TPR**, ID retention rate | Requires storing per-class mean & covariance matrix (~few MB) |
| **E6** | Lightweight 2-pass TTA (original + horizontal flip) improves borderline field stability | Same test sets | Average temperature-scaled logits over `[orig, hflip]` at inference | 0 min train; 2× infer | External Macro F1, latency (ms/img) | Doubles CPU inference (~45–50 ms/img) |

---

## 3. Mandatory Evaluation Metrics & Model Selection Policy

**Never select a checkpoint solely by validation accuracy.** Record for every experiment:
1. **Macro F1** (primary metric — weights minority classes equally)
2. **Balanced Accuracy** (mean per-class recall)
3. **Per-Class Precision & Recall** (specifically monitor disease false negatives: `early_leaf_spot → healthy`, `bacterial_blight → healthy`, `rust → healthy`)
4. **Confusion Matrix** (row-normalized)
5. **Calibration Error:** **ECE** (10-bin) and **NLL** before & after temperature scaling
6. **Inference Latency** (p50 & p95 ms/img on CPU)
7. **Independent External Field-Test Macro F1** (gating criterion for promotion)
8. **OOD Detection:** **AUROC** and **FPR@95%TPR** (for Experiment E5+)

## 4. Which Experiment Should Be Performed FIRST?

**Start with Experiment `E1` (Clean Preprocessing + Conflict Quarantine + Online Baseline Augmentation).**
- **Why:** Running `E2`–`E4` on top of known bugs (missing `exif_transpose`, black rotation corners, silently mislabeled cross-class duplicate conflicts, and squashed resize mismatch) contaminates every downstream comparison. `E1` establishes a scientifically clean, trustworthy baseline in under 30 minutes of GPU time, and directly eliminates the verified code-level discrepancies found in Task 1.
