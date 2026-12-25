# Field Collection Protocol (Gujarat)

**Date:** 2026-12-25  
**Scope:** Independent multi-farm data collection for E6 validation.

## 1. Non-Negotiable Rules
1. **External Storage Only:** Store raw photographs and consent forms in a configured local directory outside the Git repository (`--data-dir`). Never commit private farmer photos or PII.
2. **Pseudonymous IDs Only:** Assign `farm_id` (`FARM_GJ_001`, ...), `anonymized_farm_code`, `village_code`, and `collector_id`. Never record farmer names, phone numbers, Aadhaar numbers, or residential addresses in registry or metadata CSVs.
3. **Farm-Level Isolation:** All images from one `farm_id` / `farm_group_id` must share a single `dataset_partition` (for E6 unseen-farm validation, keep all independent farms in `field_holdout`). Never split one farm across evaluation partitions.
4. **Original Image Preservation:** Keep original smartphone JPEGs/PNGs unmodified (no cropping, filters, resizing, or EXIF stripping).
5. **Suspected vs. Confirmed Separation:** Field collectors record `suspected_condition`; only qualified experts update `expert_confirmed_label` and `expert_review_status`.

## 2. Standard Operating Sequence
1. Explain participation and obtain voluntary consent (`forms/farmer_consent_form.md`) before taking any photo.
2. Register the farm in `farm_registry.csv` (`FARM_REGISTRY_TEMPLATE.csv`).
3. Capture diverse photographs following `FIELD_PHOTOGRAPHY_GUIDE.md` and log session context in `forms/field_visit_form.md`.
4. Transfer unmodified images into `<data-dir>/raw/<farm_id>/` and populate `image_metadata.csv` (`IMAGE_METADATA_TEMPLATE.csv`) + `unknown_cases.csv` if applicable.
5. Run `python ml/experiments/e6_field_collection/audit_collection.py --data-dir "<data-dir>" --output "<report-dir>"` (read-only).
6. Resolve flagged duplicates, missing metadata, or consent gaps without silently deleting files.
7. Submit eligible cases for blinded expert review (`EXPERT_REVIEW_WORKFLOW.md`).
