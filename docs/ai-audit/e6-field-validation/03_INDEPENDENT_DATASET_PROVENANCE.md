# E6.3 — Independent Dataset Provenance & Unseen-Farm Audit

**Date:** 2026-12-25  
**Scope:** Audit of all datasets available in `ml/datasets/` and `ml/experiments/` to separate public development datasets from genuinely independent unseen-farm field photographs.

---

## 1. Genuinely Independent Unseen-Farm Field Photographs

- **Genuinely independent unseen farms represented:** **`0`**
- **Genuinely independent unseen-farm images:** **`0`**
- **Conclusion:** All currently available images in the Smart Crop Health repository originate from public Mendeley, GitHub (`PlantDoc`), and Wikimedia Commons datasets used during model development (`E1`–`E5-B2`). **No private or external multi-farm field validation dataset has been collected yet.**

---

## 2. Public Dataset Inventory & Split Provenance (Supplementary Evidence Only)

| Dataset / Manifest | Total Rows | Splits (`train / val / test`) | Crops / Categories Covered | Licenses | Duplicate / Group Controls |
| :--- | :---: | :---: | :--- | :--- | :--- |
| `ml/experiments/e1/data/cotton/metadata.csv` | 3,251 | `2,275 / 490 / 486` | Cotton (10 disease/healthy classes) from `mendeley_sar_cld_2024` (2,127) & `mendeley_cotton_ripon` (1,124) | Public Mendeley (`CC BY 4.0` documented in prior audits) | `dup_group_id` SHA-256 + dHash quarantine; zero train/val/test leakage |
| `ml/experiments/e1/data/groundnut/metadata.csv` | 4,753 | `3,326 / 712 / 715` | Groundnut (8 classes) from `groundnut_mendeley_1720` (1,695) & `groundnut_mendeley_10361` (3,058 raw) | `CC BY 4.0` | `dup_group_id` SHA-256 + dHash; augmented images excluded from val/test |
| `ml/experiments/e5b2/data/gate_manifest.csv` | 15,850 | `10,435 / 2,251 / 3,164` | `cotton_leaf`, `groundnut_leaf`, `other_crop_leaf` (Chilli, Tomato, Wheat, PlantDoc), `non_plant` (`soil_ground`, `hands_tools`, `environment`, `other_objects`) | Verified public licenses (`CC BY 4.0`, `CC0`) | `author_group` & `dup_group_id` isolation |
| `ml/experiments/e5b2/data/non_plant_manifest.csv` | 651 | `326 / 163 / 162` | `soil_ground` (212), `hands_tools` (183), `environment` (134), `other_objects` (121) + `np_00446` (`blurry_candidate`) | `CC BY 4.0` (Mendeley SoilClass), `CC0`/`CC BY 4.0` (Wikimedia) | `author_group` & session-disjoint (180 SoilClass kept in `train` only) |
| `ml/experiments/e5/data/poor_quality/{cotton,groundnut}/ood_test` | Synthetic | `ood_test` | Synthetic Gaussian blur & lighting stress images derived from `test` | Derived from E1 test | Isolated from training/validation |

---

## 3. Recommended Unseen-Farm Collection Plan & Minimum Sample Sizes

To move from **INTERNAL TESTING ONLY** to **CONTROLLED PILOT**, collect genuinely independent field photographs from **at least 5–10 distinct farms** across **2+ agricultural districts**:
- **Cotton (10 classes):** Minimum `20` images per common class (`200+` total), preferred `50+` per class (`500+` total), plus `30+` unknown/ambiguous Cotton conditions.
- **Groundnut (8 classes):** Minimum `20` images per common class (`160+` total), preferred `50+` per class (`400+` total), plus `30+` unknown/ambiguous Groundnut conditions.
- **Unsupported Crops & Non-Plant Field Negatives:** Minimum `100` local non-target crop leaves and `100` real field `non_plant` photos (especially **dry/wet/red/black soil** in `test`, currently only `n = 10` in public `test`).
- **Provenance Metadata Required:** `image_id`, `crop`, `ground_truth_label`, `pseudonymous_farm_id`, `collection_date`, `district_region`, `device_category`, `lighting`, `background`, `growth_stage`, `expert_verification_status`, `dup_group_id`. No farmer PII may be stored in reports.
