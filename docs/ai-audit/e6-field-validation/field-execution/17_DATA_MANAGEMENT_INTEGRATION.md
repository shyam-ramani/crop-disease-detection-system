# E6.2 — Data Management Integration with E6.1 Tooling

All field-execution records use the **exact** E6.1 schemas under `docs/ai-audit/e6-field-validation/collection/` (`FARM_REGISTRY_TEMPLATE.csv`, `IMAGE_METADATA_TEMPLATE.csv`, `UNKNOWN_CASES_TEMPLATE.csv`) and are audited read-only by `ml/experiments/e6_field_collection/audit_collection.py`.

## 1. Recommended External Folder Structure (Outside Git)
```text
<EXTERNAL_DATA_DIR>/
├── farm_registry.csv
├── image_metadata.csv
├── unknown_cases.csv
├── raw/
│   ├── FARM_GJ_001/
│   │   ├── IMG_GJ_0001.jpg
│   │   └── IMG_GJ_0002.jpg
│   └── FARM_GJ_002/
└── audit_reports/   # --output target for audit_collection.py
```

## 2. Synthetic Example Metadata Entries (Synthetic Only — Never Insert into Live Registry)
- **Cotton (Known):** `IMG_SYN_101,FARM_SYN_01,FG_SYN_01,raw/FARM_SYN_01/IMG_SYN_101.jpg,cotton,leaf,bacterial_blight,,pending,known,2026-12-25,vegetative,bright_sunlight,dark_soil,smartphone_android,close_up,top_down,pending_audit,pending_audit,pending_audit,verified,COL_01,,,field_holdout,Synthetic example`
- **Unknown Groundnut:** `IMG_SYN_102,FARM_SYN_01,FG_SYN_01,raw/FARM_SYN_01/IMG_SYN_102.jpg,groundnut,leaf,unusual_necrosis,,pending,suspected_unknown,2026-12-25,flowering,cloudy,red_soil,smartphone_android,close_up,angled,pending_audit,pending_audit,pending_audit,verified,COL_01,,,field_holdout,Synthetic example`

## 3. Strict Partition Separation
Maintain separate tracking for: (a) Public benchmarks (`E1`–`E5-B2` `test`), (b) Independent Gujarat field photos (`field_holdout`), (c) Synthetic test fixtures, (d) Unknown-condition photos, and (e) Expert-reviewed cases. Never split a single `farm_id` across partitions.
