# 04 — Cross-Source Generalization Protocol (`cotton/bacterial_blight`)

**Priority:** CRITICAL  
**Design Status:** PROPOSAL ONLY — NOT EXECUTED

---

## 1. Strict Directional Evaluation Design

Both transfer directions **must always be reported separately**. Never average `D1` and `D2` `bacterial_blight` recall into a single headline without showing both directions.

| Direction | Training Cotton Sources | Held-Out `dev_test` Source | `bacterial_blight` Support (`train` / `dev_test`) | What It Can Establish | What It Cannot Establish |
|---|---|---|---|---|---|
| **D1 (`Ripon → SAR-CLD`)** | `mendeley_cotton_ripon` only *(108 train)* | `mendeley_sar_cld_2024` *(201 dev_test)* | 108 / 201 | Whether blight features learned from `Ripon` transfer to a different camera/lighting collection (`SAR-CLD`). | Farm-level performance in Gujarat; transfer across 3+ independent sites. |
| **D2 (`SAR-CLD → Ripon`)** | `mendeley_sar_cld_2024` only *(201 train)* | `mendeley_cotton_ripon` *(125 dev_test)* | 201 / 125 | Whether blight features learned from `SAR-CLD` transfer back to `Ripon`. | Generalization to unseen field stages or smartphone cameras outside both sources. |
| **Mixed-Source Check** *(future, only after new clean source)* | `Ripon` + `SAR-CLD` | **New unseen Gujarat / external collection** | — | True 3rd-source real-world generalization. | Currently **impossible** without collecting new independent data. |

---

## 2. Safeguards Against Leakage & Confounding

1. **Source-level isolation:** Zero images from the held-out `dev_test` collection enter `train`, `val`, hyperparameter tuning, or temperature-scaling fitting.
2. **Duplicate & near-duplicate quarantine:** Keep all 902 `NEAR_DUPLICATE_OR_LEAKAGE_BUFFER`, 173 `SERIES_GAP_BUFFER`, and 68 `CONFLICTING_LABEL` photos excluded (`split_v1` unchanged).
3. **Per-source class distribution disclosure:** Always print exact `train` / `val` / `dev_test` counts for both `Ripon` and `SAR-CLD` alongside metrics.
4. **Crop-sliced vs. raw 16-way reporting:** Report **both** raw 16-way metrics (exposes cross-crop shortcutting) and cotton-only sliced metrics (isolates disease discrimination when crop is known).

---

## 3. Required Critical Safety Metrics per Direction

For **each** direction (`D1` and `D2`) independently:
- `cotton/bacterial_blight` **precision, recall, F1, support**
- **`bacterial_blight → healthy` false-negative count & rate**
- **`bacterial_blight → other disease` destination breakdown** (explicitly tracking whether errors land on *training-source-only* classes vs *shared* classes vs *groundnut*)
- **`healthy → bacterial_blight` false-positive count & rate**
- **Calibrated NLL & ECE** (temperature `T` fitted strictly on `val`)
- **Source-specific performance gap:** `Δ = in_source_val_recall − cross_source_dev_test_recall`

---

## 4. Reference Baseline to Beat (From Verified Stage 2 Evidence)

| Direction | Stage 2 Baseline `X3-A` Recall *(3 seeds)* | Stage 2 Baseline `X3-A` F1 *(3 seeds)* | Minimum Practical Improvement Bar *(candidate, pending Lead sign-off)* |
|---|---:|---:|---|
| **D1 (`Ripon → SAR-CLD`, n=201)** | **0.0066 ± 0.0076** | **0.0130 ± 0.0148** | Must exceed noise floor by > 0.03 *and* show statistically paired gain (exact farmer-facing threshold requires expert approval). |
| **D2 (`SAR-CLD → Ripon`, n=125)** | **0.0000 ± 0.0000** | **0.0000 ± 0.0000** | Same. |
