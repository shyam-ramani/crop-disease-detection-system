# E6.5 — Unseen-Farm Field Evaluation

**Date:** 2026-12-25  
**Status:** **BLOCKED FOR GENUINE UNSEEN FARMS (`n = 0`); PUBLIC TEST BENCHMARK COMPLETED AS SUPPLEMENTARY EVIDENCE**

---

## 1. Genuinely Independent Unseen-Farm Field Evaluation

- **Independent unseen farms represented:** **`0`**
- **Independent unseen-farm images available:** **`0`**
- **Conclusion:** Real-world generalization to unseen farms, unseen districts, unseen smartphones, and natural field lighting remains **UNVERIFIED**.

---

## 2. Supplementary Public Test-Split Pipeline Evaluation (Not Equivalent to Unseen-Farm Validation)

Evaluated on the frozen V2 pipeline (`ReliabilityManager`) over the untouched public `test` splits:

| Crop (`test` split) | `n_total` | `n_dup_groups` | `ACCEPTED` (Coverage) | Selective Accuracy | Macro F1 (Accepted) | Rejections (`Quality / Margin / NonPlant / UnsupCrop / OOD`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Cotton** | 486 | 475 | `464` (`0.9547`, 95% CI `[0.9376, 0.9733]`) | `0.9720` (95% CI `[0.9561, 0.9850]`) | `0.9759` (95% CI `[0.9621, 0.9872]`) | `7 / 1 / 0 / 0 / 14` |
| **Groundnut** | 715 | 670 | `652` (`0.9119`, 95% CI `[0.8900, 0.9322]`) | `0.9371` (95% CI `[0.9167, 0.9555]`) | `0.9508` (95% CI `[0.9317, 0.9662]`) | `18 / 7 / 1 / 4 / 33` |

- Weakest supported disease class in Groundnut `test` remains **`early_leaf_spot`** (`110` accepted out of `132`; Precision `0.8762`, Recall `0.8364`, F1 `0.8558`).
- Weakest supported disease class in Cotton `test` is **`bacterial_blight`** (`59` accepted out of `65`; Precision `0.9474`, Recall `0.9153`, F1 `0.9310`).
