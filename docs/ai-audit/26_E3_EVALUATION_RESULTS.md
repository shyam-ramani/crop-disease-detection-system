# 26 — Experiment E3 Evaluation Results & Comparison Against E1

> **Paired Evaluation:** E1, E3-A, and E3-B were evaluated on the **exact same untouched E1 test sets** (`Cotton n=486`, `Groundnut n=715`). Temperature scaling `T` was fitted strictly on `val/` logits only.

---

## 1. Overall Results vs. E1 Reference

| Crop | Exp | Best Epoch | Val Macro F1 | Test Acc | Balanced Acc | Macro Prec | Macro Recall | **Macro F1** | Temp `T` | Test NLL (Cal) | Test ECE (Cal) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cotton** (`n=486`) | E1 *(ref)* | 12 | 0.9690 | 0.9630 | 0.9673 | 0.9685 | 0.9673 | 0.9676 | 1.0225 | 0.1096 | **0.0135** |
| **Cotton** (`n=486`) | **E3-A** *(LS 0.05)* | 10 | **0.9720** | **0.9671** | **0.9738** | **0.9695** | **0.9738** | **0.9713** | 0.6496 | **0.1064** | 0.0136 |
| **Cotton** (`n=486`) | E3-B *(Disc LR)* | 11 | 0.9577 | 0.9609 | 0.9628 | 0.9648 | 0.9628 | 0.9634 | 0.8641 | 0.1244 | 0.0136 |
| **Groundnut** (`n=715`) | E1 *(ref)* | 15 | **0.9261** | **0.9217** | 0.9315 | **0.9446** | 0.9315 | 0.9375 | 1.5487 | **0.2270** | 0.0177 |
| **Groundnut** (`n=715`) | **E3-A** *(LS 0.05)* | 15 | 0.9232 | 0.9203 | **0.9402** | 0.9415 | **0.9402** | **0.9403** | 0.7624 | 0.2584 | **0.0167** |
| **Groundnut** (`n=715`) | E3-B *(Disc LR)* | 15 | 0.8981 | 0.9091 | 0.9195 | 0.9324 | 0.9195 | 0.9256 | 1.0954 | 0.2745 | 0.0309 |

---

## 2. Per-Class Comparison & Target Error Analysis

### A. Cotton (`n = 486`, E1 `18` errors | E3-A `16` errors | E3-B `19` errors)
| Class (Support) | E1 F1 | E3-A F1 | E3-B F1 |
| --- | ---: | ---: | ---: |
| `alternaria_leaf_spot` (23) | 1.0000 | 1.0000 | 1.0000 |
| `bacterial_blight` (65) | 0.9062 | **0.9291** | **0.9291** |
| `curl_virus` (64) | **0.9764** | 0.9683 | **0.9764** |
| `fusarium_wilt` (47) | 0.9684 | **0.9792** | 0.9684 |
| `healthy` (64) | 0.9624 | **0.9771** | 0.9697 |
| `herbicide_growth_damage` (42) | **0.9882** | 0.9767 | 0.9655 |
| `leaf_hopper_jassids` (33) | **0.9552** | 0.9412 | 0.9231 |
| `leaf_reddening` (87) | 0.9591 | **0.9651** | 0.9535 |
| `leaf_variegation` (18) | 0.9714 | **1.0000** | 0.9714 |
| `verticillium_wilt` (43) | **0.9882** | 0.9762 | 0.9767 |

- **Cotton `Bacterial Blight ↔ Healthy` Analysis:**
  - `bacterial_blight → healthy` false negatives dropped from **`4`** (E1) to **`3`** in both **E3-A** and **E3-B** (`bacterial_blight` recall `0.8923 → 0.9077`, F1 `0.9062 → 0.9291`).
  - `healthy → bacterial_blight` false positives remained **`0`** across E1, E3-A, and E3-B (`healthy` recall = `1.0000`).

### B. Groundnut (`n = 715`, E1 `56` errors | E3-A `57` errors | E3-B `65` errors)
| Class (Support) | E1 F1 | E3-A F1 | E3-B F1 |
| --- | ---: | ---: | ---: |
| `alternaria_leaf_spot` (67) | 0.9531 | **0.9701** | 0.9394 |
| `early_leaf_spot` (132) | **0.8421** | 0.8207 | 0.8284 |
| `healthy` (230) | **0.9231** | 0.9156 | 0.9168 |
| `late_leaf_spot` (104) | **0.9561** | 0.9510 | 0.9353 |
| `leaf_spot_combined` (65) | 0.9545 | **0.9612** | 0.9219 |
| `nutrition_deficiency` (50) | 0.9375 | **0.9505** | 0.9485 |
| `rosette_virus` (15) | 1.0000 | 1.0000 | 1.0000 |
| `rust` (52) | 0.9333 | **0.9533** | 0.9143 |

- **Groundnut `Early Leaf Spot ↔ Healthy` Analysis:**
  - **E1:** `20` `early_leaf_spot → healthy` (FN) + `13` `healthy → early_leaf_spot` (FP) = `33` errors (`early_leaf_spot` recall `0.8485`).
  - **E3-A:** `25` `early_leaf_spot → healthy` (FN) + `11` `healthy → early_leaf_spot` (FP) = `36` errors (`early_leaf_spot` recall dropped `0.8485 → 0.7803`, while `rust` recall jumped `0.9423 → 0.9808` and `alternaria_leaf_spot` F1 rose `0.9531 → 0.9701`).
  - **E3-B:** `21` `early_leaf_spot → healthy` (FN) + `14` `healthy → early_leaf_spot` (FP) = `35` errors (`early_leaf_spot` recall `0.8409`).

---

## 3. Decision on E3-C & Remaining Limitations
- **Why E3-C was NOT run:** E3-B (`features[5:] = 5e-5`) slowed Stage 2 adaptation too much within `12` epochs, reducing Macro F1 on both Cotton (`0.9634` vs `0.9676`) and Groundnut (`0.9256` vs `0.9375`). Combining E3-B with E3-A is therefore not justified.
- **E3-A Takeaway:** Label smoothing (`0.05`) improved Cotton across the board (`0.9713` Macro F1, `16` errors vs `18`) and improved Groundnut Balanced Accuracy (`0.9402` vs `0.9315`) and Macro F1 (`0.9403` vs `0.9375`), **but** increased Groundnut `early_leaf_spot → healthy` false negatives (`20 → 25`).
- **Remaining Limitations:** No independent external `field_test/` set exists yet; E1 remains the current reference checkpoint until external field validation or E4/E5 experiments are approved.
