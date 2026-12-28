# Phase 2 — Cleaning & Quarantine Pipeline Report

**Generated (UTC):** 2026-12-28T07:30:07+00:00  
**Conservation check:** `12,927 = 11,107 active + 1,820 quarantined` (**PASS**)

- **Raw datasets modified:** None
- **Silent relabelling:** None
- **Locked split modified:** None

## Active Cleaned Pool
| Role | Count | Blur <50 Flagged (kept) |
|---|---:|---:|
| `familiar_test` | 1,116 | 1 |
| `names_only_test` | 356 | 0 |
| `non_leaf_test` | 134 | 2 |
| `other_crop_test` | 2,398 | 0 |
| `train` | 4,320 | 0 |
| `two_condition_test` | 170 | 0 |
| `unknown_test` | 340 | 0 |
| `unseen_test` | 1,309 | 0 |
| `val` | 964 | 1 |

## Quarantine Breakdown by Category
| Category | Count |
|---|---:|
| `NEAR_DUPLICATE_OR_LEAKAGE_BUFFER` | 902 |
| `OVERLAPPING_COMBINED_CLASS` | 432 |
| `EARLIER_PREP_EXCLUSION` | 241 |
| `SERIES_GAP_BUFFER` | 173 |
| `CONFLICTING_LABEL` | 68 |
| `CORRUPT_OR_MISSING_FILE` | 2 |
| `EXACT_DUPLICATE` | 2 |

## Generated Artifacts
- `data/cleaned_manifest.csv` (`sha256`: `d422f850f2242333...`)
- `data/quarantine_manifest.csv` (`sha256`: `a696a037eb146d0f...`)
- `data/original_to_cleaned_map.csv` (`sha256`: `baf618df79da6028...`)
- `reports/cleaning_audit_log.json`
