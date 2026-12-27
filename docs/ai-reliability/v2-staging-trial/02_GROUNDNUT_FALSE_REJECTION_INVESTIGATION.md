# 02. Why V2 rejected 63 of 715 groundnut photos

For the project lead and the AI team. 26 December 2026. Status: **tested**.

> **All 63 photos show groundnut plants, so all 63 are false rejections of the crop.** The cause is not a bug.
>
> About 8% was planned. The limits were set so that roughly 2% of good photos fail the blur check and 5% fail the unfamiliar-photo check.

We scored all 715 photos again. The same 63 were rejected, each at the same check as before. The [full list](../../../ml/evaluation/staging_trial_groundnut_rejections.csv) has every photo with its label, its measurements and its reason.

## Reasons

| Check that stopped the photo | Photos | Published label matches V2's hidden label | Does not match |
| --- | ---: | ---: | ---: |
| Photo is unlike the training photos | 33 | 25 | 8 |
| Too blurry | 18 | 15 | 3 |
| Crop check could not decide | 7 | 7 | 0 |
| Crop check said "another crop" | 4 | 4 | 0 |
| Crop check said "not a plant" | 1 | 0 | 1 |
| **Total** | **63** | **51** | **12** |

The "hidden label" is what V2's disease model would have said. No user sees it. No photo was rejected because of low confidence, darkness, a loading error or a program error.

## The rate follows from the limits

| Check | Planned on validation photos | Validation (712) | Test (715) |
| --- | --- | ---: | ---: |
| Blur | 2% | 2.1% | 2.5% |
| Crop check | 1.4% | 1.4% | 1.7% |
| Unfamiliar photo | 5% | 4.9% | 5.5% |
| **All rejected** | | **56 (7.9%)** | **63 (8.8%)** |

A photo can fail more than one check, so the rows add up to more than the total.

## Did the rejections help?

| If the 63 photos had not been rejected | Photos |
| --- | ---: |
| Correct label shown: **the real cost** | **40** |
| Wrong label shown: **the real benefit** | **5** |
| Not shown anyway: confidence below 0.70, or rosette | 18 |

Two of the five wrong labels called a sick plant healthy.

## What the photos look like

We looked at all 63. We are not plant experts, so this is about the photos and not the diseases.

- **Distance.** Of the 12 photos that failed the crop check, 7 show whole plants or a field instead of a leaf.
- **Blur.** The 18 blurry photos are only slightly soft. Their sharpness is 9 to 58, and the limit is 58.
- **Source.** One dataset (`22p2vcbxfk`) lost 53 of 460 photos (11.5%). The other (`x6x5jkk873`) lost 10 of 255 (3.9%).
- **Near-copies.** Three pairs are almost the same photo, so there are 60 different scenes.

## Uncertain labels

No expert has checked any of these labels. **The 12 mismatches are therefore disagreements, not proven errors.** These cases are the least certain:

- Rows 2, 12, 17 and 47 are labelled early leaf spot, but we could see no clear spots.
- Row 39 is labelled rosette, which still [needs an expert](../../agricultural-intelligence/10_ROSETTE_LABEL_SAFETY.md).
- Several "early leaf spot" photos show holes or pale tracks. An expert should say what caused them.

## Would a looser limit help?

Checked on validation photos only. **Nothing was changed.**

| Limit of the unfamiliar-photo check | Rejected | Correct labels rejected | Wrong labels stopped |
| --- | ---: | ---: | ---: |
| 1.28 (today) | 31 | 22 | 9 |
| 1.54 | 18 | 12 | 6 |
| 1.76 | 7 | 5 | 2 |
| No check | 0 | 0 | 0 |

A looser limit saves correct photos, but it also lets wrong labels through. We propose no change, because these photos cannot show how farmers' photos will behave.

**Two ideas to test later, without touching a limit:**

1. Tell the user to move closer to one leaf when the crop check fails.
2. Ask for a second photo instead of ending with a rejection.

## A larger risk: photos from new places

These 63 photos come from the same datasets as the training photos. On photos from elsewhere, V2 rejects far more:

| Photos from another source | Not recognised as the right crop |
| --- | --- |
| Cotton, sick with diseases V2 does not know | 49 of 65 |
| Groundnut from Kenya ([earlier test](../03_OOD_DETECTION_DESIGN_AND_RESULTS.md#unknown-diseases)) | 616 of 616 |

**V2 may therefore reject many more than 9% of Gujarat field photos.** We cannot measure this without field photos.
