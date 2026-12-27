# 05. Proposal: what the AI service should tell the backend

For Member 2, the AI team and the project lead. 26 December 2026. **A proposal. The code is unchanged.**

> **The present statuses are nearly enough.** We propose no new status for V1. We propose one new field, "was the crop checked?", and one repair for poor photos.
>
> **One rule matters most: show a disease name only if `prediction_status` is `ACCEPTED`.**

## Compared with the states in the task

| State | Today | Proposal |
| --- | --- | --- |
| `ACCEPTED` | Exists | Keep. It means "V1 is sure enough", **not** "the photo shows this crop" |
| `UNCERTAIN` | `LOW_CONFIDENCE` and `AMBIGUOUS` | Keep both. The app treats them alike |
| `IMAGE_QUALITY_INSUFFICIENT` | `REVIEW_REQUIRED` with `BLURRY`, `TOO_DARK` or `OVEREXPOSED` as a reason | No new status. The app decides by the reason |
| `CROP_SELECTION_MISMATCH` | Missing. V2 has `REJECTED_UNSUPPORTED_CROP` | **Two different things.** Contradicting choices: the backend checks this before it calls the AI. Photo against choice: reserved for a tested crop check |
| `UNSUPPORTED_INPUT` | `UNKNOWN`, only from V2 | Keep reserved. **V1 must never send it**, because it cannot know this |
| `PROCESSING_ERROR` | HTTP errors with `error_code` | Keep. An error is not a prediction |
| `REQUIRES_EXPERT_REVIEW` | `REVIEW_REQUIRED` with `UNVERIFIED_LABEL`, and the flag `requires_expert_review` | Keep |

New status words would add work in three places, but no new knowledge.

## What each state means

| | Accepted | Uncertain | Photo too poor | Crop choice contradicts | Unsupported photo | Label needs an expert | Error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Sent as** | `ACCEPTED` | `LOW_CONFIDENCE`, `AMBIGUOUS` | Reasons contain a quality warning | Backend, before the AI call | `UNKNOWN`, not by V1 | `UNVERIFIED_LABEL` | 4xx, 5xx |
| **When** | At least 0.70, no warning | Under 0.70 | Middle of the photo too blurred, dark or bright | Record and crop type differ | Only a tested crop check may say so | Rosette | File or service problem |
| **Disease name?** | Yes | **No** | **No** | **No** | **No** | **No.** Safe text only | **No** |
| **"Healthy"?** | Only as "no known disease seen" | **No** | **No** | **No** | **No** | **No** | **No** |
| **Disease advice?** | General, reviewed only | **No** | **No** | **No** | **No** | **No** | **No** |
| **New photo?** | If it does not fit what the farmer sees | Yes, once | Yes, with a tip | Not needed | Yes | No | Depends on the code |
| **Choose the crop again?** | Offer it | Offer it | No | **Yes** | Offer it | No | No |
| **Expert?** | Before any spraying | After the second photo | After the second photo | No | After the second photo | **Yes** | No |

**If several apply, the first one in this order decides:** error, contradicting crop, poor photo, label needs an expert, uncertain, accepted.

A photo can be uncertain *and* poor. `prediction_status` is then `LOW_CONFIDENCE`, and the reasons contain `BLURRY`. The app should give the tip for the poor photo, because it is more useful.

"Expert" means advice to ask a person. **The project has no expert who receives such cases**, so the app must not promise a review.

## Proposed changes in the AI service

All need approval, because they change live answers. None changes a model, a limit or a label.

| # | Change | Why |
| --- | --- | --- |
| 1 | Send `advisory_message` for photos with only a quality warning | Empty today, so the app has nothing to show |
| 2 | Set `low_confidence: true` for them too | The backend of today reads only this flag. It then stops the "verified" advice, before Member 2 changes anything |
| 3 | New field `crop_verification`, always `NOT_CHECKED` in V1 | Separates "sure about the class" from "sure about the photo" |
| 4 | Change `confidence_note`: valid only if the photo shows the chosen crop | Same |

**Change 2 needs a decision.** The name `low_confidence` would then cover "do not rely on it", as it already does for rosette. An existing test expects `false` ([test_decision.py:41](../../../ai-service/tests/test_decision.py#L41)). It must be changed openly, not weakened. If the project lead prefers, Member 2's change alone also closes the gap, only later.

### Example: V1, sure, poor photo

```json
{
  "prediction_status": "REVIEW_REQUIRED",
  "decision_reasons": ["BLURRY"],
  "displayable_class": null,
  "advisory_message": "The photo is not sharp enough. Take another sharp, well-lit photo of one leaf.",
  "low_confidence": true,
  "crop_verification": "NOT_CHECKED"
}
```

Other fields stay as they are, also `predicted_class`. Possible later values of `crop_verification`: `CONFIRMED`, `MISMATCH`, `UNCERTAIN`. **They may be used only after a crop check has passed its independent test.**

## Rules for every reader

1. Read `displayable_class`, not `predicted_class`.
2. Unknown or new status: treat as uncertain.
3. No status, from an old service: use `low_confidence`, and show no name if it is true.
4. **Never turn "uncertain" or an error into "healthy".**
5. A held-back result creates no disease advice, also not "for information".
6. Diagnosis and advice stay separate. The [knowledge service](../../../ai-service/app/api/knowledge_routes.py) runs no model. **It believes the confidence that it is given.** Call it only for accepted results. Today it returns no chemical at all, because no expert has approved one.
7. Never treat the farmer's choice as a check of the photo.

## Compatibility

| Reader | Effect of changes 1 to 4 |
| --- | --- |
| Backend of today | Ignores unknown fields. Change 2 adds its low-confidence warning for poor photos |
| App of today | Same: a warning box for poor photos. The name stays visible until Member 2 changes it |
| Saved predictions | Old records have no status. Rule 3 applies |
| V2 | Off. Gets the same new field, so that both answers look alike |
