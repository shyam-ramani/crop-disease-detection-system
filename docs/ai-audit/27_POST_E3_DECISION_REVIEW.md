# 27 — Post-E3 Decision Review (Planning Only)

> **Scope:** Verification of E1, E2, E3-A, and E3-B evaluation JSONs and decision analysis for the next step. No code, checkpoints, datasets, or production files were modified.

---

## 1. Verification Against Actual Evaluation JSON Files

All reported metrics were verified directly against:
- `ml/experiments/e1/outputs/e1_evaluation_summary.json`
- `ml/experiments/e2/outputs/e2_evaluation_summary.json`
- `ml/experiments/e3/outputs/e3a_label_smoothing/e3a_evaluation_summary.json`
- `ml/experiments/e3/outputs/e3b_discriminative_lr/e3b_evaluation_summary.json`

**Result:** **100% match** — zero discrepancies in Accuracy, Balanced Accuracy, Macro F1, Temperature `T`, calibrated NLL, calibrated ECE, or error counts.

---

## 2. Per-Crop Comparison: E1 vs. E2 vs. E3-A vs. E3-B

### Cotton (`n = 486` test images, 10 classes)
| Exp | Change vs. E1 | Test Acc | Bal Acc | **Macro F1** | Errors | `bacterial_blight` P / R / F1 | `bacterial_blight → healthy` | Cal Test NLL | Cal Test ECE |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| **E1** | Clean baseline | 0.9630 | 0.9673 | 0.9676 | 18 | 0.9206 / 0.8923 / 0.9062 | 4 | 0.1096 | **0.0135** |
| **E2** | RRC + ColorJitter | 0.9527 | 0.9577 | 0.9587 | 23 | **0.9623** / 0.7846 / 0.8644 | 8 | 0.1534 | 0.0187 |
| **E3-A** | **Label Smoothing (0.05)** | **0.9671** | **0.9738** | **0.9713** | **16** | 0.9516 / **0.9077** / **0.9291** | **3** | **0.1064** | 0.0136 |
| **E3-B** | Discriminative LRs | 0.9609 | 0.9628 | 0.9634 | 19 | 0.9516 / **0.9077** / **0.9291** | **3** | 0.1244 | 0.0136 |

### Groundnut (`n = 715` test images, 8 classes)
| Exp | Change vs. E1 | Test Acc | Bal Acc | **Macro F1** | Errors | `early_leaf_spot` P / R / F1 | `early_leaf_spot → healthy` (FN) | `healthy → early_leaf_spot` (FP) | Cal Test NLL | Cal Test ECE |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| **E1** | Clean baseline | **0.9217** | 0.9315 | 0.9375 | **56** | 0.8358 / 0.8485 / **0.8421** | 20 | 13 | **0.2270** | 0.0177 |
| **E2** | RRC + ColorJitter | 0.9105 | 0.9275 | 0.9311 | 64 | 0.7986 / **0.8712** / 0.8333 | **13** | 24 | 0.2656 | **0.0139** |
| **E3-A** | Label Smoothing (0.05) | 0.9203 | **0.9402** | **0.9403** | 57 | **0.8655** / 0.7803 / 0.8207 | **25** | **11** | 0.2584 | 0.0167 |
| **E3-B** | Discriminative LRs | 0.9091 | 0.9195 | 0.9256 | 65 | 0.8162 / 0.8409 / 0.8284 | 21 | 14 | 0.2745 | 0.0309 |

---

## 3. Remaining Highest-Impact Failure Modes

1. **Groundnut `early_leaf_spot ↔ healthy` (Critical Disease False Negatives):** Accounts for `33/56` errors in E1 (`20` missed diseases) and `36/57` errors in E3-A (`25` missed diseases). Label smoothing (`0.05`) pushed borderline `early_leaf_spot` samples toward the majority `healthy` class (`1,070` train vs. `620` `early_leaf_spot`).
2. **Real-World / OOD Blind Spot (Both Crops):** Closed-set softmax has no Out-of-Distribution (OOD) rejection (`Energy` / `Mahalanobis`) and no Stage 1 Quality / Stage 2 Crop Gate in `ai-service/`. Any non-leaf, blurry, or wrong-crop photo still receives a forced class label.
3. **Cotton `bacterial_blight` Recall (`0.9077` in E3-A, `3` FN to `healthy`):** Much smaller error volume (`16` total errors across `486` images), with `leaf_reddening` (`578` orig) and `leaf_variegation` (`116` orig) remaining mixed/uncertain stress labels.

---

## 4. Review of Original Experiment Matrix (`docs/ai-audit/15_MODEL_IMPROVEMENT_EXPERIMENTS.md`)

