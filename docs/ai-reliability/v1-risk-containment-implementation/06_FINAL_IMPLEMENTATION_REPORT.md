# 06. Final report: clear warnings for poor photos, and no hidden crop claim

For the project lead, the AI team and Member 2. 26 December 2026. Status: **implemented and tested**, not committed.

> **When V1's photo check finds a poor photo, the answer now says so clearly. Every prediction now says that the crop was not checked.**
>
> **V1 is not better at recognising wrong photos.** A tomato leaf sent as groundnut is still accepted as "healthy".

## What changed

| | Before | Now |
| --- | --- | --- |
| Poor photo, sure label | Held back without a message. The backend treated it as normal | Message, `do_not_rely_on_prediction: true`, `low_confidence: true` |
| Poor photo, unsure label | General message | Message about the photo |
| Crop check | Not mentioned | `crop_identity_checked: false` in every prediction |
| Labels, confidence, statuses, limits | – | Unchanged |

## Files

| File | Change |
| --- | --- |
| [decision.py](../../../ai-service/app/core/decision.py) | Message and flag for poor photos |
| [routes.py](../../../ai-service/app/api/routes.py) | Rosette warning also names the photo problem |
| [schemas/prediction.py](../../../ai-service/app/schemas/prediction.py) | Two new fields for V1 and V2, clearer descriptions |
| [test_decision.py](../../../ai-service/tests/test_decision.py) | One line now expects the flag |
| [test_poor_photo_and_crop_transparency.py](../../../ai-service/tests/test_poor_photo_and_crop_transparency.py) | New, 30 tests |
| [README](../../../ai-service/README.md), [API contract](../../ai-audit/67_FASTAPI_API_CONTRACT.md) | New fields and example |
| This folder | Six pages and one [measuring script](calculations/quality_check_on_real_photos.py) |

## Acceptance checklist

| Requirement | Result |
| --- | --- |
| Result of the photo check is passed on clearly | Met |
| `do_not_rely_on_prediction` is true for poor photos | Met |
| `crop_identity_checked` is false in every prediction | Met. Error answers do not have the field |
| No false claim of a crop check | Met. `true` is refused |
| No held-back label is sent as accepted | Met |
| No actionable advice from a held-back label | **AI service: met**, it sends no advice. **Backend: partly.** Marked as unverified, but the steps for the disease are still listed. Member 2 |
| Compatible with the present backend | Met |
| Tests | Met, 352 passed, 2 skipped |
| Models, settings, limits | Met, unchanged |
| V1 default, V2 off, Member 2's files untouched | Met |

## What remains

| Risk or gap | Who |
| --- | --- |
| **Sure but wrong names:** 1,704 of 4,302 wrong photos in our test sets | Project lead: [crop check plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) |
| App shows held-back names, "healthy" and the top 3 | Member 2 |
| Photo check sees only the middle, and misses shadows and small leaves | Member 1, needs real poor photos |
| Real photos of soil, people and tools are missing | Member 1, after approval |
| No Gujarat photos, no expert-checked labels | Project lead, institution |

## Phase 1

**Phase 1 is not complete.** This closes one blocker of the [containment report](../v1-risk-containment/08_FINAL_V1_RISK_CONTAINMENT_REPORT.md#phase-1): poor photos are now reported clearly. The written decision about unprotected V1, the changes by Member 2, the missing photos and the expert questions are still open.

## Pages

[01 Design](01_IMPLEMENTATION_DESIGN.md) · [02 Poor photos](02_POOR_PHOTO_WARNING_BEHAVIOUR.md) · [03 Crop field](03_CROP_IDENTITY_TRANSPARENCY_CONTRACT.md) · [04 Handoff](04_API_COMPATIBILITY_AND_MEMBER2_HANDOFF.md) · [05 Tests](05_TEST_RESULTS.md)
