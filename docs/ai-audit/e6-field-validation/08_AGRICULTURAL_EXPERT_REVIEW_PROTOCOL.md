# E6.8 — Agricultural Expert Review Protocol (Blinded)

**Date:** 2026-12-25  
**Status:** **PROTOCOL & BLINDED PACKAGE READY — HUMAN REVIEW PENDING**

---

## 1. Objective & Non-Simulation Rule

Obtain independent agricultural assessment of V2 reliability pipeline predictions, abstentions, and recommendation safety from qualified human reviewers (plant pathologists, agricultural university faculty, or Krishi Vigyan Kendra / agricultural extension officers).

No simulated expert names, credentials, signatures, or approvals are generated in this protocol.

---

## 2. Blinded Review Package

- **Case Manifest:** [blinded_expert_review_cases.csv](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv) (`20` stratified Cotton and Groundnut test cases, covering accepted correct predictions, accepted misclassifications, and V2 gate/OOD rejections).
- **Blinding Rule:** Reviewers receive ONLY `case_id`, `crop`, `image_path`, `source_dataset`, and `dataset_split` during Phase 1 independent assessment. AI predictions, calibrated confidences, and V2 rejection reasons are withheld until after the reviewer records:
  1. `expert_crop_correct` (`YES` / `NO` / `UNCERTAIN`)
  2. `expert_diagnosis` (free-text / class label)
  3. `expert_severity` (`NONE` / `LOW` / `MEDIUM` / `HIGH` / `UNCERTAIN`)
  4. `expert_should_abstain` (`YES` / `NO`)
  5. `expert_needs_lab_confirmation` (`YES` / `NO`)
  6. `expert_notes`

---

## 3. Recommendation Safety Checklist (Separate from Classifier)

During unblinded Phase 2 review, experts also evaluate Member 2's recommendation layer (kept separate from classifier confidence and V2 `severity: null`):
- Crop/disease mapping accuracy.
- Absence of automatic pesticide prescriptions or unverified chemical dosages.
- Appropriateness of withholding treatment guidance when V2 abstains (`requires_expert_review: true`).
- Local agronomic applicability and clarity of extension-officer escalation guidance.
