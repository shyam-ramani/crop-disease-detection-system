# 31 — Experiment E5 Validation & OOD Dataset Protocol

> **Purpose:** Defines exact OOD data sourcing, license verification, duplicate/leakage controls, category separation, minimum sample sizes, and insufficient-data flags for Experiment E5.

---

## 1. OOD Category Separation & Sourcing

All OOD evaluation categories must be **evaluated and reported separately** (never pooled into a single opaque OOD number):

| OOD Category | Source & License Verification | Duplicate & Leakage Control | Split Allocation |
| --- | --- | --- | --- |
| **1. `unsupported_crop`** | **Available on disk (`CC BY 4.0`):**<br>- `ml/datasets/raw/chilli/mendeley/{cropped,resized_raw_images}` (`2,464` orig)<br>- `ml/datasets/raw/wheat/mendeley_wheat_leaf` (`407`) + `mendeley_nitrogen_leaf_rust` (`1,459`)<br>- `ml/datasets/raw/tomato/mendeley_tomato_real_world` (`1,030`) + `mendeley_tomato_khan` (`106`)<br>- `ml/datasets/raw/plantdoc/{train,test}` (`2,485`, excluding any `Bell_pepper` if ambiguous)<br>*(Excluded: `chilli_kaggle` due to unbundled license; `chilli_preexisting_loose` as redundant duplicate.)* | SHA-256 + `dHash <= 5` deduplicated within OOD and checked against all Cotton & Groundnut `train`/`val`/`test` manifests. **Source/cluster-disjoint:** entire `dHash` clusters (and distinct sources where available, e.g. `wheat_mendeley_leaf` vs `nitrogen_leaf_rust`) are assigned to one split only. | `50%` `ood_val/` (5 folds) · `50%` `ood_test/` (strictly disjoint) |
| **2. `non_plant`** | **NOT ON DISK YET.** Must be curated from verified **CC0 / CC BY 4.0** sources (e.g., COCO/OpenImages non-plant categories: soil, hands, tools, buildings, sky) or consented non-leaf farm background photos. **No unlicensed web scraping.** | SHA-256 + `dHash <= 5` against ID & `ood_val`/`ood_test`. | `50%` `ood_val/` · `50%` `ood_test/` |
| **3. `poor_quality`** | **Paired Synthetic/Degraded Subsets:** Generated from clean ID images using controlled Gaussian blur (`blur_score < 35.0`), dark exposure (`luma < 35`), and overexposure (`luma > 225`). | **Strict Split Pairing:** Degradations from `val/` go **only** to `ood_val/`; degradations from `test/` go **only** to `ood_test/`. **Never** derive from `train/`. | `ood_val/` (from `val/`) · `ood_test/` (from `test/`) |
| **4. `unknown_disease`** | **NOT ON DISK YET.** Unseen Cotton/Groundnut conditions outside the 10/8 training classes (e.g., Cotton Grey Mildew, Groundnut Web Blotch) sourced from verified extension galleries with agronomist confirmation. | SHA-256 + `dHash <= 5` against all Cotton & Groundnut `train`/`val`/`test`. | `ood_test/` only (do not tune on rare unknown diseases) |

---

## 2. Minimum Sample-Size Requirements & Insufficient-Data Flags

| Category | Minimum `ood_val` | Minimum `ood_test` | Current Status on Disk | Action Required |
| --- | ---: | ---: | --- | --- |
| **`unsupported_crop`** | `>= 200` (balanced across Chilli, Wheat, Tomato, PlantDoc) | `>= 200` (balanced across crops) | **SUFFICIENT** (`> 7,000` CC BY 4.0 images available) | Sample balanced subset with `dHash` group integrity. |
| **`poor_quality`** | `>= 100` per crop (paired from `val/`) | `>= 100` per crop (paired from `test/`) | **SUFFICIENT** (generated deterministically from `val/` & `test/`) | Generate paired blur/dark/overexposed sets. |
| **`non_plant`** | `>= 100` | `>= 100` | **INSUFFICIENT DATA (0 on disk)** | Source `>= 200` verified CC0/CC BY 4.0 non-plant images before running full E5 `non_plant` evaluation. |
| **`unknown_disease`** | `0` (eval-only) | `>= 50` per crop | **INSUFFICIENT DATA (0 on disk)** | Mark as **UNAVAILABLE / DEFERRED** unless verified Cotton/Groundnut unknown-disease photos are curated; never fabricate labels. |

---

## 3. Separate Evaluation of Quality Gate vs. OOD Rejection

1. **Image Quality Gate Evaluation (Pre-ML):**
   - Measure **Quality Gate Rejection Rate** on `poor_quality` (`ood_test`), **False Quality Rejection Rate** on clean ID `test/`, and **Quality Gate AUROC** (`blur_score`, `mean_luma`, `min_side`).
2. **OOD Layer Evaluation (Post-Quality Gate & Unfiltered):**
   - Report OOD metrics (`AUROC`, `AUPR-OOD`, `FPR@95TPR`, category detection rate) **separately** for:
     - Clean semantic OOD (`unsupported_crop`, `non_plant`, `unknown_disease`)
     - Quality-degraded OOD (`poor_quality`, both before and after Quality Gate filtering) so Quality Gate wins are never misattributed to Energy/Mahalanobis.

---

## 4. Selective Accuracy & Coverage Protocol

For ID `test/` (`n=486` Cotton, `n=715` Groundnut):
- Report **Unfiltered** `Accuracy`, `Balanced Accuracy`, and `Macro F1` at `Coverage = 100%`.
- At the `val/`-calibrated threshold (and across `[99%, 95%, 90%]` coverage operating points), report:
  - `Coverage = N_accepted / N_total_ID`
  - `Selective Accuracy = N_correct_accepted / N_accepted`
  - `Selective Macro F1`
  - **AURC** (Area Under Risk-Coverage Curve)
  - **Rejected ID Audit:** Count how many rejected ID samples were genuine model errors vs. correct predictions (especially checking minority classes `rosette_virus` and `leaf_variegation`).
