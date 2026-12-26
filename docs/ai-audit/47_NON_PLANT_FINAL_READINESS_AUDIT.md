# E5-B2 Non-Plant Dataset Final Readiness Audit

**Date:** 2026-12-21  
**Audited Artifacts:**
- [non_plant_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/non_plant_pipeline.py)
- [non_plant_manifest.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_manifest.csv)
- [non_plant_rejected.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_rejected.csv)
- [non_plant_duplicates.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_duplicates.csv)
- [non_plant_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_summary.json)

---

## 1. Reconciled Image Counts & Quarantine Verification

| Pool | Count | Verification Status |
| :--- | ---: | :--- |
| **Usable `non_plant_manifest.csv` rows** | **651** | All `651` files verified present in `splits/` (`missing_split_files = 0`) |
| — Clean images (`quality_stress_flag = clean`) | 650 | `325` train + `163` val + `162` test |
| — Blurry candidate (`quality_stress_flag = blurry_candidate`) | 1 | `np_00446` (`environment`, `train`, `wikimedia_commons`, `blur_score_raw = 31.95`) — retained in `train` with semantic class intact and stress flag recorded |
| **Quarantined Duplicates (`non_plant_duplicates.csv`)** | 28 | `17` exact SHA-256 + `11` perceptual `dHash <= 5` (canonical first copy kept in `verified`/`splits`; duplicate copies isolated in `duplicate_quarantine/` and excluded from `splits/`) |
| **Rejected Candidates (`non_plant_rejected.csv`)** | 2,469 | `2,466` license/attribution rejections + `3` invalid-dimension rejections — all excluded from `splits/` |

**Reconciliation Note:** The total `651` equals `650 clean + 1 blurry_candidate` inside `non_plant_manifest.csv`. All `651` images carry `CC0` (`278`) or `CC BY 4.0` (`373`) with `0` missing attribution fields.

---

## 2. Investigation of `soil_ground` Imbalance

Verified `soil_ground` counts (`total = 212`):
- **`train`: `202`** (`180` `mendeley_soilclass` + `22` `wikimedia_commons`)
- **`val`: `4`** (`4` `wikimedia_commons`)
- **`test`: `6`** (`6` `wikimedia_commons`)

**Root Cause:**
1. All `180` `SoilClass` images share one `author_group` (`mendeley_soilclass_collection`).
2. Inspection of extracted `SoilClass` filenames (`20231122_144434.jpg` .. `15:20:08.jpg`, including `IMG_20231122_150546 - Copy.jpg`) confirms **all `SoilClass` images were captured in a single 36-minute smartphone session on 2023-11-22**.
3. Keeping `mendeley_soilclass_collection` intact in `train` rightly prevented single-session leakage across splits, but `assign_source_author_splits()` packed this 180-image group into `train` first, leaving only `4` (`val`) and `6` (`test`) Wikimedia `soil_ground` images.

---

## 3. Source Generalization Assessment

| Split | Total | `mendeley_soilclass` | `wikimedia_commons` | Unique `author_group` Count |
| :--- | ---: | ---: | ---: | ---: |
| `train` | 326 | 180 | 146 | 98 |
| `val` | 163 | 0 | 163 | 97 |
| `test` | 162 | 0 | 162 | 98 |

- **Zero author overlap (`author_group_overlap_across_splits = 0`):** For `hands_tools`, `environment`, and `other_objects`, `val` (`97` authors) and `test` (`98` authors) are genuinely author-disjoint from `train` (`98` authors).
- **Soil Generalization Gap:** Because `val` (`4`) and `test` (`6`) contain almost no `soil_ground` samples, current `val`/`test` splits **cannot** reliably measure soil generalization. Additional independent `CC BY 4.0` / `CC0` soil sources are required for `val` and `test`.

---

## 4. Final Readiness Verdict: **CONDITIONAL GO**

- **CONDITIONAL GO** for initial 4-class `MobileNetV3-Small` training (`non_plant` evaluated as a single unified class: `326 train / 163 val / 162 test`), **subject to** acquiring independent `soil_ground` samples (`>= 40` `val`, `>= 40` `test`) before final production reliability sign-off.
