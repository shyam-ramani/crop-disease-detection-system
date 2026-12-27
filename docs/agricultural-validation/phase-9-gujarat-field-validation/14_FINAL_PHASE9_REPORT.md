# Phase 9 — Final report

For: the project lead and the project team. Date: 27 December 2026.

**Status: `VALIDATION_READINESS_COMPLETE`. The method, the forms and the software for a field study are ready. The field study itself is blocked.**

**A finished method is not a validated product. No expert has approved anything, no photo comes from a Gujarat field, and nobody knows how well the
system works there.**

## Four separate answers

None of these follows from another, and none follows from working software. The program reports today:

| Question | Answer |
| --- | --- |
| `expert_approval` | 0 of 38 knowledge base entries, 0 of 5 risk rules, 0 of 3 weather descriptions |
| `gujarat_field_data` | NONE |
| `model_validation_in_gujarat` | NOT_DONE |
| `field_collection` | BLOCKED |
| `production_release` | BLOCKED |

## What exists now

| Part | Where |
| --- | --- |
| Rules for experts, farm visits, consent, photos, tests, sensors and statistics | Pages [02](02_EXPERT_REVIEW_PROTOCOL.md) to [09](09_STATISTICAL_ANALYSIS_PLAN.md) |
| Review record of all 38 knowledge base entries | [Page 07](07_KNOWLEDGE_BASE_REVIEW.md) and its [table](07_KNOWLEDGE_BASE_REVIEW_RECORDS.csv) |
| Five empty tables with strict rules | [Page 10](10_FIELD_DATA_SCHEMA.md) |
| Program with 12 commands. None collects, approves or deploys | [ml/field_validation](../../../ml/field_validation) |
| Five approval gates with 29 items | Below |
| Needs for a login, storage and sensor history | [Page 12](12_MEMBER_2_INTEGRATION_HANDOFF.md) |

## Main findings

1. **No signature can be checked today.** A text file cannot prove who approved something. The program therefore refuses every approval until a
   login system confirms it.
