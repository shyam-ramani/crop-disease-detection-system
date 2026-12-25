# E6.2 — Unknown Disease & Non-Target Pathology Field Collection Plan

**Target:** `30` independent unknown-condition cases outside the frozen **10 Cotton** and **8 Groundnut** classes.

## 1. Target Unknown Categories
1. Unusual leaf spots/blights not matching supported classes.
2. Unrecognized pest damage (chewing, mining, sucking pests outside Cotton Jassids).
3. Nutrient disorders not covered (e.g., Cotton micronutrient deficiencies; Groundnut disorders distinct from `nutrition_deficiency`).
4. Abiotic/environmental stress (waterlogging, sunscald, herbicide drift outside Cotton `herbicide_growth_damage`).
5. Physical/mechanical leaf damage (hail, wind tearing, implement damage).
6. Mixed/co-occurring infections or visually ambiguous symptoms.

## 2. Labeling & Separation Rules
- Log every case in `UNKNOWN_CASES_TEMPLATE.csv` and `IMAGE_METADATA_TEMPLATE.csv` with `disease_known_status = suspected_unknown`.
- **Never** force an unusual symptom into an existing supported class.
- **Expert Verification:** Only an agricultural expert may confirm `disease_known_status = confirmed_unknown` (`expert_confirmed_label = unknown_unresolved` if unidentifiable visually) or reclassify it into a supported class if recognized.
- **Evaluation:** Run on the frozen V2 OOD detector (`threshold_val95`) without tuning thresholds; report post-gate OOD rejection rate honestly.
