# Phase 2 completion report: field collection and expert validation

For the project team. 26 December 2026, branch `phase-2-field-validation`, uncommitted.

> **Updated by Phase 3.** The consent form, table layout, calendar and 20-photo package have changed since this report. See the [Phase 3 report](phase-3-approvals/PHASE_3_COMPLETION_REPORT.md).

**The preparation is complete. The collection has not started.** No farmer, expert or laboratory has been contacted, no photo has been collected, and no entry is expert approved.

This is Member 1's Phase 2. The reports in `docs/phase-2/` belong to a different, earlier phase.

## Acceptance criteria

| No. | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Collection process documented | Met | [Plan](field-collection/GUJARAT_FIELD_COLLECTION_PLAN.md), [collection guide](field-collection/README.md) |
| 2 | Expert review workflow ready | Met | [Workflow](expert-validation/EXPERT_VALIDATION_WORKFLOW.md), [forms](expert-validation/REVIEWER_FORMS.md), trackers for 24 questions and 38 entries |
| 3 | Consent requirements explicit | Met as drafts; the institution must approve them | [Requirements](field-collection/CONSENT_AND_DATA_USE_REQUIREMENTS.md), [form](field-collection/FARMER_CONSENT_FORM.md) |
| 4 | Dataset schema validated | Met with generated data | [Specification](field-collection/DATASET_METADATA_SPECIFICATION.md) |
| 5 | Quality checks reproducible | Met | [Quality report](field-collection/DATA_QUALITY_VALIDATION_REPORT.md) |
| 6 | No fabricated field data | Met | Every table in the package has headings only, and a test checks this |
| 7 | No unapproved entry marked approved | Met | 0 of 38 approved, and a test checks this |
| 8 | Models and Member 2's work unchanged | Met | File fingerprints match the start of the phase |
| 9 | Tests pass, or skips explained | Met | Below |
| 10 | Human blockers listed | Met | Below |

## Decisions to confirm

- **Grey mildew.** The request listed it under groundnut. Our sources describe it only on cotton, so the plan uses cotton.
- **Bud necrosis needs a laboratory.** Without one, no photo of the first priority can be confirmed or used for training.
- **Timing.** The main season starts with sowing in June. January to May is for approvals and a small pilot.

## Tests

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| ML: field tools | 75 | 0 | 0 |
| ML: knowledge base and trackers | 59 | 0 | 0 |
| ML: other experiments | 73 | 0 | 0 |
| AI service | 152 | 2 | 0 |
| Backend | 127 | 0 | 0 |
| Frontend | 7 | 0 | 0 |

ML has 207 in total, up from 131. The 2 skips need permission to create symlinks and a GPU build, which this PC's AI service environment does not have. Knowledge base validator: 38 entries, 67 sources, 0 errors.

## Files

**Created**

| Place | Files |
| --- | --- |
| `ml/experiments/e6_field_collection/` | `field_schema.json`, `field_dataset.py`, `expert_review.py`, `test_field_dataset.py` |
| `ml/knowledge_base/validation/` | `test_expert_validation.py` |
| `docs/agricultural-intelligence/field-collection/` | Collection plan, consent requirements, farmer consent form, collector agreement, dataset specification, quality report, and 8 templates |
| `docs/agricultural-intelligence/expert-validation/` | Workflow, reviewer forms, question tracker, entry tracker |
| `docs/agricultural-intelligence/` | This report |

**Modified**

| File | Change |
| --- | --- |
| `ml/experiments/e6_field_collection/audit_collection.py` | No longer accepts rejected, disputed or unreviewed labels; reads Excel's CSV format |
| `field-collection/README.md`, `EXPERT_LABELLING_GUIDE.md` | Match the new tools, forms and blinded package |

## Blockers that need people

| Blocker | What it stops | Who |
| --- | --- | --- |
| The institution has not approved the consent form | Any photo | Project lead |
| A Gujarati speaker has not checked the translation | Use of the form | Project lead |
| Contact person, licence, retention period and commercial plans are undecided | The final form | Project lead |
| No expert has been named | Labels and all approvals | Project lead |
| No laboratory has agreed | Confirming bud necrosis and other viruses | Project lead, with the expert |
| No farms have agreed | Collection | Project lead, through a KVK |
| Licence conflict on two public photo datasets | Commercial use of V1 and V2 | Project lead |
| Backend can show rosette as verified when V2 is on | Turning on V2 | Member 2 |

## Recommended next phase

**Phase 3: approvals and a two-farm pilot.**

1. Approve the consent form, and agree on one expert and one laboratory.
2. Send the expert the blinded package of 20 public photos as a trial.
3. Collect about 10 plants on each of 2 farms, and run every check.
4. Correct the photo limits and forms before the main season in June 2027.

No model training belongs in that phase.
