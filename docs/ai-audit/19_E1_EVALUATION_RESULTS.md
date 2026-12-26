# 19 — Experiment E1 Evaluation Results & Baseline Comparison

## 1. Conflict Quarantine & Dataset Summary (`seed = 42`)

| Crop | Raw Inspected | Conflicting Hashes | Quarantined Files | Same-Class Dups Excluded | Kept Originals | Train / Val / Test | Split Manifest SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| **Cotton** (10 classes) | 3,510 | **30** | **60** | 199 | 3,251 | `2,275` / `490` / `486` | `3f86b0ef7c49682b...` |
| **Groundnut** (8 classes) | 4,778 | **0** | **0** | 25 | 4,753 | `3,326` / `712` / `715` | `fa1d5d099edb0b4a...` |

### Class Counts Before vs. After Quarantine & Deduplication

#### Cotton
| Class | Before Quarantine | After Quarantine & Dedup | Train | Val | Test |
| --- | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 173 | 158 | 111 | 24 | 23 |
| `bacterial_blight` | 468 | 435 | 305 | 65 | 65 |
| `curl_virus` | 431 | 426 | 298 | 64 | 64 |
| `fusarium_wilt` | 337 | 316 | 220 | 49 | 47 |
| `healthy` | 590 | 426 | 298 | 64 | 64 |
| `herbicide_growth_damage` | 280 | 280 | 196 | 42 | 42 |
| `leaf_hopper_jassids` | 225 | 225 | 158 | 34 | 33 |
| `leaf_reddening` | 578 | 578 | 404 | 87 | 87 |
| `leaf_variegation` | 116 | 116 | 81 | 17 | 18 |
| `verticillium_wilt` | 312 | 291 | 204 | 44 | 43 |

#### Groundnut
| Class | Before Quarantine | After Quarantine & Dedup | Train | Val | Test |
| --- | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 450 | 448 | 314 | 67 | 67 |
| `early_leaf_spot` | 885 | 885 | 620 | 133 | 132 |
| `healthy` | 1,529 | 1,529 | 1,070 | 229 | 230 |
| `late_leaf_spot` | 689 | 689 | 482 | 103 | 104 |
| `leaf_spot_combined` | 450 | 432 | 302 | 65 | 65 |
| `nutrition_deficiency` | 329 | 329 | 230 | 49 | 50 |
| `rosette_virus` | 100 | 95 | 66 | 14 | 15 |
| `rust` | 346 | 346 | 242 | 52 | 52 |

---

## 2. Measured Test Results & Comparison Against Baseline (E0)

Both E1 models trained cleanly on **NVIDIA GeForce GTX 1650 (`torch 2.6.0+cu124`)**.

| Crop | Exp | Best Epoch | Val Macro F1 | Test Acc | Balanced Acc | Macro Prec | Macro Recall | **Macro F1** | Temp `T` | Test NLL (Cal) | Test ECE (Cal) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cotton** | E0 | 9 | 0.9909 | **0.9797** | — | 0.9810 | 0.9781 | **0.9791** | 1.0989 | **0.0972** | **0.0133** |
| **Cotton** | **E1** | 12 | 0.9690 | 0.9630 | 0.9673 | 0.9685 | 0.9673 | 0.9676 | 1.0225 | 0.1096 | 0.0135 |
| **Groundnut** | E0 | 16 | 0.9611 | **0.9284** | — | **0.9461** | **0.9359** | **0.9402** | 1.4766 | **0.1807** | **0.0155** |
| **Groundnut** | **E1** | 15 | 0.9261 | 0.9217 | 0.9315 | 0.9446 | 0.9315 | 0.9375 | 1.5487 | 0.2270 | 0.0177 |

### Per-Class E1 Test Metrics

