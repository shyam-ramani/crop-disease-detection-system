# Phase 9 — Initial audit

For: the project lead, the AI team and future reviewers. Date: 26 December 2026. Written before any Phase 9 code.

**Key finding: the forms, table rules and tools for a field study mostly exist. The evidence does not. There are 0 farms, 0 Gujarat photos,
0 real sensor readings, 0 named experts and 0 signed decisions. We therefore do not know how any part of the system works in Gujarat.**

Every number on this page was counted again from the files on 26 December 2026, unless a line says otherwise.

## State at the start

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Working tree | 0 staged, 20 modified, 349 untracked files, 0 stashes. All of it is earlier work and stays |
| Model and data checksums | 52 of 52 match the record of the earlier phases |
| Safety record for this phase | Checksums of 744 project files, compared again at the end |
| V1 and V2 | V1 is the default. V2 is off |
| Tests | Pipeline 177, older ML tests 300, AI service 842 passed and 2 skipped (results of Phase 8) |

**The "Member 1 Final Master Development Roadmap" was not found**, neither in the repository nor by name in the document folders of this computer.
We used the task text, [the software roadmap](../../FINAL_SOFTWARE_REMAINING_ROADMAP.md), [the team dashboard](../../TEAM_WORK_DASHBOARD.md) and
[the older AI roadmap](../../ai-audit/12_FINAL_IMPLEMENTATION_ROADMAP.md).

Reports read: the AI audit and field validation folders, the reliability folders (Phase 1), knowledge base (Phase 2), approvals (Phase 3) and
Phases 5 to 8. Phase 4 is IoT software and was postponed, so it has no Member 1 report.

## 1. Validation tools that exist

| Need | Tool or document | State |
| --- | --- | --- |
| Tables for farms, consent, photos, experts, laboratory samples | [field_schema.json](../../../ml/experiments/e6_field_collection/field_schema.json) 1.2.0 and [field_dataset.py](../../../ml/experiments/e6_field_collection/field_dataset.py) | Tested. Refuses missing consent, wrong labels, copies and split farms |
| Reviews without seeing the model's answer | [expert_review.py](../../../ml/experiments/e6_field_collection/expert_review.py) | Tested. Also lists disagreements and Cohen's kappa |
| Test farms kept apart | [check_source_separation.py](../../../ml/experiments/e6_field_collection/check_source_separation.py) | Tested |
| V1 on wrong and poor photos | [evaluate_photo_set.py](../../../ml/evaluation/evaluate_photo_set.py) | Tested. Asks V1 exactly as the service does |
| Results per class, calibration, comparison, model approval | [ml/pipeline](../../../ml/pipeline) (Phase 8) | Tested |
| Knowledge base rules | [validate_kb.py](../../../ml/knowledge_base/validation/validate_kb.py) | 38 entries, 67 sources, 0 errors |
| Sensor messages and disease rules | Phase 6 and 7 code in `ai-service` | Tested with made-up readings only |
| Forms and guides | [Field collection](../../agricultural-intelligence/field-collection/README.md), [expert workflow](../../agricultural-intelligence/expert-validation/EXPERT_VALIDATION_WORKFLOW.md), [approvals](../../agricultural-intelligence/phase-3-approvals/PHASE_3_COMPLETION_REPORT.md) | Drafts. None is approved |

**What is missing in the software:**

| Gap | Why it matters |
| --- | --- |
| No record of one complete observation | The photo table has no time, state, field, observer role, capture method, data origin or sensor link |
| An approval is only a text entry | The knowledge base accepts a tracker row with a record number. Nobody can check who wrote it |
| No rule for an expired or outdated review | If the text changes after an approval, no program notices |
| No link between sensor history and a confirmed disease | A risk rule can never be tested |
| No common list of approval steps | One finished part could be mistaken for a finished validation |
| No comparison method for grouped farms | Simple tests treat ten plants of one farm as ten independent facts |

## 2 and 3. Model classes

| Cotton (10) | Groundnut (8) |
| --- | --- |
| Alternaria leaf spot, bacterial blight, curl virus, Fusarium wilt, healthy, herbicide growth damage, leafhopper (jassids), leaf reddening, leaf variegation, Verticillium wilt | Alternaria leaf spot, early leaf spot, healthy, late leaf spot, early and late leaf spot combined, nutrition deficiency, rosette virus, rust |

