# 26. Proposal: a crop check that works in new places

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: proposal. Not approved. No photo was collected or downloaded, and nothing was trained.**

> V1 names a disease on about half of the tomato, cotton and groundnut photos for which the wrong crop was chosen. The present V2 crop check stops this, but it cannot confirm 545 of 558 real leaves from new sources. A new check needs photos from many more places. The evidence is in [document 25](25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md).

This proposal does not replace the [plan for a generalised crop check](../../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md). It adds what the new failures taught us.

## Answers of the check

| Answer | Meaning | What the farmer sees |
| --- | --- | --- |
| Chosen crop confirmed | The disease model may run | Result, if all other steps pass |
| Other supported crop | Sure that it is the other one of cotton and groundnut | "This may be a groundnut leaf. Please check your choice." |
| Other crop | Sure that it is a leaf of something else | "We could not confirm that this is a cotton leaf." |
| No leaf | Sure that there is no crop leaf | "Please take a photo of one leaf." |
| **Uncertain** | Anything else | "We could not confirm the crop." |

No disease name in the last four cases.

## Data needed

| Data | Why | Amount |
| --- | --- | --- |
| Cotton and groundnut from many farms, healthy and sick | Today two sources for each crop | 20 to 40 farm groups for each crop in training |
| Close-ups, cut-off leaves, fingers, shadows | Cases 1 and 3 of document 25 | Part of every farm group |
| Large camera files as well as files made small by the app | Photo size and style differ | Both forms of the same photo |
| Tomato, chilli and other look-alike crops, with spots | Case 2 | 600 to 900 photos from 60 to 90 fields |
| Photos without a leaf | V1 names a disease on a quarter of them | 600 to 900 photos from 60 to 90 places |
| **Locked test** | Honest final answer | At least 30 new farms and 300 plants for each crop |

The amounts come from the plan. Every photo needs a clear licence or written permission, the place, the date, the phone and the crop. Location data must not be stored without permission. Whole farms, days and phones stay on one side of the split.

## How it will be judged

The limits come from the [limits table of the plan](../../ai-reliability/generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md). They are proposed, not yet approved. The most important ones, for each crop separately:

| Test in new places | Limit |
| --- | --- |
| Real leaves of the chosen crop confirmed | At least 95 %, lower limit at least 90 % |
| Real leaf called another crop or no leaf | At most 2 %, upper limit at most 5 % |
| Tomato and other crops confirmed by mistake | As in the plan, reported for tomato separately |
| Disease names right before and after the step | Both reported, never only the number of names |

The six reported photos of document 25 may be shown as examples. They must not be used for training or as proof, because we have already seen their results.

## Steps

| # | Step | Stop if |
| --- | --- | --- |
| 1 | Project lead approves limits, budget and photo rules | Not approved |
| 2 | Collect a first group of about 10 farms and measure V1 and the V2 check on it | Permissions or quality are missing |
| 3 | Complete training and tuning photos | Too few farms |
| 4 | Train a small model next to the present ones. New name, new folder | Tuning limits are not met |
| 5 | Open the locked test once | Any limit is not met |
| 6 | Internal trial, switched off by default | Wrong names or false statements appear |
| 7 | Decision about `crop_identity_checked` | No independent check |

V1, V2 and V3 files, limits and defaults stay as they are in all steps.

## Risks

- We do not know whether these limits can be reached.
- A confirmed crop does not make the disease right. The disease models need photos from more places too.
- A confirmed crop with an unknown disease still needs its own step.

## Decision needed

May step 1 and step 2 start? Training would be a separate decision.
