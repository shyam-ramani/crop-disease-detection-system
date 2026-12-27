# 05. Final report on MPO camera photos

For the project lead, the AI team and Member 2. 26 December 2026.

> **The AI service now reads MPO camera photos, in V1 and V2.** This was checked with real photos.
>
> **Farmers will not notice yet.** The app and the backend refuse files over 5 MB, and all 124 of our real camera photos are larger.

## Result with real photos

We sent the 124 camera photos and the one internet photo to the service, with V1 as the default.

| | Before | Now |
| --- | ---: | ---: |
| Answered | 0 | **111** |
| Refused as an unsupported format | 125 | 0 |
| Refused because the file is over 10 MB | – | 14 |
| **Would pass the 5 MB limit of the app** | | **1** |

## Status

| Item | Status |
| --- | --- |
| Reading MPO in the AI service | Implemented and tested |
| Damaged, oversized and misleading files | Tested |
| Same predictions for all other photos | Tested |
| Speed and memory | Tested on one computer |
| MPO photos from phones and other cameras | **Partly tested.** Real photos from one camera model, and one internet photo |
| MPO photo sent through the app and the backend | **Blocked** by the 5 MB limit |
| Linux | Not tested |

## For Member 2

The limit is set in `DiagnosePage.jsx` (fixed at 5 MB) and in the backend setting `MAX_UPLOAD_SIZE_BYTES` (5 MB by default). We changed neither. Two options:

1. **Shrink large photos in the app before sending them.** This also saves mobile data. The models use only 224 × 224 pixels, but the effect on predictions must be tested first.
2. **Raise both limits to 10 MB**, which is the AI service's own limit. 14 of the 124 photos would still be too large.

## Phase 1

**This closes the MPO item for the AI service.** These items of the [trial report](../v2-staging-trial/07_FINAL_V2_STAGING_TRIAL_REPORT.md#what-remains-before-phase-1-can-close) are still open:

| Item | Who |
| --- | --- |
| What protects V1 from wrong photos while V2 is off | Project lead |
| Real non-plant photos: restore or replace the 650, then test | Member 1, after approval |
| Show a disease name only when the status is `ACCEPTED` | Member 2 |
| Expert check of the uncertain early leaf spot labels | Project lead to find an expert |
| **New:** 5 MB limit for photos | Member 2 |

The first item matters a little more now: V1 named a disease for 51 of 63 newly readable photos whose disease it does not know.

## Checklist

| Requirement | Result |
| --- | --- |
| Failure reproduced on real photos | Met |
| MPO, JPEG and PNG work, and bad files fail safely | Met |
| Only the first picture is opened | Met |
| Safety limits unchanged | Met |
| Cotton and groundnut predictions unchanged | Met |
| V1 is the default, and V2 is for staging only | Met |
| 52 of 52 model, settings and evaluation files identical; 32 of 32 match the backup | Met |
| Backend and app files untouched | Met |

## Pages

[01 Cause](01_MPO_FAILURE_ANALYSIS.md) · [02 Change](02_MPO_IMAGE_SUPPORT_IMPLEMENTATION.md) · [03 Safety tests](03_IMAGE_SECURITY_AND_VALIDATION_TESTS.md) · [04 Predictions and speed](04_INFERENCE_REGRESSION_AND_PERFORMANCE.md)
