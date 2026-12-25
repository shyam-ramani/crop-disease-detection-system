# 32 — Experiment E5 Final Statistical Validation & Readiness Review

> **Status:** **PLANNING ONLY — FINAL REVIEW BEFORE IMPLEMENTATION.**
> **Frozen References:** Cotton **E3-A** (`Macro F1 = 0.9713`, `T = 0.6496`) · Groundnut **E4** (`Macro F1 = 0.9420`, `T = 0.8007`).

---

## 1. Resolving Validation-Data Reuse (Defensible Calibration Protocol)

Because `val/` (`490` Cotton, `712` Groundnut) was already used for `E3-A`/`E4` early-stopping checkpoint selection and temperature scaling $T$, tuning OOD hyperparameters directly on the full `val/` pool would risk overfitting thresholds and fusion weights to `val/`.

### Chosen Protocol: **5-Fold Group-Stratified Cross-Validation on `val/` + `ood_val/`**
- **Why not a single 50/50 split of `val/`?** Splitting `val/` in half would leave only `7` `rosette_virus` images (Groundnut) and `8–9` `leaf_variegation` images (Cotton) per half, causing `±12–14%` threshold quantile instability.
- **How 5-Fold Group-Stratified CV works:**
  1. Partition `val/` into 5 folds stratified by `unified_class` while keeping `dup_group_id` intact (`0` near-duplicate leakage across folds).
  2. Partition `ood_val/` into 5 source/cluster-disjoint folds.
  3. In each fold $k \in \{1..5\}$, compute z-score $(\mu, \sigma)$, raw vs. $T$-scaled Energy, shrinkage $\lambda$, fusion weight $w$, and 95th-percentile threshold $\tau^{(k)}$ on the 4 training folds (`~392` Cotton / `~570` Groundnut ID), and evaluate OOD AUROC / FPR@95TPR on the held-out fold $k$.
  4. Select hyperparameters by **mean out-of-fold (OOF) `ood_val` AUROC** and set final thresholds using the **mean of the 5 fold thresholds** (or OOF 95th percentile).
  5. Evaluate **once** on untouched `test/` (`486` Cotton, `715` Groundnut) and `ood_test/`.
- **Explicit Limitation:** Even with 5-fold CV, `val/` was previously observed once for `E3-A`/`E4` epoch selection and $T$, and minority classes (`rosette_virus = 14`, `leaf_variegation = 17`) remain small.

---

## 2. Exact Partition & Class Counts (Verified from `ml/experiments/e1/data/`)

### Cotton (`train = 2,275`, `val = 490`, `test = 486`; 5-Fold CV = `~98` ID/fold)
| Class | `train` | `val` (`dup_groups`) | `val` per CV fold (~) | `test` |
| --- | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 111 | 24 (`24`) | 4–5 | 23 |
| `bacterial_blight` | 305 | 65 (`65`) | 13 | 65 |
| `curl_virus` | 298 | 64 (`64`) | 12–13 | 64 |
| `fusarium_wilt` | 220 | 49 (`49`) | 9–10 | 47 |
| `healthy` | 298 | 64 (`62`) | 12–13 | 64 |
| `herbicide_growth_damage` | 196 | 42 (`42`) | 8–9 | 42 |
| `leaf_hopper_jassids` | 158 | 34 (`34`) | 6–7 | 33 |
| `leaf_reddening` | 404 | 87 (`86`) | 17–18 | 87 |
| `leaf_variegation` | 81 | 17 (`17`) | 3–4 | 18 |
| `verticillium_wilt` | 204 | 44 (`40`) | 8–9 | 43 |

### Groundnut (`train = 3,326`, `val = 712`, `test = 715`; 5-Fold CV = `~142` ID/fold)
| Class | `train` | `val` (`dup_groups`) | `val` per CV fold (~) | `test` |
| --- | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 314 | 67 (`57`) | 13–14 | 67 |
| `early_leaf_spot` | 620 | 133 (`133`) | 26–27 | 132 |
| `healthy` | 1,070 | 229 (`216`) | 45–46 | 230 |
| `late_leaf_spot` | 482 | 103 (`103`) | 20–21 | 104 |
| `leaf_spot_combined` | 302 | 65 (`56`) | 13 | 65 |
| `nutrition_deficiency` | 230 | 49 (`49`) | 9–10 | 50 |
| `rosette_virus` | 66 | 14 (`14`) | 2–3 | 15 |
| `rust` | 242 | 52 (`46`) | 10–11 | 52 |

---

## 3. Additional Statistical & Data Checks

1. **Verified $N / d$ Covariance Conditioning ($d = 1,280$):**
   - **Cotton:** `N_train = 2,275` → $N / d = 2275 / 1280 = \mathbf{1.7773}$ (centered degrees of freedom $(N - C)/d = 2265 / 1280 = \mathbf{1.7695}$).
   - **Groundnut:** `N_train = 3,326` → $N / d = 3326 / 1280 = \mathbf{2.5984}$ (centered degrees of freedom $(N - C)/d = 3318 / 1280 = \mathbf{2.5922}$).
2. **Ledoit-Wolf Appropriateness:** Yes — Ledoit-Wolf analytical shrinkage is specifically designed for $N/d \sim O(1)$ (`1.77–2.59`), guaranteeing a strictly positive-definite, well-conditioned `1280×1280` covariance matrix when fit on **class-centered residuals** $r_i = f(x_i) - \hat{\mu}_{y_i}$ (compared against fixed $\lambda \in \{0.01, 0.05, 0.10, 0.25\}$ in 5-fold CV).
3. **OOD Source & Near-Duplicate Isolation (`ood_val` vs. `ood_test`):**
   - All `unsupported_crop` candidates are deduplicated (SHA-256 + `dHash <= 5`) against all Cotton/Groundnut splits and grouped by `(source_dataset, dHash_cluster)` before assigning to `ood_val` vs. `ood_test` (using source-disjoint splits where multiple sources exist, e.g., Wheat and Tomato). `poor_quality` pairs strictly `val → ood_val` and `test → ood_test`.
4. **Consequences of `0` `non_plant` and `0` `unknown_disease` Images on Disk:**
   - E5 **cannot** claim to reject non-leaf objects (hands, soil, sky, tools) or novel Cotton/Groundnut diseases until verified samples (`>= 200` CC0/CC BY 4.0 `non_plant`, `>= 50`/crop `unknown_disease`) are acquired.
5. **Fallback Strategy:**
   - Execute **Phase E5-A** on the two sufficient categories (`unsupported_crop` + `poor_quality`) to benchmark Energy vs. Mahalanobis vs. Combined, while reporting `non_plant` and `unknown_disease` as **NOT EVALUATED (INSUFFICIENT DATA)**.

---

## 4. Final Decision: **CONDITIONAL GO**

- **GO** for **Phase E5-A implementation** (`unsupported_crop` + `poor_quality` OOD benchmark using 5-fold Group-Stratified CV on `val/` + `ood_val/` and single-pass evaluation on `test/` + `ood_test/`).
- **NO-GO** for **production OOD deployment** or claiming `non_plant` / `unknown_disease` rejection until `>= 200` licensed `non_plant` images are curated and evaluated.
