# 07. Final report of the V2 staging trial

For the project lead, the AI team and Member 2. 26 December 2026.

> **Recommendation: V2 is suitable only for continued internal staging.** V1 stays the default, and V2 stays off for farmers.
>
> V2 protects well against wrong photos. It does not name diseases better than V1, and it may refuse many real photos from new places.

## Answers for the project lead

| Question | Answer |
| --- | --- |
| Is V2 better for cotton? | **Not shown.** Right on 80 of 82 fair photos, V1 on 79. This is chance |
| Is V2 better for groundnut? | **Not at naming diseases:** 92 of 96 for both. It showed fewer wrong labels (13 against 18 of 436 photos) but answered less often (82% against 89%) |
| Why did V2 reject 63 groundnut photos? | 33 unlike the training photos, 18 blurry, 12 failed the crop check. All show groundnut. Most of this follows from how the limits were set |
| Is the wrong-photo protection reproducible? | **Yes for other crops:** 1 of 1,801 got through, against 461 for V1. **Not tested** for real people, soil and equipment |
| Is V2 safe for more internal staging? | **Yes**, with the separate tool |
| What remains before Phase 1 can close? | The list below |
| Can the project go on to Phase 2? | **Yes, for work that does not need V2 switched on.** Not for anything that shows V2 results to farmers |

## Status

| Item | Status |
| --- | --- |
| Separate trial tool, with 25 tests | Implemented and tested |
| Cotton and groundnut comparison | Tested, on small samples |
| The 63 rejections | Tested. Every photo was found |
| Other crops, wrong crop, drawings, damaged files | Tested |
| Unknown diseases | Partly tested. Foreign or unclear sources only |
| Real non-plants, people and animals | **Blocked.** No photos |
| Gujarat field photos | **Blocked.** No approved collection |
| V2 through the web service, backend and app under load | Not implemented in this trial |

## What remains before Phase 1 can close

| # | Item | Who |
| --- | --- | --- |
| 1 | Decide what protects V1 from wrong photos while V2 is off | Project lead |
| 2 | **Done after the trial:** [accept camera photos in MPO format](../mpo-compatibility/05_FINAL_MPO_COMPATIBILITY_REPORT.md) | Member 1 |
| 3 | Restore or replace the 650 real non-plant photos, and test them | Member 1, after approval |
| 4 | Show a disease name only when the status is `ACCEPTED` | Member 2 |
| 5 | Have an expert check the uncertain early leaf spot labels | Project lead to find an expert |

V2 also needs approved field photos before a production review, because we cannot say how many real Gujarat photos it would refuse.

## Why not a production review now?

- The fair samples have 82 and 96 photos. They cannot show small differences.
- V2 did not recognise 49 of 65 cotton photos from another source as cotton, nor any of 616 groundnut photos from Kenya.
- V2 gave 3 of 65 cotton photos with unknown diseases a wrong name.
- The models are for [research only](../../agricultural-intelligence/commercial-readiness/09_FINAL_COMMERCIAL_READINESS_REPORT.md).

## Acceptance checklist

| Area | Result |
| --- | --- |
| Isolation: V1 default, no promotion, separate results | Met |
| Groundnut: 63 cases investigated, uncertain labels kept uncertain | Met |
| Comparison: same photos, rejections included, limits stated | Met |
| Wrong photos: earlier findings reproduced, one difference explained, gaps marked blocked | Met |
| Integrity: 52 of 52 files identical, no training | Met |
| Ownership: no backend or app file changed | Met |

## Pages

[01 Baseline](01_V2_STAGING_BASELINE_AND_MODEL_INTEGRITY.md) · [02 Rejections](02_GROUNDNUT_FALSE_REJECTION_INVESTIGATION.md) · [03 Cotton](03_COTTON_V1_V2_COMPARISON.md) · [04 Groundnut](04_GROUNDNUT_V1_V2_COMPARISON.md) · [05 Wrong photos](05_WRONG_PHOTO_AND_OOD_TRIAL.md) · [06 Isolation and tests](06_STAGING_ISOLATION_AND_REGRESSION_TESTS.md)
