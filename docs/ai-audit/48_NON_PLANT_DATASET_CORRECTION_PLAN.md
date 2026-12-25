# E5-B2 Non-Plant Dataset Correction Plan

**Date:** 2026-12-21  
**Scope:** Corrective options comparison and acceptance criteria prior to final Layer 2 sign-off (planning only).

---

## 1. Corrective Options Comparison

| Option | Description | Leakage Risk | Soil Eval Balance | Verdict |
| :--- | :--- | :---: | :---: | :--- |
| **A. Acquire additional independent soil/ground sources** | Keep `mendeley_soilclass` intact in `train`; add independent `CC BY 4.0`/`CC0` soil sources (e.g., Mendeley `Soil Moisture` `doi:10.17632/skcc44yvvg.2` split by capture session/soil state, plus Wikimedia `Category:Gravel`, `Category:Mud`, `Category:Plowed_fields`) to `val` and `test` | **None** | **Fixed** (`>= 40` `val`, `>= 40` `test`) | **RECOMMENDED** |
| **B. Sub-split `SoilClass` by metadata** | Split `SoilClass` across `train`/`val`/`test` | **HIGH** (all shots from one 36-min session on `2023-11-22`) | Artificially balanced | **REJECTED** |
| **C. Keep existing split as-is** | Train pooled `non_plant` (`326/163/162`) and document `soil_ground` `val`/`test` shortage | **None** | Unbalanced (`4 val / 6 test`) | **INTERIM ONLY** (acceptable for initial smoke training, not final sign-off) |

---

## 2. Measurable Acceptance Criteria for Final E5-B2 Training Readiness

1. **Per-Category Representation:**
   - Every `non_plant` subcategory (`soil_ground`, `hands_tools`, `environment`, `other_objects`) has `>= 40` images in `val` and `>= 40` images in `test` (`>= 80` in `train`), with overall `non_plant` `>= 320 train / >= 165 val / >= 165 test`.
2. **Source Diversity:**
   - At least `2` independent sources/collections for `soil_ground` (one in `train`, independent source(s)/authors in `val`/`test`), and `>= 50` distinct authors per split for Wikimedia-sourced categories.
3. **Zero Author / Session / Duplicate Leakage:**
   - `author_group_overlap_across_splits == 0`, `sha256` overlap `== 0`, and cross-split `dHash <= 5` pairs `== 0`.
4. **License Completeness:**
   - `100%` of images verified `CC0` or `CC BY 4.0` with non-empty `author`, `source_url`, and `attribution`.
5. **Clean vs. Blurry Separation:**
   - `quality_stress_flag` tracked on every row; `blurry_candidate` images excluded from clean quality-gate calibration and reported separately if evaluated.
6. **Non-Plant Coverage:**
   - All 4 subcategories (`soil_ground`, `hands_tools`, `environment`, `other_objects`) plus natural field/cluttered scenes represented without mixing unsupported crop leaves (`other_crop_leaf`) into `non_plant`.

---

## 3. Recommended Execution Sequence

1. **Interim (Now — CONDITIONAL GO):** May run initial `MobileNetV3-Small` 4-class training/smoke evaluation treating `non_plant` as a unified class (`326 / 163 / 162`), while withholding per-subcategory `soil_ground` claims.
2. **Before Final Sign-Off (Option A):** Add `>= 40` `val` and `>= 40` `test` independent `CC BY 4.0` / `CC0` `soil_ground` images (from `Soil Moisture` `skcc44yvvg.2` or additional Wikimedia categories with disjoint `author_group`s), re-run deduplication, and re-verify all 6 acceptance criteria above.
