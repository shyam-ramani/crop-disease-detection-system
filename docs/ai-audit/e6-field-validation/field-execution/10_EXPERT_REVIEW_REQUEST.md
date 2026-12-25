# E6.2 — Formal Expert Review Request & Package Specification

1. **Package Contents Provided to Reviewer:**
   - [blinded_expert_review_cases.csv](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv) (`20` cases: `EXP_COTTON_01..10`, `EXP_GROUNDNUT_01..10`, with AI output withheld).
   - [expert_review_form.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/e6-field-validation/collection/forms/expert_review_form.md).
   - Separately (for Phase 2 only): Generic FastAPI recommendation strings (`TREATMENT`, `IRRIGATION`, `MONITORING`) for agronomic safety review.
2. **Six Required Reviewer Assessments per Case:**
   1. Crop identification correctness (`Yes` / `No` / `Uncertain`).
   2. Independent visual diagnosis (or `unknown_unresolved`).
   3. Reviewer confidence (`High` / `Medium` / `Low`).
   4. Whether laboratory or field confirmation is required (`Yes` / `No`).
   5. Whether the AI system should abstain (`Yes` / `No`).
   6. Phase 2 only: Agronomic appropriateness of recommendation text.
3. **Adjudication Rule:** Where >= 2 experts disagree, record `expert_review_status = disagreement` and escalate to a senior plant pathologist for `adjudication_decision`.
