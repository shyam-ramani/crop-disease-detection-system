# 23 — Experiment E2 Evaluation Results & Paired Comparison vs. E1

> **Paired Evaluation:** E1 and E2 were evaluated on the **exact same untouched test sets** (`Cotton n=486`, `Groundnut n=715`). Temperature scaling `T` was fitted strictly on `val/` logits only.

---

## 1. Overall E1 vs. E2 Comparison

| Crop | Exp | Best Epoch | Val Macro F1 | Test Acc | Balanced Acc | Macro Prec | Macro Recall | **Macro F1** | Temp `T` | Test NLL (Cal) | Test ECE (Cal) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cotton** (`n=486`) | **E1** | 12 | 0.9690 | **0.9630** | **0.9673** | **0.9685** | **0.9673** | **0.9676** | 1.0225 | **0.1096** | **0.0135** |
| **Cotton** (`n=486`) | E2 | 10 | **0.9759** | 0.9527 | 0.9577 | 0.9631 | 0.9577 | 0.9587 | 1.1140 | 0.1534 | 0.0187 |
| **Groundnut** (`n=715`) | **E1** | 15 | **0.9261** | **0.9217** | **0.9315** | **0.9446** | **0.9315** | **0.9375** | 1.5487 | **0.2270** | 0.0177 |
| **Groundnut** (`n=715`) | E2 | 13 | 0.9244 | 0.9105 | 0.9275 | 0.9363 | 0.9275 | 0.9311 | 1.4858 | 0.2656 | **0.0139** |

**Summary Conclusion:** E2 did **not** beat E1 on overall test Accuracy or Macro F1 on either crop (`-0.0089` Macro F1 on Cotton; `-0.0064` Macro F1 on Groundnut). E1 remains the stronger checkpoint on the internal test sets, though E2 improved Groundnut `early_leaf_spot` recall, `nutrition_deficiency` F1, `rust` F1, and Test ECE.

---

## 2. Per-Class E1 vs. E2 Comparison

### Cotton (`n = 486`, E1 `18` errors vs. E2 `23` errors)
| Class (Support) | E1 P / R / F1 | E2 P / R / F1 | F1 Delta |
| --- | --- | --- | ---: |
| `alternaria_leaf_spot` (23) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 0.0000 |
| `bacterial_blight` (65) | 0.9206 / **0.8923** / **0.9062** | **0.9623** / 0.7846 / 0.8644 | **-0.0418** |
| `curl_virus` (64) | 0.9841 / 0.9688 / 0.9764 | 0.9841 / 0.9688 / 0.9764 | 0.0000 |
| `fusarium_wilt` (47) | 0.9583 / 0.9787 / 0.9684 | 0.9583 / 0.9787 / 0.9684 | 0.0000 |
| `healthy` (64) | **0.9275** / 1.0000 / **0.9624** | 0.8533 / 1.0000 / 0.9209 | **-0.0415** |
| `herbicide_growth_damage` (42) | 0.9767 / 1.0000 / 0.9882 | 0.9767 / 1.0000 / 0.9882 | 0.0000 |
| `leaf_hopper_jassids` (33) | 0.9412 / 0.9697 / 0.9552 | 0.9412 / 0.9697 / 0.9552 | 0.0000 |
| `leaf_reddening` (87) | **0.9762** / 0.9425 / 0.9591 | 0.9551 / **0.9770** / **0.9659** | **+0.0068** |
| `leaf_variegation` (18) | 1.0000 / 0.9444 / 0.9714 | 1.0000 / 0.9444 / 0.9714 | 0.0000 |
| `verticillium_wilt` (43) | 1.0000 / **0.9767** / **0.9882** | 1.0000 / 0.9535 / 0.9762 | -0.0120 |

- **Cotton Regression Driver:** `bacterial_blight → healthy` false negatives doubled from `4` (E1) to `8` (E2), and `bacterial_blight → leaf_reddening` rose from `1` to `3`.

### Groundnut (`n = 715`, E1 `56` errors vs. E2 `64` errors)
| Class (Support) | E1 P / R / F1 | E2 P / R / F1 | F1 Delta |
| --- | --- | --- | ---: |
| `alternaria_leaf_spot` (67) | **1.0000** / **0.9104** / **0.9531** | 0.9836 / 0.8955 / 0.9375 | -0.0156 |
| `early_leaf_spot` (132) | **0.8358** / 0.8485 / **0.8421** | 0.7986 / **0.8712** / 0.8333 | -0.0088 |
| `healthy` (230) | 0.9076 / **0.9391** / **0.9231** | **0.9276** / 0.8913 / 0.9091 | -0.0140 |
| `late_leaf_spot` (104) | **0.9703** / 0.9423 / **0.9561** | 0.9091 / **0.9615** / 0.9346 | -0.0215 |
| `leaf_spot_combined` (65) | **0.9403** / **0.9692** / **0.9545** | 0.9104 / 0.9385 / 0.9242 | -0.0303 |
| `nutrition_deficiency` (50) | 0.9783 / 0.9000 / 0.9375 | **1.0000** / **0.9200** / **0.9583** | **+0.0208** |
| `rosette_virus` (15) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 | 0.0000 |
| `rust` (52) | 0.9245 / 0.9423 / 0.9333 | **0.9608** / 0.9423 / **0.9515** | **+0.0182** |

- **Groundnut `early_leaf_spot ↔ healthy` Trade-off:**
  - `early_leaf_spot → healthy` false negatives **dropped from `20` (E1) to `13` (E2)** (`early_leaf_spot` recall `0.8485 → 0.8712`).
  - However, `healthy → early_leaf_spot` false positives **rose from `13` (E1) to `24` (E2)** (`healthy` recall `0.9391 → 0.8913`).

---

## 3. Remaining Limitations & Recommendations
1. **No external `field_test/` set yet:** E2's stronger augmentation (`RandomResizedCrop` + `ColorJitter`) is specifically designed to improve robustness under unseen smartphone lighting and framing, which cannot be measured on the same in-distribution Mendeley test split alone.
2. **Cotton `bacterial_blight` sensitivity:** ColorJitter/RandomResizedCrop slightly degraded `bacterial_blight` recall (`0.8923 → 0.7846`).
3. **Recommendation:** Keep **E1** as the current internal reference checkpoint (`0.9676` Cotton / `0.9375` Groundnut Macro F1), and evaluate **E1 vs. E2** on an independent `external_field_test/` set once collected (or proceed to **E3** label smoothing + discriminative LR if approved).
