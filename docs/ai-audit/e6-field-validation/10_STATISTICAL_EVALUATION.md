# E6.10 — Statistical Evaluation (Group-Aware 95% Bootstrap CIs)

**Date:** 2026-12-25  
**Source:** [e6_eval_summary.json](file:///C:/Users/Lenovo/.gemini/antigravity/brain/1bdb3d86-7761-41cd-bf43-a24f25ddfb28/scratch/e6_eval_summary.json) (Frozen `ReliabilityManager` on untouched public `test` splits; 1,000-resample bootstrap grouped by `dup_group_id`).

---

## 1. Overall Pipeline Metrics (`test` splits)

| Metric | Cotton (`n = 486`, `475` dup groups) | Groundnut (`n = 715`, `670` dup groups) |
| :--- | :---: | :---: |
| **Coverage (Accepted / Total)** | `0.9547` (95% CI `[0.9376, 0.9733]`) | `0.9119` (95% CI `[0.8900, 0.9322]`) |
| **Selective Accuracy (Accepted)** | `0.9720` (95% CI `[0.9561, 0.9850]`) | `0.9371` (95% CI `[0.9167, 0.9555]`) |
| **Balanced Accuracy (Accepted)** | `0.9772` | `0.9489` |
| **Macro Precision (Accepted)** | `0.9751` | `0.9534` |
| **Macro Recall (Accepted)** | `0.9772` | `0.9489` |
| **Macro F1 (Accepted)** | `0.9759` (95% CI `[0.9621, 0.9872]`) | `0.9508` (95% CI `[0.9317, 0.9662]`) |
| **ECE (Accepted, 10 bins)** | `0.0136` | `0.0246` |
| **NLL (Accepted)** | `0.0907` | `0.1982` |
| **Brier Score (Accepted)** | `0.0415` | `0.1013` |
| **ID FRR (Quality + Gate + OOD)** | `0.0453` (`22 / 486`) | `0.0881` (`63 / 715`) |
| **OOD Score Summary (Reached OOD)** | `n=478`, mean `-0.1103`, p95 `1.4243`, max `2.7781` | `n=685`, mean `-0.0201`, p95 `1.2134`, max `2.7568` |

---

## 2. Per-Class Performance (Accepted Predictions on `test`)

### Cotton (`n = 486` total, `464` accepted)
| Class | `total_test` | `accepted` | Precision | Recall | F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `alternaria_leaf_spot` | 23 | 23 | 1.0000 | 1.0000 | 1.0000 |
| `bacterial_blight` | 65 | 59 | 0.9474 | 0.9153 | 0.9310 |
| `curl_virus` | 64 | 58 | 0.9828 | 0.9828 | 0.9828 |
| `fusarium_wilt` | 47 | 47 | 0.9592 | 1.0000 | 0.9792 |
| `healthy` | 64 | 63 | 0.9692 | 1.0000 | 0.9844 |
| `herbicide_growth_damage` | 42 | 37 | 0.9487 | 1.0000 | 0.9737 |
| `leaf_hopper_jassids` | 33 | 31 | 0.9677 | 0.9677 | 0.9677 |
| `leaf_reddening` | 87 | 85 | 0.9759 | 0.9529 | 0.9643 |
| `leaf_variegation` | 18 | 18 | 1.0000 | 1.0000 | 1.0000 |
| `verticillium_wilt` | 43 | 43 | 1.0000 | 0.9535 | 0.9762 |

### Groundnut (`n = 715` total, `652` accepted)
| Class | `total_test` | `accepted` | Precision | Recall | F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `alternaria_leaf_spot` | 67 | 60 | 0.9667 | 0.9667 | 0.9667 |
| `early_leaf_spot` | 132 | 110 | 0.8762 | 0.8364 | 0.8558 |
| `healthy` | 230 | 217 | 0.9200 | 0.9539 | 0.9367 |
| `late_leaf_spot` | 104 | 97 | 0.9787 | 0.9485 | 0.9634 |
| `leaf_spot_combined` | 65 | 65 | 0.9688 | 0.9538 | 0.9612 |
| `nutrition_deficiency` | 50 | 44 | 1.0000 | 0.9545 | 0.9767 |
| `rosette_virus` | 15 | 14 | 1.0000 | 1.0000 | 1.0000 |
| `rust` | 52 | 45 | 0.9167 | 0.9778 | 0.9462 |

*(Note: Cotton `leaf_variegation` `n=18`, `alternaria_leaf_spot` `n=23`, and Groundnut `rosette_virus` `n=15` have `< 30` test samples; per-class point estimates have wide uncertainty.)*
