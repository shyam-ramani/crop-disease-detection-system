# 29 — Experiment E4 Evaluation Results (Groundnut Focal Loss)

> **Paired Evaluation:** Evaluated on the exact Groundnut E1 test split (`n = 715`). Temperature scaling `T` was fitted strictly on `val/` logits only.

---

## 1. Overall Comparison: Groundnut E1 vs. E3-A vs. E4

| Exp | Loss | Best Epoch | Val Macro F1 | Test Acc | Balanced Acc | Macro Prec | Macro Recall | **Macro F1** | Total Errors | Temp `T` | Test NLL (Cal) | Test ECE (Cal) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **E1** *(ref)* | Weighted CE | 15 | **0.9261** | 0.9217 | 0.9315 | **0.9446** | 0.9315 | 0.9375 | 56 | 1.5487 | **0.2270** | 0.0177 |
| **E3-A** | Weighted CE + LS(0.05) | 15 | 0.9232 | 0.9203 | **0.9402** | 0.9415 | **0.9402** | 0.9403 | 57 | 0.7624 | 0.2584 | **0.0167** |
| **E4** | **Focal (`γ=2.0, α=cw`)** | 15 | 0.9235 | **0.9259** | 0.9400 | 0.9445 | 0.9400 | **0.9420** | **53** | 0.8007 | 0.2311 | 0.0253 |

- **Train/Validation Loss Gap (Epoch 15):** `train_loss = 0.0063`, `val_loss = 0.0955` (gap `0.0892` under Focal Loss scale; `train_f1 = 0.9925` vs. `val_f1 = 0.9235`).

---

## 2. Per-Class Performance & Early Leaf Spot ↔ Healthy Analysis

| Class (Support) | E1 P / R / F1 | E3-A P / R / F1 | **E4 P / R / F1** |
| --- | --- | --- | --- |
| `alternaria_leaf_spot` (67) | **1.0000** / 0.9104 / 0.9531 | 0.9701 / **0.9701** / **0.9701** | 0.9697 / 0.9552 / 0.9624 |
| `early_leaf_spot` (132) | 0.8358 / **0.8485** / 0.8421 | **0.8655** / 0.7803 / 0.8207 | 0.8594 / 0.8333 / **0.8462** |
| `healthy` (230) | 0.9076 / 0.9391 / 0.9231 | 0.8893 / **0.9435** / 0.9156 | **0.9079** / **0.9435** / **0.9254** |
| `late_leaf_spot` (104) | 0.9703 / **0.9423** / **0.9561** | 0.9700 / 0.9327 / 0.9510 | **0.9798** / 0.9327 / 0.9557 |
| `leaf_spot_combined` (65) | 0.9403 / **0.9692** / 0.9545 | **0.9688** / 0.9538 / **0.9612** | 0.9538 / 0.9538 / 0.9538 |
| `nutrition_deficiency` (50) | **0.9783** / 0.9000 / 0.9375 | 0.9412 / **0.9600** / **0.9505** | 0.9592 / 0.9400 / 0.9495 |
| `rosette_virus` (15) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `rust` (52) | 0.9245 / 0.9423 / 0.9333 | **0.9273** / **0.9808** / **0.9533** | 0.9259 / 0.9615 / 0.9434 |

### Critical Target Error Breakdown
| Error Pair | E1 | E3-A | **E4** |
| --- | ---: | ---: | ---: |
| `early_leaf_spot → healthy` *(False Negatives)* | **20** | 25 | 21 |
| `healthy → early_leaf_spot` *(False Positives)* | 13 | **11** | **11** |
| **Combined `early_leaf_spot ↔ healthy` errors** | 33 | 36 | **32** |

---

## 3. Plots & Artifacts
- Confusion matrix: `ml/experiments/e4/outputs/groundnut/confusion_matrix.png`
- Training curves: `ml/experiments/e4/outputs/groundnut/training_curves.png`
- Evaluation JSON: `ml/experiments/e4/outputs/groundnut/evaluation.json`

---

## 4. Recommendation: Select E4 as the Groundnut Experimental Reference

**Recommendation:** **Select E4 as the new Groundnut experimental reference** (retaining E1 archived for comparison).

- **Why:**
  1. E4 achieves the **highest Accuracy (`0.9259`)**, **highest Macro F1 (`0.9420`)**, and **fewest total errors (`53` vs. `56` in E1 and `57` in E3-A)**.
  2. E4 achieves the **highest `early_leaf_spot` F1 (`0.8462`)** and **highest `healthy` Precision (`0.9079`) & F1 (`0.9254`)**, reducing combined `early_leaf_spot ↔ healthy` errors to `32` (vs. `33` in E1 and `36` in E3-A).
  3. E4 also improves `rust` recall (`0.9423 → 0.9615`), `nutrition_deficiency` F1 (`0.9375 → 0.9495`), and `alternaria_leaf_spot` F1 (`0.9531 → 0.9624`).
- **Trade-offs to note:** `early_leaf_spot → healthy` FN is `21` vs. `20` in E1 (a 1-image difference, `0.8333` vs. `0.8485` recall), and calibrated Test ECE is slightly higher (`0.0253` vs. `0.0177` in E1).
