# E5-B2 Non-Plant Collection Pipeline Implementation Report

**Date:** 2026-12-21  
**Scope:** Isolated `non_plant` dataset acquisition, license verification, deduplication, and splitting under `ml/experiments/e5b2/`  
**Status:** Implemented, Unit-Tested & Executed (No Model Trained)

---

## 1. Files Created

| File | Purpose |
| :--- | :--- |
| [ml/experiments/e5b2/__init__.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/__init__.py) | Package init for E5-B2 |
| [ml/experiments/e5b2/non_plant_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/non_plant_pipeline.py) | Mendeley `SoilClass` + Wikimedia Commons API acquisition, strict license check, SHA-256 + `dHash <= 5` deduplication, and global `author_group`-isolated splitting |
| [ml/experiments/e5b2/test_non_plant_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_non_plant_pipeline.py) | 4 unit tests covering license filtering, attribution completeness, deduplication/quarantine, and split isolation |
| [ml/experiments/e5b2/data/non_plant_manifest.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_manifest.csv) | Complete provenance manifest for all `651` verified images |
| [ml/experiments/e5b2/data/non_plant_rejected.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_rejected.csv) | Audit log of all `2,469` rejected candidates (license/metadata/quality) |
| [ml/experiments/e5b2/data/non_plant_duplicates.csv](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_duplicates.csv) | Quarantine log of `28` exact and near-duplicate images |
| [ml/experiments/e5b2/data/non_plant_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/non_plant_summary.json) | Machine-readable pipeline summary |

---

## 2. Approved Sources & Verification

1. **Mendeley `SoilClass`** (`https://data.mendeley.com/datasets/6mx34nshm4/1`, DOI: `10.17632/6mx34nshm4.1`)
   - License verified via Mendeley public API (`data_licence.short_name = "CC BY 4.0"`).
   - Bundle downloaded from `https://data.mendeley.com/public-api/zip/6mx34nshm4/download/1` (`1,395,766,542` bytes, valid ZIP archive) and extracted into `raw_downloads/mendeley_soilclass/extracted/`.
2. **Wikimedia Commons MediaWiki API** (`https://commons.wikimedia.org/w/api.php`)
   - Every individual file's `extmetadata` (`LicenseShortName`, `UsageTerms`, `Artist`/`Credit`, `descriptionurl`) was checked via `validate_metadata_record()`.
   - Strictly accepted **only `CC0`** (`278` images) and **`CC BY 4.0`** (`373` total `CC BY 4.0` including `SoilClass`); rejected `2,466` files with `SA`/`NC`/`ND`/`GFDL`, missing attribution, or unverified licenses.

---

## 3. Directory Structure (`ml/experiments/e5b2/data/`)

- `raw_downloads/` — Original downloaded archives and raw Wikimedia images
- `verified/non_plant/{soil_ground,hands_tools,environment,other_objects}/` — `651` RGB-verified JPEGs
- `rejected/` — `3` corrupt/extreme-aspect-ratio image files
- `duplicate_quarantine/` — `28` quarantined exact/near-duplicate files with retained provenance
- `splits/{train,val,test}/non_plant/{soil_ground,hands_tools,environment,other_objects}/` — Source/author-isolated splits (`326` train, `163` val, `162` test)
- `stress_test/` — Reserved directory for borderline/partial-leaf stress sets

---

## 4. Verification Commands

```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_non_plant_pipeline.py
ml\.venv\Scripts\python.exe ml\experiments\e5b2\non_plant_pipeline.py
```

- **Unit Tests:** `4/4` passed (`0.046s`).
- **Pipeline Run:** Exited with code `0` (`NON_PLANT_PIPELINE_DONE`).
