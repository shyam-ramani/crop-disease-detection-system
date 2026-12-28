# 02 — Research Hypotheses & Evidence Framework

**Central Research Question:**  
*Why does the Cotton Bacterial Blight classifier perform strongly on familiar-source splits (`E3-A`: 0.9077 recall, 0.9291 F1 on `n=65` in-distribution test) yet fail to generalize across independent dataset sources (`D1`: 0.66% ± 0.76% recall; `D2`: 0.00% ± 0.00% recall across 3 seeds)?*

---

## Hypothesis Register

| ID | Hypothesis | Supporting Evidence (Observed) | Alternative Explanations | How Stage 3 Tests It |
|---|---|---|---|---|
| **H1** | **Dataset source bias:** The model learns acquisition-source signatures (camera, compression, framing, color cast, resolution) instead of pathology. | `D1` sends unseen `SAR-CLD` `bacterial_blight` to `Ripon`-only `fusarium_wilt` (55–58%); `D2` sends `Ripon` `bacterial_blight` to `SAR-CLD`-only classes (93.6–97.6%). `Ripon` (700×700 PNG→JPEG) and `SAR-CLD` (800×800 JPG) differ systematically. | True biological/symptom difference between Bangladesh collections; annotation inconsistency. | **E1** (cross-source matrix + source-balanced sampling) and **E2** (color/illumination, resolution, compression normalization). |
| **H2** | **Background & camera shortcuts:** Non-leaf regions (soil, hands, lighting backdrop) carry strong spurious label correlations. | `leaf_variegation` (97 photos, 1 shooting unit) absorbs 65.5–81.1% of `leaf_hopper_jassids` on a different camera day (`full` `val`). | Foreground leaf coloration/lighting shift alone (even after background removal). | **E2** diagnostic suite: background-only classifier vs foreground-only classifier vs background-perturbed evaluation. |
| **H3** | **Disease appearance distribution shift:** Bacterial blight lesions differ in stage, severity, or visual phenotype across `Ripon` and `SAR-CLD`. | Even within-crop, cross-collection cotton F1 is `0.17–0.35`, far lower than `groundnut` (`0.53–0.70`, which shares 710 similar pairs). | Mislabelling of `bacterial_blight` in one or both collections (unverified publisher labels). | **E4** (blind expert review of sampled `Ripon` vs `SAR-CLD` blight images) + **E2** foreground-only comparison. |
| **H4** | **Class-source imbalance / confounding:** 12 of 16 X3 classes are single-source, teaching the backbone to map `(source features) → (label)` directly. | In Stage 1/2, the model predicts the source's *own* classes when given the *other* source's `bacterial_blight`. | Optimizer memorization (`fine_tune_lr=2e-4`) amplifies source priors even on the 2-source `bacterial_blight` class. | **E1** (source-balanced sampling `1/√n_c · 1/√n_{c,s}`) & **E5** (frozen/partial-unfreeze vs full fine-tune). |
| **H5** | **Overfitting & fine-tuning instability:** Unfreezing all layers at `lr=2e-4` for 9 epochs destroys general ImageNet features and amplifies source memorization. | On **all 6 Stage 1 runs and all 4 Stage 2 runs**, `train_acc` hit `99.2–99.8%` while `val_loss` was lowest at **Ep 2–4** (head-only or 1st ft epoch) and rose `+25–83%` by Ep 12. | Head-only might underfit subtle lesion textures on unseen sources while having lower loss merely via less confident logits. | **E5** (frozen head-only vs partial unfreeze [last 3 blocks] vs lower `ft_lr=5e-5` vs early stopping + saving `best_val_loss`). |

---

## Distinction: Observed Facts vs. Unverified Hypotheses

- **Observed facts (experimentally established):**
  1. Cross-source `cotton/bacterial_blight` collapse is deterministic across architectures (`efficientnet_b0`, `resnet18`) and seeds (`42`, `43`, `44`).
  2. `val_loss` deteriorates monotonically after Ep 2–4 across every run under baseline settings.
  3. Raw 16-way cross-crop error rate on `D1` `dev_test` is `25.3% ± 2.0%`.
- **Still unverified hypotheses:**
  - Whether background removal, color normalization, strong augmentation, partial unfreezing, or source balancing can *actually* recover `bacterial_blight` recall above the `0–6%` range.
  - Whether publisher labels for `bacterial_blight` are botanically consistent between `Ripon` and `SAR-CLD`.
