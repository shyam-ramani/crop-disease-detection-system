# E6.6 — Unknown Disease Evaluation

**Date:** 2026-12-25  
**Status:** **BLOCKED / UNVERIFIED FOR UNKNOWN COTTON & GROUNDNUT DISEASES (`n = 0`)**

---

## 1. Available Unknown-Disease Data

- **Unknown Cotton diseases (outside 10 supported classes):** **`0`** samples.
- **Unknown Groundnut diseases (outside 8 supported classes):** **`0`** samples.
- **Pest damage / physical leaf damage / mixed-symptom unknown sets (outside supported classes):** **`0`** samples.
- **Limitation:** Because no labeled unknown-disease images for Cotton or Groundnut exist in the repository, true unknown-disease rejection rate (post-gate OOD recall on novel Cotton/Groundnut pathologies) **cannot be measured** and remains **unverified**. OOD detection (`threshold_val95`) does **not** guarantee rejection of every unknown disease.

---

## 2. Related Proxy Evidence: Unsupported Crops (`other_crop_leaf`, `test` split, `n = 1,801`)

While unsupported crops are distinct from unknown Cotton/Groundnut diseases (they should be rejected by Stage 2 Crop/Leaf Gate rather than Stage 4 OOD):
- `n_total = 1,801` (`chilli_mendeley_resized_raw` `290`, `tomato_mendeley_khan` `16`, `tomato_mendeley_real_world` `154`, `wheat_mendeley_leaf` `61`, `wheat_mendeley_nitrogen_leaf_rust` `927`, `plantdoc` `353`).
- **Stage 1 Quality rejections:** `957` (`926` from `wheat_mendeley_nitrogen_leaf_rust`).
- **Stage 2 Crop/Leaf Gate rejections:** `826` `REJECTED_UNSUPPORTED_CROP`, `12` `REJECTED_LOW_GATE_MARGIN`, `1` `REJECTED_NON_PLANT`.
- **Leaked past Crop Gate as target crop:** `6 / 1,801` (`0.33%`, all from `plantdoc`):
  - `4` caught by Stage 4 `REJECTED_OOD`.
  - `1` reached `ACCEPTED` (`0.056%` end-to-end false acceptance on `other_crop_leaf`).
  - *(Note: `1` leaked as `groundnut_leaf` or `cotton_leaf` with `5` rejected before `ACCEPTED` -> `1` `ACCEPTED` total.)*