Four classes do not name one clear disease:

| Class | Problem |
| --- | --- |
| Leaf variegation | The dataset does not define the label. The cause is unknown |
| Nutrition deficiency | The label does not say which nutrient is missing |
| Early and late leaf spot combined | The photo label does not separate the two |
| Rosette virus | Our sources do not confirm the disease in India. The service holds this label back |

## 4 and 5. Dataset origins and licences

| Dataset | Photos in V1 / V2 | Origin (source says) | Licence of the page | Licence of the article |
| --- | --- | --- | --- | --- |
| Cotton SAR-CLD-2024 | 2,132 / 2,127 | Bangladesh | CC BY 4.0 | CC BY 4.0 |
| Cotton Ripon | 1,149 / 1,124 | Bangladesh | CC BY 4.0 | **CC BY-NC 4.0: conflict** |
| Groundnut 22p2vcbxfk | 3,058 / 3,058 | Karnataka, India | CC BY 4.0 | CC BY 4.0 |
| Groundnut Sasmal | 1,695 / 1,695 | West Bengal, India | CC BY 4.0 | **CC BY-NC-ND 4.0: conflict** |

- **No dataset comes from Gujarat.** "India" on a dataset page is not evidence for Gujarat.
- No dataset records farms, fields or plants.
- 8 of 10 cotton classes and 6 of 8 groundnut classes come from one source only. A model can learn the source instead of the disease.
- No licence was checked by a lawyer, and nothing is approved for commercial use. Details: [dataset inventory](../../agricultural-intelligence/commercial-readiness/01_COMMERCIAL_DATASET_INVENTORY.md).

## 6. Label conflicts

| Conflict | Size | State |
| --- | --- | --- |
| The same cotton photo in two disease folders | 30 photos, 60 files: Alternaria and Verticillium 15, blight and Fusarium 5, blight and Verticillium 5, curl virus and healthy 5 | Open. V1 uses all 30, V2 none |
| Early leaf spot photos that look healthy | 33 test photos on which V1 says "healthy" | Open. [61 photos are packed for experts](../../ai-reliability/phase-1-remaining-validation/05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md), not sent |
| Rosette | 95 photos from West Bengal | Open. May show another virus |
| Leaf variegation | 116 photos from Bangladesh | Open |

No label was changed.

## 7. Model results so far

| | Cotton | Groundnut |
| --- | --- | --- |
| V1, own test photos, macro F1 | 0.9791 (492 photos) | 0.9402 (712) |
| V2 classifier, own test photos, macro F1 | 0.9713 (486) | 0.9420 (715) |
| Photos that neither model had learned from: V1 / V2 | 0.9594 / 0.9734 (82) | 0.9702 / 0.9655 (96) |

These are curated research photos from the same sources as the training photos. In other places, V1 was much weaker:

| Photos from other sources | V1 shows a name without a warning | Name agrees with the publisher's label |
| --- | --- | --- |
| Cotton, 58 photos, classes that V1 knows | 51 | **14 of 51** |
| Groundnut from Kenya, 500 photos, classes that V1 knows | 123 | **45 of 123** |

**V1 also names photos that it cannot judge:**

| Photos | Named without a warning |
| --- | --- |
| Other crops, known sources | 462 of 1,801 |
| Chilli, new source | 259 of 561 |
| Wrong crop chosen, known sources | 608 of 1,201 |
| Wrong crop chosen, new sources | 375 of 739 |
| Disease that V1 does not know | 111 of 181 |
| Real photos without a plant | **Never measured. No photos** |

Source: [guard trial](../../ai-reliability/crop-check-guard-trial/03_CROP_CHECK_GUARD_RESULTS.md). No expert has checked these labels.

## 8. Expert review

| Material | Reviewed |
| --- | --- |
| Knowledge base entries | 0 of 38 |
| Knowledge base questions | 0 of 30 |
| Practice package with 20 public photos | 0 of 20 |
| Early leaf spot package | 0 of 61 |
| Rules of Phases 6 and 7 | 0 of 8 |

No expert has been named or contacted.

## 9. Gujarat evidence

