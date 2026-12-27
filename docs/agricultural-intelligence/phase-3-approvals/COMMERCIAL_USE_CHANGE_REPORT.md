# Change report: possible commercial use

For the project team. 26 December 2026. Uncommitted.

**The papers now say that Smart Crop Health may become a commercial product in the future, and that nothing commercial is approved.** Nobody was contacted, nothing was collected, no model was trained, and nothing was launched.

## What the audit found

| Document | Before | Now |
| --- | --- | --- |
| Approval request | Said the commercial plan was "not decided" and left a blank | States the possibility and its three steps, and asks for approval of research and the pilot only |
| Consent form, English and Gujarati | One commercial box, and no general warning. Labels and plant details not mentioned | Clear statement near the top, five boxes, labels and plant details covered, money and companies explained |
| Both review copies | Matched the old form | Match the new form, and point reviewers to the commercial lines |
| Consent review package | Four permissions | Five permissions, a list of new clauses, and more questions |
| Expert invitation | **No disclosure** | States it in the letter and message. Asks for rights in the expert's answers |
| Reviewer Form 1 | **Did not ask how answers may be used** | Five separate choices |
| Trial package | **No disclosure** | States it on the reviewers' first page. Same 20 photos |
| Laboratory requirements | Asked about use in one mixed question | States it, and asks about each use |
| Collector agreement | One commercial box | Two boxes, and a duty to tell farmers |
| Pilot plan | **No disclosure** | Pilot is research only. Collectors must explain the possibility |
| Data protection | 9 general questions | 24 questions, grouped by withdrawal, deletion, retention, anonymisation and sharing |
| Classification audit | Not affected | No change |

New: [Commercial use and permissions](COMMERCIAL_USE_AND_PERMISSIONS.md).

## Three important findings

1. **The older field kit contradicts this decision.** Its privacy checklist tells farmers "not commercial sale", and its messages say research testing only. We did not change those older files. The [collection guide](../field-collection/README.md) now says not to use them.
2. **Today's models have open licence questions.** About a third of the disease training photos in V1 and V2 come from two datasets with conflicting licence statements. The starting weights and one web-collected set also need a legal check.
3. **Permission to develop is not permission to sell.** A model cannot separate what it learned. A product must be trained from the start only on data that allows sale.

## Tool changes

| File | Change |
| --- | --- |
| `field_schema.json`, version 1.2.0 | `commercial_use` is `none`, `product_development` or `commercial_deployment`, instead of `yes` or `no` |
| `field_dataset.py` | Refuses a photo marked for a wider step than the farmer allowed, or a commercial step without the training permission. Reports permissions, never an approval |
| `build_public_trial.py` | Adds the statement to the reviewers' page |
| Tests | 4 more, and existing ones updated for the five boxes. No check was removed |
| Specification, guide and rules | Updated to match |

These changes were needed so that a farmer's refusal to allow selling can be recorded. No data had been stored, so nothing was converted.

## Waiting for approval

The [list of clauses](COMMERCIAL_USE_AND_PERMISSIONS.md#clauses-that-need-approval) shows what the institution and a lawyer must approve. **We do not claim that any clause meets the law.** The new Gujarati lines were written with an AI assistant and need a fluent speaker.

## Not changed

V1 and V2 weights and settings, Member 2's documents, backend, frontend, AI service, knowledge base entries, the older field kit and the three team documents.
