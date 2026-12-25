# E5-B2 Non-Plant Dataset Quality & Leakage Report

**Date:** 2026-12-21  
**Source Summary:** [non_plant_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_summary.json), [non_plant_manifest.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_manifest.csv)

---

## 1. Acquisition, Rejection & Deduplication Counts

| Metric | Count | Details |
| :--- | ---: | :--- |
| **API Candidates Rejected (License / Attribution)** | 2,466 | `1,792` restrictive licenses (`SA`/`NC`/`ND`/`GFDL`), `674` unverified/other |
| **Downloaded Candidate Images** | 682 | `180` Mendeley `SoilClass` + `502` Wikimedia Commons |
| **Rejected for Image Quality / Dimensions** | 3 | Extreme aspect ratios (`1280x148`, `413x79`, `1200x229`) |
| **Quarantined Duplicates** | 28 | `17` exact SHA-256 + `11` perceptual `dHash <= 5` (including cross-dataset check against E1 & E5) |
| **Usable Verified `non_plant` Images** | **651** | `650` clean + `1` flagged `blurry_candidate` (`blur_score_raw < 35.0`) |

---

## 2. Category, Source & License Breakdown (`n = 651`)

| Dimension | Breakdown |
| :--- | :--- |
| **By Subcategory** | `soil_ground`: `212`, `hands_tools`: `183`, `environment`: `135`, `other_objects`: `121` |
| **By Source** | `wikimedia_commons`: `471`, `mendeley_soilclass`: `180` |
| **By License** | `CC BY 4.0`: `373`, `CC0`: `278` |
| **Attribution Completeness** | `651 / 651` (`100%`) have `author`, `source_url`, `license`, and `attribution` (`missing_attr = 0`) |

---

## 3. Split Distribution & Leakage Verification

| Split | Total | `mendeley_soilclass` | `wikimedia_commons` | `soil_ground` | `hands_tools` | `environment` | `other_objects` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` | **326** | 180 | 146 | 202 | 60 | 29 | 35 |
| `val` | **163** | 0 | 163 | 4 | 54 | 58 | 47 |
| `test` | **162** | 0 | 162 | 6 | 69 | 48 | 39 |

- **Global Author-Group Overlap Across Splits:** **`0`** (verified: no `author_group`, `dup_group_id`, or `sha256` crosses `train`, `val`, or `test`).
- **Cross-Dataset Overlap:** Checked against E1 Cotton (`3,251`), E1 Groundnut (`4,753`), and E5 `unsupported_crop` (`640`) via SHA-256 and `dHash <= 5`.

---

## 4. Remaining Data Gaps (Honest Assessment)

1. **`soil_ground` Subcategory Imbalance in `val` / `test`:** Because all `180` `mendeley_soilclass` images share one `author_group` (`mendeley_soilclass_collection`), keeping that source intact in `train` prevents session leakage but leaves only `4` `soil_ground` images in `val` and `6` in `test`.
2. **Split Target Rounding:** `val` (`163`) and `test` (`162`) are 2–3 images below `165` due to integer rounding of `651 * 0.25 = 162.75` and indivisible `author_group` packing.
3. **Natural Blur / Partial-Leaf Stress Sets:** Only `1` image in the `651` pool was naturally flagged `blurry_candidate`; dedicated natural blurry non-plant and ambiguous partial-leaf stress sets still need separate curation if fine-grained stress evaluation is desired.

---

## 5. GO / NO-GO Recommendation for E5-B2 Model Training

**Recommendation: CONDITIONAL GO for E5-B2 `MobileNetV3-Small` Training**

- **GO** for training the 4-class Layer 2 Crop/Leaf Gate (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant`) because `651` license-verified, deduplicated, zero-author-overlap `non_plant` images (`326 train / 163 val / 162 test`) are now on disk (`>= 650` overall, `>= 320 train`).
- **Condition:** Treat `non_plant` as a single unified class during evaluation (do not claim per-subcategory `soil_ground` test accuracy on only 6 test images), and optionally top up `val`/`test` `soil_ground` from an independent source (e.g., Mendeley `Soil Moisture` `doi:10.17632/skcc44yvvg.2`, `CC BY 4.0`) before final production sign-off.
