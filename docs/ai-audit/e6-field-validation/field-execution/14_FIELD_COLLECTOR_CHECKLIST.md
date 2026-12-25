# E6.2 — Field Collector Pre/During/Post-Visit Checklist

- **Pre-Visit:**
  - [ ] Prior farmer permission confirmed (`07_FARMER_FIELD_VISIT_CALL_SCRIPT.md`).
  - [ ] Printed consent forms (`farmer_consent_form.md`) & visit logs (`field_visit_form.md`).
  - [ ] Camera filters / beauty mode / AI scene optimizer **disabled**.
- **On-Farm:**
  - [ ] Voluntary consent signed/recorded **before** taking any photo (`consent_status = verified`).
  - [ ] Unique `FARM_GJ_XXX` assigned; zero PII in digital metadata.
  - [ ] Captured healthy controls, diseased leaves (upper/lower, early/late), other crops, soil/backgrounds, and unknown symptoms.
  - [ ] No faces, IDs, or number plates in frame; zero pesticide advice given.
- **Post-Visit:**
  - [ ] Original unmodified images copied to `<data-dir>/raw/<farm_id>/` + encrypted backup.
  - [ ] `farm_registry.csv`, `image_metadata.csv`, and `unknown_cases.csv` updated.
  - [ ] Read-only audit run: `audit_collection.py --data-dir "<data-dir>" --output "<out>"` with `0` consent/PII/partition errors.
