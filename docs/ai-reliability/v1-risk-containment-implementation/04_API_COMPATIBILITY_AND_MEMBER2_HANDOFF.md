# 04. Compatibility and handoff to Member 2

For Member 2. 26 December 2026. We did not change your code. This page adds to the [full handoff](../v1-risk-containment/07_MEMBER2_INTEGRATION_HANDOFF.md).

> **Nothing breaks, and you do not have to act for the service to keep working.**
>
> **But the app still shows held-back disease names.** Please show a name, or "healthy", only if `prediction_status` is `ACCEPTED`.

## Compatibility

| Question | Answer |
| --- | --- |
| Fields removed, renamed or of another type | None |
| New fields | `crop_identity_checked`, `do_not_rely_on_prediction` |
| Does your schema refuse unknown fields? | No, it ignores them. Tested with your real client |
| New status words | None |
| Error answers | Unchanged |
| **Changed value** | `low_confidence` is now true for poor photos. Your backend then marks the advice as unverified and leaves the severity open. The app shows its low-confidence box |
| Saved predictions | Old ones lack the new fields |

## What to show

| Status | Name, "healthy", top 3 | Disease advice | Text |
| --- | --- | --- | --- |
| `ACCEPTED` | Yes | Yes | Result, plus: "The app did not check that the photo shows your crop." |
| `REVIEW_REQUIRED`, `LOW_CONFIDENCE`, `AMBIGUOUS` | **No** | **No** | `advisory_message`, and a button for a new photo |
| `UNKNOWN`, V2 only | **No** | **No** | "We could not judge this photo." |
| Missing, old answer | Only if `low_confidence` is false | Same | – |
| New, unknown word | **No** | **No** | As uncertain |

`advisory_message` is now filled for every held-back V1 answer. It is in English. A fluent speaker must check a Gujarati version.

## Why

- **The crop choice is no proof.** It only selects the model. Each model must name one of its own classes, also for a photo of a tomato leaf.
- **V1 still has the wrong-photo risk.** In our test sets, 1,704 of 4,302 wrong photos are `ACCEPTED`. These changes do not reduce that number.
- **No advice for held-back results.** A list of steps for a disease is read as a diagnosis, even below a warning. Your backend still adds these steps after the warning ([recommendation-engine.service.ts:201](../../../backend/src/services/recommendation-engine.service.ts#L201)).
- **Never** show `crop_identity_checked: false` as "crop checked", a tick, or an error of the farmer.

## Tests to add

| # | Test | Passes if |
| --- | --- | --- |
| 1 | Poor photo, confidence 0.99 | No name, no disease advice, message visible |
| 2 | Poor photo, "healthy" | No green badge, no "healthy" |
| 3 | Each status on the result, history and dashboard pages | Only `ACCEPTED` shows a name |
| 4 | Accepted result | The text about the unchecked crop is visible |
| 5 | Old answer without the new fields | Works as in the table |
| 6 | `crop_identity_checked` missing, or `true` by mistake | Never shown as a successful check |
| 7 | Error answer | No name, no saved diagnosis |
