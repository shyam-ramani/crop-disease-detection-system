# 8. Readiness for expert review

For the project lead, the data keeper and the experts. Version 1.3.0, 26 December 2026.

**The review package is ready to use, but no expert has been named or contacted, and nothing is approved.** All 30 questions and all 38 entry decisions are open.

## Four levels that must stay apart

| Level | Who | What it means | Recorded in | Now |
| --- | --- | --- | --- | --- |
| Research verification | The validator, from the sources | Independent sources agree on the cause and signs | `review_status` in the entry | 8 of 38 |
| Internal technical review | A team member who did not write the entry | The text matches the source and page given | Form 4 below | 0 of 38 |
| Expert review | A named, qualified person | The content is right for a stated area | Question tracker and Form 2 | 0 of 38 |
| Final approval | An expert decision with a signed record, entered by a developer | The entry may be shown | Entry tracker, then the entry file | 0 of 38 |

An internal review by the team is useful, but **it can never replace an expert**.

## What is ready

| Item | Where |
| --- | --- |
| 30 questions with the evidence and why an expert is needed | [Question list](../KNOWLEDGE_BASE_EXPERT_REVIEW_QUEUE.md) |
| Who should answer each question | [Workflow](../expert-validation/EXPERT_VALIDATION_WORKFLOW.md) |
| Answers, including a second reviewer and a final answer | [Question tracker](../expert-validation/EXPERT_QUESTION_TRACKER.csv) |
| One decision row for each entry | [Entry tracker](../expert-validation/KB_ENTRY_REVIEW_TRACKER.csv) |
| Reviewer details, entry decision, and settling a disagreement (Forms 1 to 3) | [Reviewer forms](../expert-validation/REVIEWER_FORMS.md) |
| Every claim with source and page | [Claim register](CLAIM_REGISTER.csv) |
| Invitation text, not sent | [Invitation package](../phase-3-approvals/EXPERT_INVITATION_PACKAGE.md) |

## Experts needed

| Expert | Main questions |
| --- | --- |
| Plant virologist, ideally with a laboratory | 1 to 3, 6, 13, 14, 18, 21, 23 |
| Plant pathologist, soil-borne diseases | 7, 9, 10, 22, 25 to 27 |
| Plant pathologist, leaf diseases and naming | 4, 8, 11, 12, 15, 17, 23, 24, 28, 29 |
| Groundnut agronomist | 5, 7, 21, 25 |
| Nematologist | 19, 20 |
| Soil scientist or plant nutritionist | 16 |
| Entomologist | 28 |
| Agronomist or weed scientist | 30 |

**Answer first:** questions 1 to 11 and 25 to 27. They concern safety or conflicting advice.

Entries without a question of their own still need a decision. For those, ask the two standard questions below.

1. Is every statement right for Gujarat? If not, what should change, and what is your source?
2. Could any statement lead a farmer to do harm?

## New: Form 4, evidence check

For the internal review, or for an expert who wants to check single claims. Use one row for each claim in the claim register.

| Item | Entry |
| --- | --- |
| Disease code and topic | |
| Claim, as written | |
| Source code and page checked | |
| Does the source say this? | Yes / Partly / No / Could not open |
| Is the area the same as we state? | Yes / No |
| Suggested wording | |
| Checked by, and did you write this entry? | |
| Date | |

Begin with the 20 conflicting and 32 insufficient claims, then the claims from the CICR guide.

## When experts disagree

1. The second expert answers without seeing the first answer.
2. Set the question to `disagreement`. Keep both answers in the tracker.
3. The two discuss it, or a third expert decides. Use Form 3.
4. Record the final answer and the reason. Set the question to `resolved`.
5. If nobody can settle it, use `not_known`. The entry keeps its warning.

## Approval record

An approval counts only if every field below is filled in the [entry tracker](../expert-validation/KB_ENTRY_REVIEW_TRACKER.csv).

| Field | Content |
| --- | --- |
| `disease_id`, `kb_version` | Exactly what the expert read |
| `expert_review_status`, `decision` | `approved`, with `approve` or `approve_with_changes` |
| `reviewer_id` | A code such as `EXP_REV_01`. The name stays offline |
| `area_covered` | Districts or conditions |
| `changes_or_conditions` | Changes that were made, or limits |
| `products_checked` | Which products, if any |
| `decided_on` | Date of the decision |
| `signed_record_id` | Number of the signed form |

The validator refuses an approved entry unless the tracker has a signed row with the same reviewer and date, a version and an area. It cannot tell whether the text changed after that version, so a person must check that.

## Not ready

| Item | Needs |
| --- | --- |
| Named experts | A decision by the project lead |
| Approval of the forms' wording | Institution and legal review |
| Internal technical review | A team member who did not write the entries |
| Translation of farmer text into Gujarati | After expert approval |
