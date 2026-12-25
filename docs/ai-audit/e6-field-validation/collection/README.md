# E6.1 — Independent Field Data Collection Infrastructure (Gujarat)

**Program:** Smart Crop Health — Member 1 (AI/ML Engineering)  
**Scope:** Reproducible, privacy-conscious field data collection infrastructure for independent unseen-farm validation.  
**Current Readiness Status:** `INTERNAL TESTING ONLY` *(collection infrastructure ready; 0 real field images collected yet)*.

---

## Directory Structure

- `FIELD_COLLECTION_PROTOCOL.md` — End-to-end collection, farm-group isolation, and storage rules.
- `FARM_REGISTRY_TEMPLATE.csv` — Pseudonymous farm registry (no PII).
- `IMAGE_METADATA_TEMPLATE.csv` — Per-image provenance, quality, consent, and duplicate-group schema.
- `UNKNOWN_CASES_TEMPLATE.csv` — Dedicated template for unknown diseases, pests, nutrient deficiencies, and physical damage.
- `FIELD_PHOTOGRAPHY_GUIDE.md` — Practical field photography instructions for Gujarat farmers and collectors.
- `LABELING_GUIDELINES.md` — Allowed vocabulary, suspected vs. expert-confirmed separation.
- `EXPERT_REVIEW_WORKFLOW.md` — Blinded 20-case & field-case expert adjudication workflow.
- `COLLECTION_PROGRESS.md` — Target tracking (`200` Cotton, `160` Groundnut, `100` Other Crops, `100` Soil/Background, `30` Unknowns, `>= 5` Farms, `20` Expert-reviewed).
- `DATASET_ACCEPTANCE_RULES.md` — Eligibility states and quarantine/exclusion rules.
- `CONSENT_AND_PRIVACY_CHECKLIST.md` — Consent and PII safeguards.
- `forms/` — `farmer_consent_form.md`, `field_visit_form.md`, `expert_review_form.md`.
- `manifests/` — `collection_manifest_template.json`, `dataset_manifest_template.json`.
- Audit CLI Tool: `ml/experiments/e6_field_collection/audit_collection.py` (`--data-dir <dir> --output <out>`).

> **Storage Rule:** Actual farmer photographs and signed paper/digital consent records must be stored in a separately configured, access-controlled local directory **outside** this Git repository.
