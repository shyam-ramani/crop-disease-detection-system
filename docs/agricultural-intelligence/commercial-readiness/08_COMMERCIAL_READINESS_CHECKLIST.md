# 08. Commercial readiness checklist

For the project lead. 26 December 2026.

> **Result: not ready.** Of 34 conditions, 5 are met, 5 are partly met and 24 are not met.

**Met** means that evidence exists today. **Partly** means that only a draft or part of the work exists. An unknown counts as **not met**.

## A. Decisions and ownership

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| A1 | Project lead has approved product development in writing | **Not met** | Project lead | Only "may become commercial" is recorded |
| A2 | Institution has approved product development | **Not met** | Institution | [Request](../phase-3-approvals/INSTITUTIONAL_APPROVAL_REQUEST.md) covers research only, and has not been sent |
| A3 | Ownership of code, models and data is agreed | **Not met** | Project lead, institution, lawyer | None recorded |
| A4 | Project code has a licence decision | **Not met** | Project lead, lawyer | README says "unspecified" |
| A5 | A lawyer has been appointed | **Not met** | Project lead | None recorded |

## B. Datasets

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| B1 | All present datasets are listed with their licence evidence | Met | Member 1 | [Inventory](01_COMMERCIAL_DATASET_INVENTORY.md) |
| B2 | Licence conflicts are resolved in writing | **Not met** | Authors, lawyer | Five open |
| B3 | At least one dataset is approved for each crop | **Not met** | Lawyer, project lead | 0 approved |
| B4 | Approved data covers every planned class | **Not met** | Member 1, experts | Six classes would have no photos |
| B5 | Approved Gujarat field data exists | **Not met** | Project lead, institution | No photos |
| B6 | Credit file is complete | **Not met** | Member 1 | Names exist only in reports |
| B7 | Dated copies of licence pages are stored | **Not met** | Data keeper | None in the project |
| B8 | Photos are checked for people and private details, for this use | **Not met** | Data keeper | Not done |

## C. Starting weights and models

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| C1 | History of V1, V2 and the experiments is known | Met | Member 1 | [Lineage audit](02_V1_V2_TRAINING_LINEAGE_AUDIT.md) |
| C2 | V1 and V2 are unchanged | Met | Member 1 | [Final report](09_FINAL_COMMERCIAL_READINESS_REPORT.md#checks-at-the-end) |
| C3 | ImageNet agreement has been read at its source | **Not met** | Member 1, lawyer | Page did not open |
| C4 | Starting weights are approved, or a decision to use none is made | **Not met** | Lawyer, project lead | Approved list is empty |

## D. Permissions

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| D1 | Five uses are separate in the forms | Met | Member 1 | [Gap register](07_PERMISSION_AND_LEGAL_GAP_REGISTER.md#are-the-five-uses-still-separate) |
| D2 | Forms are approved by the institution and a lawyer | Partly | Institution, lawyer | Drafts only |
| D3 | Farmers have allowed the exact step | **Not met** | Project lead | Nobody asked |
| D4 | Photographers and experts have allowed the exact step | **Not met** | Project lead | Nobody asked |
| D5 | Laboratory agreement allows the exact step | **Not met** | Project lead | No laboratory chosen |
| D6 | Withdrawal and deletion have been tested | Partly | Data keeper | Written plan only |

## E. Pipeline

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| E1 | Acceptance policy is written | Met | Member 1 | [Policy, draft](04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md) |
| E2 | Acceptance policy is approved | **Not met** | Project lead, lawyer | Draft |
| E3 | Pipeline is built and tested | Partly | Member 1, Member 2 | [Design](06_COMMERCIAL_TRAINING_PIPELINE_DESIGN.md) only |
| E4 | Commercial storage and access rights are separate | **Not met** | Data keeper, Member 2 | None |
| E5 | Field tool records every person's permission | Partly | Member 1 | Farmer's only |

## F. Evaluation and release

| # | Condition | Status | Responsible | Evidence |
| --- | --- | --- | --- | --- |
| F1 | Pass limits are agreed before testing | **Not met** | Experts, institution | None |
| F2 | Independent Gujarat test is complete | **Not met** | Experts, Member 1 | None |
| F3 | Knowledge entries are approved by an expert | **Not met** | Experts | 0 of 38 |
| F4 | Software licences are fully reviewed | Partly | Member 1, Member 2, lawyer | First scan only |
| F5 | App terms and user consent exist | **Not met** | Project lead, Member 2, lawyer | Not started |
| F6 | Approval to release and to sell is given | **Not met** | Institution, lawyer, project lead | None |

## What unlocks what

1. **Before asking authors, farmers or a laboratory anything:** the project lead's yes. For farmers, also approved forms.
2. **Before building the pipeline:** A1, A2 and E2.
3. **Before commercial training:** all of A to E.
4. **Before any sale:** every line on this page.
