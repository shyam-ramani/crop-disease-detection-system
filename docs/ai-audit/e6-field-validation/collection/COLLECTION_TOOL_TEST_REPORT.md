# E6.1 — Collection Tool Test Report (Synthetic Fixtures Only)

**Date:** 2026-12-25  
**Test Suite:** `ml/experiments/e6_field_collection/test_audit_collection.py`  
**Note:** All tests used **synthetic images only**. No real field images have been collected.

---

## 1. Pytest Results (`4 / 4 PASSED` in `1.28s`)

| Test Case | Synthetic Scenarios Verified | Status |
| :--- | :--- | :---: |
| `test_valid_and_unknown_disease_cases` | Valid Cotton image + confirmed `unknown_unresolved` case (`confirmed_unknown`), 0 metadata errors, all 8 output files created | **PASS** |
| `test_corrupt_image_and_missing_metadata` | Corrupt byte-stream JPEG (`corrupt_unreadable`) + unregistered image file (`pending_metadata`) | **PASS** |
| `test_exact_and_near_duplicate_detection_non_destructive` | Exact SHA-256 copy + re-encoded JPEG quality=60 near-duplicate (`dhash` Hamming `<= 6`); original files preserved untouched | **PASS** |
| `test_missing_consent_farm_invalid_crop_and_partition_conflict` | `consent_status=missing` (`consent_missing`), empty `farm_id` (`pending_metadata`), invalid `crop_type=banana` (`excluded_documented`), same `farm_id` across `part_a`/`part_b` (`farm_partition_conflicts`) | **PASS** |

## 2. CLI Verification (Synthetic Fixture)

Ran:
```bash
.\ai-service\venv\Scripts\python.exe ml\experiments\e6_field_collection\audit_collection.py --data-dir "<synthetic-dir>" --output "<synthetic-out>"
```
- Output: `total_images_scanned: 1`, `accepted_for_evaluation: 1`, `metadata_error_count: 0`, `quality_flag_count: 0`, all 8 reports written cleanly.