#### Cotton E1 (`n = 486`)
| Class | Precision | Recall | F1 | Support | Notable Change vs. E0 |
| --- | ---: | ---: | ---: | ---: | --- |
| `alternaria_leaf_spot` | 1.0000 | 1.0000 | **1.0000** | 23 | Recall `0.9231 → 1.0000`, F1 `0.9600 → 1.0000` |
| `bacterial_blight` | 0.9206 | 0.8923 | 0.9062 | 65 | F1 `0.9697 → 0.9062` (post-quarantine) |
| `curl_virus` | 0.9841 | 0.9688 | 0.9764 | 64 | F1 `1.0000 → 0.9764` |
| `fusarium_wilt` | 0.9583 | 0.9787 | 0.9684 | 47 | F1 `0.9895 → 0.9684` |
| `healthy` | 0.9275 | 1.0000 | 0.9624 | 64 | Recall `1.0000` maintained |
| `herbicide_growth_damage` | 0.9767 | 1.0000 | 0.9882 | 42 | F1 `1.0000 → 0.9882` |
| `leaf_hopper_jassids` | 0.9412 | 0.9697 | 0.9552 | 33 | F1 `0.9697 → 0.9552` |
| `leaf_reddening` | 0.9762 | 0.9425 | 0.9591 | 87 | F1 `0.9770 → 0.9591` |
| `leaf_variegation` | 1.0000 | 0.9444 | 0.9714 | 18 | F1 `1.0000 → 0.9714` |
| `verticillium_wilt` | 1.0000 | 0.9767 | **0.9882** | 43 | Precision `0.8936 → 1.0000`, F1 `0.9333 → 0.9882` |

#### Groundnut E1 (`n = 715`)
| Class | Precision | Recall | F1 | Support | Notable Change vs. E0 |
| --- | ---: | ---: | ---: | ---: | --- |
| `alternaria_leaf_spot` | 1.0000 | 0.9104 | 0.9531 | 67 | Precision `0.9844 → 1.0000` |
| `early_leaf_spot` | 0.8358 | **0.8485** | 0.8421 | 132 | Recall improved `0.8333 → 0.8485` |
| `healthy` | 0.9076 | 0.9391 | 0.9231 | 230 | F1 `0.9293 → 0.9231` |
| `late_leaf_spot` | 0.9703 | 0.9423 | 0.9561 | 104 | F1 `0.9810 → 0.9561` |
| `leaf_spot_combined` | 0.9403 | 0.9692 | 0.9545 | 65 | F1 `0.9531 → 0.9545` |
| `nutrition_deficiency` | 0.9783 | 0.9000 | **0.9375** | 50 | F1 improved `0.9231 → 0.9375` |
| `rosette_virus` | 1.0000 | 1.0000 | 1.0000 | 15 | Small `n=15` support |
| `rust` | 0.9245 | **0.9423** | **0.9333** | 52 | Recall jumped `0.8627 → 0.9423`, F1 `0.9167 → 0.9333` |

---

## 3. Plots & Artifacts
- **Cotton E1:**
  - Confusion matrix: `ml/experiments/e1/outputs/cotton/confusion_matrix.png`
  - Training/validation curves: `ml/experiments/e1/outputs/cotton/training_curves.png`
  - History & checkpoint: `ml/experiments/e1/outputs/cotton/history.csv`, `cotton_efficientnet_b0_e1_best.pt`
- **Groundnut E1:**
  - Confusion matrix: `ml/experiments/e1/outputs/groundnut/confusion_matrix.png`
  - Training/validation curves: `ml/experiments/e1/outputs/groundnut/training_curves.png`
  - History & checkpoint: `ml/experiments/e1/outputs/groundnut/history.csv`, `groundnut_efficientnet_b0_e1_best.pt`

---

## 4. Honest Assessment & Remaining Limitations
- **E1 vs. E0 Overall Scores:** E1 did **not** beat E0 on raw internal test Accuracy or Macro F1 (`0.9676` vs `0.9791` Cotton; `0.9375` vs `0.9402` Groundnut). This is expected because E1 removed `60` conflicting Cotton files, eliminated static `_aug1.jpg` memorization, and replaced `224×224` squashing with `CenterCrop(224)`.
- **Targeted Class Improvements:** E1 measurably improved the specific failure modes targeted: Cotton `verticillium_wilt` precision (`0.8936 → 1.0000`), Cotton `alternaria_leaf_spot` recall (`0.9231 → 1.0000`), Groundnut `rust` recall (`0.8627 → 0.9423`), Groundnut `early_leaf_spot` recall (`0.8333 → 0.8485`), and Groundnut `nutrition_deficiency` F1 (`0.9231 → 0.9375`).
- **Remaining Limitations:**
  1. Single-seed (`seed=42`) run; multi-seed (`{42, 100, 2024}`) variance not yet measured.
  2. No independent external `field_test/` set exists yet to measure real-world farm generalization.
  3. Groundnut `train_loss` (`0.0201`) vs. `val_loss` (`0.2884`) still shows overfitting, motivating **E2** (stronger online augmentation) and **E3** (label smoothing + discriminative LR) as future controlled experiments.
