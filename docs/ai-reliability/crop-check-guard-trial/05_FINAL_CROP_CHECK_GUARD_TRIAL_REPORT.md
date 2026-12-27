# 05. Final report: V2's crop check in front of V1

For the project lead, the AI team and Member 2. 26 December 2026. Status: **tested**. Real non-plant photos: **blocked**.

> **Decision A: not suitable as a guard, as it is today.**
>
> It stops 99% of V1's wrong names on photos of other crops. But in photos from new places it rejects **94 of 123** real cotton photos and **616 of 616** real groundnut photos.

## The question

**Does V2 crop check safely reduce V1's wrong-photo risk without rejecting an unacceptable number of genuine Cotton and Groundnut photos?**

**No.** The first half is mostly true. The second half is false for both new-location sources we have. We cannot say how many Gujarat photos it would reject, because we have none.

## Limits set before the run

| Limit | Result | Met? |
| --- | --- | --- |
| At most 2% false rejections, known sources | Cotton 1 of 486 (0.2%), groundnut 12 of 715 (1.7%). The interval for groundnut reaches 2.9% | Yes, narrowly for groundnut |
| At most 10% false rejections, new places | Cotton 76% (68–84%), groundnut 100% (99–100%) | **No** |
| At least 90% of wrong names stopped, other crops | Known sources 460 of 462, new source 257 of 259 | Yes |
| At least 90% stopped, wrong crop chosen | Known sources 608 of 608, new sources **315 of 375 (84%)** | **No** |
| At least 100 real non-plant photos | 0 | **Blocked** |

We had fixed that a rate clearly above 20% in new places means decision A. Both crops are far above it. We knew two earlier results when we set the limits.

## The ten questions

| # | Question | Answer |
| --- | --- | --- |
| 1 | How many wrong labels are prevented? | Known sources: 1,068 of 1,070. New sources: 257 of 259 for chilli, 315 of 375 for the wrong crop |
| 2 | How many real cotton photos are rejected? | Known sources 1 of 486. New source 94 of 123 |
| 3 | How many real groundnut photos? | Known sources 12 of 715. New source 616 of 616 |
| 4 | Are new-location photos hit harder? | **Yes, far harder, for both crops** |
| 5 | Is one disease rejected more? | Known sources: no clear difference. New cotton: healthy 8 of 18, sick 86 of 105. The cause is unknown |
| 6 | Are photos blocked that V1 got right? | Known sources: 13 of 1,135 named answers that agree with the label. New sources: 52 of 59 |
| 7 | Is the protection worth the lost answers? | With familiar photos, yes. In new places, no: named answers for known classes fall from 174 to 11 of 558 photos |
| 8 | Do independent and used photos differ? | Little between photos used and not used by V1. The big difference is between known and new sources |
| 9 | Are there enough real non-plant photos? | No. There are none |
| 10 | Is this enough for an internal pilot? | No. New photos **and** a changed crop check are needed |

## Trade-offs

- **For:** without a guard, V1 named a disease in 26% of the other-crop photos and in 51% of the photos where the wrong crop was chosen. The guard costs only about 17 ms.
- **Against:** a farmer with a real cotton plant would often be told that it is not cotton.
- **V1 is weak in new places too.** It agreed with the label in only 59 of its 285 named answers there. A rejection avoids many wrong names, but for the wrong reason.
- **The guard does not fix disease errors.** All 6 wrong names on known sources stayed.

## How good is the evidence?

- **Strong** for one point: the crop check does not carry over to these two new sources.
- **The Kenyan photos are unusual**, with one picked leaf on a plain background. The new cotton photos look like normal field photos, so they count more. They are only 123, probably from few places and mostly one camera model.
- **No label has been checked by an expert.** This affects V1's scores, not the count of rejected cotton and groundnut photos.
- **Nothing here comes from Gujarat**, and nothing supports commercial use.

## Recommendation

1. **Do not put this crop check in front of V1**, in production or in a pilot with real users.
2. **Do not lower its limit to fix this.** Half of the Kenyan photos were rejected with high certainty. We did not try it.
3. **Keep the idea.** A crop check trained on more places and photo styles could work. That needs new photos and permission to train, and both are separate decisions.
4. Until then, V1 has **no protection against wrong photos**. Say this openly in every internal test.

## Phase 1

**Not closed.** The open question "what protects V1 from wrong photos while V2 is off?" now has one answer less: not this crop check.

## For Member 2

- **Nothing changes now.** No address, response or setting was touched.
- Still useful without a guard: the app could show "Is this a cotton leaf?" with the user's crop choice. We only suggest this, and it is not tested.
- If a guard comes later, the app needs a message such as "We could not recognise the crop", not "This is not cotton". It also needs a way to ask an expert.

## Next task for Member 1

**Write a plan for a crop check that works in new places**, for approval before any training:

1. Which photos are needed: several sources for each crop, picked leaves and leaves on the plant, more than one phone, and real non-plant photos.
2. Which sources stay out of training, so that new places can be tested honestly.
3. Pass limits, fixed before training.

The [Gujarat field package](../../agricultural-intelligence/field-collection/README.md) can supply part of this once it is approved.

## Tests and safety

| Check | Result |
| --- | --- |
| New tests for this trial | 25 passed |
| All AI service tests, including V1, V2, photo checks, MPO, confidence and response contracts | 322 passed, 2 skipped. The skipped tests need Windows rights for links and a graphics card |
| All ML tests | 227 passed |
| Backend and app tests | Not run, because nothing there changed |
| 52 model, configuration, limit and manifest files | Same hashes before and after |
| Model files against the backup | 32 of 32 identical |
| V2's disease models in the guard | Never loaded |
| Default version | V1. V2 stays off |

## Documents

1. [Photos and audit](01_DATASET_AND_EVALUATION_AUDIT.md)
2. [Design and how to repeat it](02_EXPERIMENT_DESIGN.md)
3. [All results](03_CROP_CHECK_GUARD_RESULTS.md)
4. [Failures and causes](04_FAILURE_AND_FALSE_REJECTION_ANALYSIS.md)