From `15_MODEL_IMPROVEMENT_EXPERIMENTS.md`, the remaining defined experiments are:
- **E4 — Focal Loss (`gamma=2.0`, `alpha=class_weights`):** Explicitly designed to target hard examples like Groundnut `early_leaf_spot ↔ healthy` (`29/51` E0 errors) and `rust` false negatives.
- **E5 — Post-Hoc OOD Scoring (Energy + Mahalanobis):** Extract penultimate embeddings from best checkpoints; compare MSP vs. Energy (Liu 2020) vs. Mahalanobis (Lee 2018) on Val ID + OOD benchmark (`PlantDoc` other crops + non-leaf). No retraining required (`~5 min`).
- **E6 — Lightweight 2-Pass TTA:** Average temperature-scaled logits over `[orig, hflip]` at inference (`0 min` train; `2×` inference latency).

---

## 5. Crop-Specific Reference Status & Next Experiment Recommendation

### Reference Model Decision (Experimental Candidate vs. Reference)
- **Cotton:** **Promote E3-A as the new experimental reference** (`0.9713` Macro F1, `0.9738` Balanced Acc, `16` errors vs. E1's `18`, `bacterial_blight → healthy` reduced `4 → 3`, calibrated NLL `0.1064`, ECE `0.0136`). *No regression on any priority metric.*
- **Groundnut:** **Keep E3-A as an experimental candidate only; retain E1 as the reference.** Although E3-A raised Macro F1 (`0.9403` vs. `0.9375`) via `rust` and `alternaria_leaf_spot`, it regressed `early_leaf_spot` recall from `0.8485` (`20` FN) to `0.7803` (`25` FN) — missing 5 more diseased leaves as `healthy` is an unacceptable clinical trade-off.

### Different Next Needs by Crop
- **Groundnut (Needs E4 — Focal Loss):** Groundnut's primary failure is hard-example `early_leaf_spot → healthy` false negatives (`20` in E1, `25` in E3-A). **E4** (`FocalLoss(gamma=2.0, alpha=class_weights)`) directly up-weights hard borderline lesions without softening targets away from `early_leaf_spot`.
  - *Expected benefit:* Higher `early_leaf_spot` recall (`> 0.85`) and fewer missed diseases (`< 20` FN).
  - *Risks:* Focal loss can over-focus on noisy labels and distort raw probabilities (must re-fit `T` on `val/` and monitor ECE).
  - *Evaluation criteria:* Must improve `early_leaf_spot` recall & `Macro F1` over E1 (`0.9375`) without inflating `healthy → early_leaf_spot` FP or Test ECE.
  - *GTX 1650 resources:* Identical to E1/E3 (`4 GB` VRAM, `batch_size=32`, `~45–50 min`).
- **Cotton (Does NOT need E4; Ready for E5 — Post-Hoc OOD Detection):** Cotton already reaches `0.9713` Macro F1 (`16/486` errors). Retraining Cotton with Focal Loss risks overfitting `16` noisy/ambiguous samples. Cotton's highest-impact gap is **OOD / non-leaf / wrong-crop safety** (**E5**).
  - *Expected benefit:* Quantifies AUROC and FPR@95%TPR on PlantDoc other crops & non-leaf negatives using `E3-A` Cotton and `E1` Groundnut embeddings.
  - *Risks:* Requires storing per-class centroids/covariance (`~few MB`) and careful threshold selection on `val/` + OOD negatives.
  - *GTX 1650 resources:* No training; `~5 min` feature extraction.

*(Note: **E6 TTA** is deferred until after E4/E5 because `2×` CPU latency is only worthwhile if borderline `early_leaf_spot` recall still needs boosting after E4. Image quality & crop/leaf validation belong to Stage 1/Stage 2 architecture deployment, not model training.)*

---

## 6. Single Clear Recommendation for the Next Step

**Execute Experiment E4 (Focal Loss, `gamma=2.0`, `alpha=class_weights`) for Groundnut first (against E1), and keep Cotton on E3-A.**

**Why:** Groundnut has an active, unsolved disease-detection bottleneck (`20–25` missed `early_leaf_spot` infections labeled as `healthy`), whereas Cotton (`E3-A`, `0.9713` Macro F1) has already converged cleanly. Running **E4** on Groundnut (`~45 min` on GTX 1650) resolves the last training-side disease-recall gap so that **both** crops have finalized, clean checkpoints (`Cotton E3-A` + `Groundnut E1` or `E4`) ready for **E5 (OOD Detection)** and Stage 1 Quality Gate integration in `ai-service/`.