| Kind | Amount |
| --- | --- |
| Knowledge base entries with a source that names Gujarat | 19 of 38 |
| Of these, based on records from Gujarat fields | 7 |
| Photos, farms, sensor readings, confirmed disease cases | **0** |

Of 657 statements in the knowledge base, 146 have strong support. 20 conflict, 32 rest on sources that we could not read in full, and 25 have no source.

## 10 to 12. What is ready, and what is missing

| Step | Ready | Missing |
| --- | --- | --- |
| Research permission | [Request](../../agricultural-intelligence/phase-3-approvals/INSTITUTIONAL_APPROVAL_REQUEST.md) as a draft | **Permission.** Not requested |
| Farmer consent | Form 1.2 in English and Gujarati, marked as a draft | Approval by the institution and a lawyer |
| Photographer agreement | Draft | Approval |
| Experts | Forms and workflow | Names, checked credentials, an agreed review policy |
| Laboratory | [Requirements](../../agricultural-intelligence/phase-3-approvals/LABORATORY_COLLABORATION_REQUIREMENTS.md) | A laboratory |
| Private storage | Rules and an `init` command | Encrypted folder, backup, access log |
| Field data | Tables and checks | All data |
| Limits for a good result | [Proposals](../../ai-reliability/generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md) for a crop check | Agreement. For disease names no limit is proposed |

## 13. What depends on Member 2

Read only; nothing was changed.

| Need | Backend today |
| --- | --- |
| Proof of who approved | Login with the roles `FARMER`, `AGRONOMIST` and `ADMIN`. No checked credentials, no review record, no audit log |
| State and district of a farm | Missing. There is a free place name and exact coordinates |
| Field, plant, growth stage at the time of a photo | Missing |
| Consent reference | Missing |
| Sensor history with calibration, unit, origin and arrival time | Missing. Only value and time are stored |

## 14. Blockers

| # | Blocker | Who can remove it |
| --- | --- | --- |
| 1 | No permission to collect | Project lead, institution |
| 2 | Consent form not approved | Institution, lawyer |
| 3 | No qualified reviewers, and no agreed review policy | Project lead |
| 4 | No agreed limits for a good result | Project lead, experts |
| 5 | V1 has no protection against wrong photos | Project lead decides |
| 6 | Approvals cannot be tied to a real person | Member 2, after the project lead's yes |
| 7 | Two licence conflicts | Dataset authors, lawyer |
| 8 | No farm in any training record, so "works on new farms" cannot be claimed | New data |

## Older documents that must not be followed

| Document | Problem | Use instead |
| --- | --- | --- |
| [Older expert protocol](../../ai-audit/e6-field-validation/08_AGRICULTURAL_EXPERT_REVIEW_PROTOCOL.md) and task MED-2 | Send a list that contains the published answers and folder names with the disease | [Blinded package](../../agricultural-intelligence/phase-3-approvals/BLINDED_EXPERT_TRIAL_PACKAGE.md) |
| [Older consent kit](../../ai-audit/e6-field-validation/collection/README.md) | Tells farmers "not commercial sale", which is no longer certain | [Form 1.2](../../agricultural-intelligence/field-collection/FARMER_CONSENT_FORM.md), after approval |
| [Older validation plan](../../ai-audit/16_REAL_WORLD_VALIDATION_PLAN.md) | Accepts spoken permission and labels by the two team members, and stores photos in the project folder | The Phase 9 pages |
| Task MED-1 | Names the folder `ml/datasets/field/` | A private folder outside Git |
| Several pages | Name different numbers of photos and farms as targets | [Sampling](09_STATISTICAL_ANALYSIS_PLAN.md): all numbers are provisional |

We did not change these documents.

## Decisions from this audit

1. Build `ml/field_validation/` as a layer above the existing tools. Reuse them and change none.
2. Keep the photo tables as they are. Add five tables: observations, field surveys, reviewers, reviews and sensor history. (Corrected on 27 December:
   the survey table was added during the work, because a field without the disease must be recorded too.)
3. An approval counts only if a login system confirms it. Today none can, so nothing can become approved.
4. No reviewer number, sample size or limit is set by the program. Empty decisions keep a step closed.
5. Test only with made-up data, marked as such. Nothing is collected, sent or trained.
