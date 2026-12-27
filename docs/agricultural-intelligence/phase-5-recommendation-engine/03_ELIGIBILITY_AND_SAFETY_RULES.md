# 3. Eligibility and safety rules

For developers and reviewers. Engine version 1.0.0, 26 December 2026.

**Advice needs every check to pass. Today none of the 18 model classes gets advice, because no entry is approved by an expert.**

## Response status

| Status | Meaning |
| --- | --- |
| `AVAILABLE` | Approved, supported steps are included |
| `NO_APPROVED_GUIDANCE` | The prediction is usable, but the knowledge is not |
| `REVIEW_REQUIRED` | The result is uncertain, or its label cannot name one cause |
| `NOT_ELIGIBLE` | There is nothing to give advice about |

## 1. Prediction checks

| Condition | Status | Reason code |
| --- | --- | --- |
| V2 failed inside | `NOT_ELIGIBLE` | `PREDICTION_FAILED` |
| V2 rejected the photo | `NOT_ELIGIBLE` | `PHOTO_REJECTED` |
| Status is null | `NOT_ELIGIBLE` | `PREDICTION_STATUS_MISSING` |
| `UNKNOWN` | `NOT_ELIGIBLE` | `PHOTO_NOT_RECOGNISED` |
| `LOW_CONFIDENCE`, `AMBIGUOUS`, `REVIEW_REQUIRED` | `REVIEW_REQUIRED` | `PREDICTION_` and the status |
| `ACCEPTED`, but `low_confidence` is true | `REVIEW_REQUIRED` | `PREDICTION_LOW_CONFIDENCE` |
| Any other value | `NOT_ELIGIBLE` | `PREDICTION_STATUS_UNKNOWN` |

## 2. Class checks

| Class | Status | Reason code |
| --- | --- | --- |
| Unknown | `NOT_ELIGIBLE` | `UNKNOWN_CLASS` |
| Healthy | `NOT_ELIGIBLE` | `HEALTHY_CLASS`. The message says this does not prove the plant is healthy |
| Rosette | `REVIEW_REQUIRED` | `LABEL_DISPUTED` |
| Nutrition deficiency | `REVIEW_REQUIRED` | `CAUSE_NOT_ESTABLISHED`. Never names iron |
| Combined leaf spot | `REVIEW_REQUIRED` | `MORE_THAN_ONE_DISEASE` |
| Leaf variegation | `REVIEW_REQUIRED` | `LABEL_IDENTITY_UNCONFIRMED`, with a warning |
| No entry found | `NOT_ELIGIBLE` | `KNOWLEDGE_ENTRY_MISSING` |

These stay held back even if an expert approves the entry. The class itself is the problem.

## 3. Entry checks

All give `NO_APPROVED_GUIDANCE`, except where noted above.

| Check | Reason code |
| --- | --- |
| Expert approval with a reviewer and a date | `NO_EXPERT_APPROVAL` |
| No gap in the core content | `KNOWLEDGE_INCOMPLETE` |
| A source names Gujarat | `GUJARAT_NOT_ESTABLISHED` |
| Sources agree about Gujarat | `GUJARAT_EVIDENCE_CONFLICTS` |
| A laboratory test is not required | `LABORATORY_CONFIRMATION_REQUIRED` |
| The farm is in Gujarat, if a state was sent | `STATE_NOT_COVERED` |

`RESEARCH_VERIFIED` never counts as approval.

## 4. Claim checks

A claim supports advice only if all of these are true. Of 115 prevention and field care claims, 54 pass.

| Reason a claim is not usable | Claims |
| --- | ---: |
| Place unclear: only sources from elsewhere in India or abroad | 21 |
| An open question or conflict | 19 |
| No source: our own guidance | 12 |
| Not suitable as advice (see document 2) | 5 |
| Only a commercial website | 3 |
| Source read only as an extract | 1 |

A claim whose text changes is also withheld, until someone sorts it again.

## 5. Final safety check

This step does not trust the earlier ones. One problem withholds all advice, writes an error to the log, and returns `SAFETY_CHECK_FAILED`.

| Rule | How it is checked |
| --- | --- |
| Approval and entry checks still hold | Run again |
| Text is a real, usable claim of this entry | Compared word for word |
| Sources match the claim exactly | Compared |
| Kind of step is allowed | `CHEMICAL` and `BIOLOGICAL` are refused |
| Place is no wider than the evidence | Compared |
| No chemical, neem or biological product | Names stored in the knowledge base, plus a word list |
| No dose, spray schedule or promise of a cure | Word patterns |

**The word lists are a second net, not the main protection.** The main protection is that advice can only be an approved claim, copied exactly.

## If everything were approved

We tested a copy in which every entry was marked approved. **Seven classes would get advice, with 1 to 4 steps each:** cotton bacterial blight, Alternaria and Fusarium wilt; groundnut early leaf spot, late leaf spot, rust and Alternaria. The other nine problem classes would still get none. Approval alone is therefore not enough for them.
