# Blinded Expert Review Workflow

1. **Source Manifest:** Use [blinded_expert_review_cases.csv](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv) (`20` cases) plus newly collected field cases where `consent_status = verified`.
2. **Stage 1 — Blinded Independent Assessment:**
   - Provide only `case_id`, `crop`, `image_path`, and field context (`lighting_condition`, `background_type`, `growth_stage`). **Withhold AI prediction, confidence, and V2 rejection status.**
   - Reviewer completes `forms/expert_review_form.md`: crop correctness, visual diagnosis (or `unknown_unresolved`), severity, confidence (`low/medium/high`), whether lab/field confirmation is needed, and whether AI should abstain.
3. **Stage 2 — Unblinded Comparison & Multi-Reviewer Adjudication:**
   - Compare independent expert label against the preserved AI output in a separate unblinded sheet.
   - If two experts disagree, set `expert_review_status = disagreement`, record both opinions, and escalate to a senior pathologist (`adjudication_decision`, `adjudication_notes`).
4. **Privacy & Honesty Rules:**
   - Store reviewer identities offline; publish only pseudonymous IDs (`EXP_REV_01`) and general role/qualifications.
   - Unreviewed cases must remain `expert_review_status = pending`. Never fabricate expert feedback.
