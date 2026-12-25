# E6.2 — Field Visit Execution Plan (2-Farm Pilot -> >= 5-Farm Expansion)

## 1. Pre-Visit Preparation
- Confirm prior farmer permission (`07_FARMER_FIELD_VISIT_CALL_SCRIPT.md`).
- Prepare offline printed consent forms (`farmer_consent_form.md`), visit logs (`field_visit_form.md`), and charged smartphones with native camera filters disabled.
- Verify external local storage directory (`<data-dir>`) outside Git.

## 2. Two-Farm Pilot First
- Execute initial visits on **2 independent farms** (e.g., 1 Cotton-focused farm in Vadodara/Bharuch, 1 Groundnut/mixed farm in Bharuch/Anand).
- Collect a small pilot batch (~20–30 images/farm), run `audit_collection.py`, and fix any metadata, consent, or photography workflow issues **before** expanding to `>= 5` farms.

## 3. On-Farm Workflow
1. Obtain & record voluntary consent (`consent_status = verified`).
2. Register `FARM_GJ_XXX` in `farm_registry.csv` (no PII).
3. Capture Cotton/Groundnut (healthy, early, advanced, upper/lower surfaces), other local crops, soil/backgrounds, and unknown symptoms per `FIELD_PHOTOGRAPHY_GUIDE.md`.
4. Log capture context in `field_visit_form.md`.
5. Transfer unmodified originals to `<data-dir>/raw/<farm_id>/` and create encrypted offline backup.
6. Run `audit_collection.py --data-dir "<data-dir>" --output "<report-dir>"` at end of visit.
7. Submit eligible `pending` cases to blinded expert review (`10_EXPERT_REVIEW_REQUEST.md`).
8. Follow up with farmer only if consent withdrawal or clarification is needed; never promise AI diagnosis.