2. **V1 names photos that it cannot judge**, for example 320 of 616 groundnut photos that were sent as cotton. Photos without a plant were never measured.
3. V1 and V2 can never be shown to "work on new farms", because their training records name no farm.
4. 19 of 38 entries have no evidence from Gujarat, 18 hold a statement without a source, and 12 have sources that contradict each other.
5. No source gives a duration for any disease rule. The program compares later, but never creates a limit or a risk level.
6. In the backend, an `AGRONOMIST` account can see farmers' names, phone numbers, coordinates and the model's answer. **No reviewer should get this role.**
7. Two older pages contradict today's rules: one accepts spoken permission, one sends experts a list with the answers. The
   [audit](01_INITIAL_AUDIT.md#older-documents-that-must-not-be-followed) lists them.

## The five gates

A gate opens only if **every** item is signed by a person with the right to do so, is backed by data and meets its agreed limits. If one item is
missing, production stays blocked. The program sets no limits and has no command to approve.

### Gate 1: Research and data permissions — BLOCKED

| Item | What must be true | Missing |
| --- | --- | --- |
| `collection_permission` | The institution allows the collection in the named districts | signature |
| `farmer_consent` | Every farm has a valid signed consent | field data, proof from the data, signature |
| `image_use_permission` | Every photo may be used for this test | field data, proof from the data, signature |
| `training_use_permission` | It is settled whether photos may be used for training, and for which ones | signature |
| `licence_review` | A qualified person settled the open licence questions of the older photo sets | signature |

### Gate 2: Expert validation — BLOCKED

| Item | What must be true | Missing |
| --- | --- | --- |
| `reviewer_qualification` | Qualified reviewers are named and their credentials were checked | proof from the data, signature |
| `disease_label_review` | Every label used in the test has valid expert approvals | field data, proof from the data, signature |
| `knowledge_base_review` | Every knowledge base entry in the scope of the release is approved | proof from the data, signature |
| `disagreement_resolution` | Every disagreement is settled by a person who had not reviewed the case | field data, proof from the data, signature |
| `geographic_scope_approval` | Experts approved the districts for which the results may be used | signature |

### Gate 3: Model evaluation — BLOCKED

| Item | What must be true | Missing |
| --- | --- | --- |
| `independent_test_data` | The test photos were not used to train or tune the model | field data, proof from the data, signature |
| `leakage_review` | No plant, visit, farm or near copy is in more than one part | field data, proof from the data, signature |
| `per_class_performance` | Each class meets its agreed limit | field data, agreed limits, signature |
| `calibration` | The confidence meets its agreed limit | field data, agreed limits, signature |
| `wrong_crop_rejection` | Photos of the wrong crop meet the agreed limit | field data, agreed limits, signature |
| `unknown_disease_behaviour` | Unknown diseases meet the agreed limit | field data, agreed limits, signature |
| `robustness` | Phones, light, backgrounds, stages and severity meet the agreed limits | field data, agreed limits, signature |

### Gate 4: Field validation — BLOCKED

| Item | What must be true | Missing |
| --- | --- | --- |
| `independent_farms` | Enough unrelated farms, as agreed | field data, agreed limits, signature |
| `crop_coverage` | Both crops, or a release for one crop only | field data, agreed limits, signature |
| `disease_coverage` | Enough plants for every class in the scope, as agreed | field data, agreed limits, signature |
| `geographic_coverage` | Enough districts, as agreed | field data, agreed limits, signature |
| `seasonal_limitations` | The seasons that were covered, and those that were not, are written down | field data, signature |
| `statistical_analysis` | The analysis followed the plan that was fixed before the test | field data, signature |

### Gate 5: Project approval — BLOCKED

| Item | What must be true | Missing |
| --- | --- | --- |
| `authorised_approver` | A named person has the right to approve | signature |
| `documented_decision` | The decision and its reasons are written down | field data, named model and place, signature |
| `approved_model_version` | The approved file is exactly the file that was tested | field data, proof from the data, signature |
| `approved_use_case` | What the model may be used for | signature |
| `approved_geographic_scope` | Where it may be used | signature |
| `release_limitations` | What users must be told | signature |

## Acceptance criteria

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Initial audit | Met | [Page 01](01_INITIAL_AUDIT.md) |
| 2 | Expert review protocol | Met | [Page 02](02_EXPERT_REVIEW_PROTOCOL.md) |
| 3 | Reviewer qualifications | Met, as a proposal. The lead must confirm it | Page 02, section 1 |
| 4 | Disagreements | Met | Page 02, section 8 |
| 5 | Gujarat field protocol | Met | [Page 03](03_GUJARAT_FIELD_PROTOCOL.md) |
| 6 | Consent and governance | Met, as a draft. Institution and lawyer must approve it | [Page 04](04_CONSENT_AND_DATA_GOVERNANCE.md) |
| 7 | Image standards | Met | [Page 05](05_IMAGE_COLLECTION_STANDARD.md) |
| 8 | Sampling method | Met | [Page 09](09_STATISTICAL_ANALYSIS_PLAN.md), sections 2 and 3 |
| 9 | Statistical plan | Met, as provisional. A statistician should check it | Page 09 |
| 10 | Model validation method | Met | [Page 06](06_MODEL_VALIDATION_METHODOLOGY.md) |
| 11 | Wrong crops and unknown diseases | Met: 12 situations | Page 06, section 6 |
| 12 | Review framework for all 38 entries | Met | [Page 07](07_KNOWLEDGE_BASE_REVIEW.md) |
| 13 | Environmental validation | Met | [Page 08](08_ENVIRONMENTAL_AND_RISK_VALIDATION.md) |
| 14 | Field data schema | Met | [Page 10](10_FIELD_DATA_SCHEMA.md) |
| 15 | Test data and real data apart | Met | Page 10, section 2 |
| 16 | Approval gates | Met: built and tested | Above |
| 17 | Tests pass | Met | [Page 11](11_TEST_RESULTS.md) |
| 18 | Handoff to Member 2 | Met | [Page 12](12_MEMBER_2_INTEGRATION_HANDOFF.md) |
| 19 | V1 and V2 unchanged | Met | Page 11, section 6 |
| 20 | No false claim of validation or approval | Met | This page |
| 21 | Open real-world tasks written down | Met | Next section |

"Met" means that the method exists and was tested with made-up data. **It never means that the real work was done.**

## Real-world tasks that are still open

| # | Task | Who | Depends on |
| --- | --- | --- | --- |
| 1 | Give permission for the study and approve the consent form | Institution, lawyer | |
| 2 | Sign the review policy, name experts, check their credentials | Project lead | 1 |
| 3 | Decide on the login for signatures | Project lead, Member 2 | |
| 4 | Set up private storage with encryption, backup and access log | Data keeper | 1 |
| 5 | Settle the two licence conflicts | Dataset authors, lawyer | |
| 6 | Review the 38 entries, 5 disease rules and 3 weather descriptions. The 30 open questions come first | Experts | 2, 3 |
| 7 | Agree on limits, main questions and assumptions | Project lead, experts, statistician | 2 |
| 8 | Visit two farms as a pilot, and measure how alike plants of one farm are | Field team | 1 to 4 |
| 9 | Collect in the agreed number of farms and districts | Field team | 7, 8 |
| 10 | Label the photos blind, with a laboratory where needed | Experts, laboratory | 9 |
| 11 | Run the final test once, then decide | Project lead, experts | 3, 7, 10 |
| 12 | Record sensor histories beside field surveys | Later phase | Hardware |

No farmer, expert or author was contacted for this phase.

## What was not touched

V1 is the default and V2 is off. No model, class, limit, dataset, knowledge base entry or live setting was changed. No file of Member 2 was changed.
Nothing was collected, trained, published or deployed. Checks: [page 11](11_TEST_RESULTS.md), section 6.

## Next task in the roadmap

The "Member 1 Final Master Development Roadmap" that the task names **does not exist in the repository or in the personal folders of this computer**. The roadmaps that
do exist name these tasks for Member 1:

| Task | State |
| --- | --- |
| **P2-13 and MED-1: field photo collection** in the [status audit](../../FINAL_PROJECT_STATUS_AUDIT.md) and the [software roadmap](../../FINAL_SOFTWARE_REMAINING_ROADMAP.md) | **Next task.** Prepared by this phase, blocked by tasks 1 to 4 above |
| MED-2: blinded expert review, the AI cases | Prepared, blocked by task 2 |
| MED-4: more crops | Only after the field validation |
| HIGH-3: test environments | The packages were added in commit `e3f81f1`. A clean installation was not tried |

So the next step is a decision by people, not a program. If another roadmap file exists, please add it to the repository, so that this section can be checked.
