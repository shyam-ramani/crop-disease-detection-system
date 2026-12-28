# 06 — Statistical Evaluation & Reliability Protocol

**Design Status:** PROPOSAL ONLY — NOT EXECUTED

---

## 1. Multi-Seed Design
- **Minimum independent seeds for P0 training comparisons:** **3 seeds (`42, 43, 44`)**, matching Stage 2 exactly so every ablation is paired seed-for-seed against `X3-A`.
- **Diagnostic-only runs (e.g., `S3-E2b`, `S3-E2c`, `S3-E2d`):** 2 seeds (`42, 43`) initially; escalate to 3 seeds if an effect looks promising.
- **Hard rule:** Multiple seeds on the *same* dataset measure **optimization variance only** — never independent external validation. **Always separate seed variability from source variability.**

---

## 2. Metrics & Exact Definitions

| Category | Metrics | Evaluation Population & Calculation |
|---|---|---|
| **Classification** | Accuracy, Balanced Accuracy, Macro Precision, Macro Recall, Macro F1, Per-class P/R/F1/Support, 16×16 Confusion Matrix | Computed separately for `val`, `D1 dev_test`, `D2 dev_test`. Report **classes present** and **missing classes** explicitly on every table. |
| **Critical disease safety** | `cotton/bacterial_blight` recall, `bacterial_blight → healthy` FN count & rate, `healthy → bacterial_blight` FP count & rate | Reported separately for `D1` (`n=201`) and `D2` (`n=125`). |
| **Calibration** | **NLL**, **ECE** (15 equal-width bins), reliability diagram, class-wise calibration where `n ≥ 50` | Temperature `T` fitted strictly on **`val` logits only** (never on `dev_test` or locked test). |
| **Generalization** | Per-source Macro F1, per-source recall, cross-source gap (`val − dev_test`), worst-source performance | Computed inside each source independently (`Ripon`, `SAR-CLD`, `10361`, `1720`). |
| **Robustness** | Perturbation flip rate, confidence delta, degradation curve | Computed on identical `val`/`dev_test` images under synthetic perturbations. |

---

## 3. Paired Comparisons & Confidence Intervals
- **Seed summary:** Report `mean ± SD` and `[min, max]` across seeds.
- **Paired image-level comparison:** Compare each Stage 3 ablation directly against `X3-A` (same seed, same fold, identical `dev_test` images) using **paired bootstrap 95% CIs** (`B = 10,000` resamples, **cluster-bootstrapped by `source_group`** where group metadata exists, noting `Ripon` block weakness).
- **Binary paired test:** Report McNemar's exact test counts (`b` = gained, `c` = lost) for `cotton/bacterial_blight` correctness.
- **Practical significance bar (derived from Stage 2 evidence, pending Lead sign-off):**
  - Baseline Stage 2 `X3-A` combined `D1`/`D2` mean recall = **`0.3401 ± 0.0156`** (range `0.3304`–`0.3581`, spread `0.0277`).
  - Candidate threshold to call an improvement *real beyond seed noise*: must beat `0.3401` by **`> 0.0277` AND `≥ 0.03`** (i.e., **≥ `0.3701`**), *and* improve at least one `bacterial_blight` direction without regressing the other.
  - **Farmer-facing thresholds are NOT derived from this baseline** — they require agricultural expert review and external Gujarat field data.
