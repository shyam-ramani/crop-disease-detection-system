# 02. Kinds of wrong photos, and what V1 does with them

For the AI team, Member 2 and the project lead. 26 December 2026.

> **V1 can give a disease name without a warning for every kind of wrong photo that can be read.** It stops only broken files.

"Named" means a label with status `ACCEPTED`. In the app, the other labels are visible too, mostly with a warning.

## How often it happens

From the stored results of the [guard trial](../crop-check-guard-trial/03_CROP_CHECK_GUARD_RESULTS.md). Brackets hold the 95% confidence interval. **These are shares of our test sets, not of real use.**

| Photos | Named | Share |
| --- | ---: | --- |
| Other crops, known sources | 462 of 1,801 | 26% (24–28) |
| Chilli, new source | 259 of 561 | 46% (42–50) |
| Wrong crop chosen, known sources | 608 of 1,201 | 51% (48–53) |
| Wrong crop chosen, new sources | 375 of 739 | 51% (47–54) |
| Unknown disease, right crop | 111 of 181 | 61% (54–68) |
| Drawings and noise, generated | 2 of 12 | Too few |
| Real non-plants | – | **No photos** |

**What the wrong names were** (other crops and wrong crop together):

- With cotton chosen, curl virus and leaf reddening made up 698 of 1,080 names. 124 were "healthy".
- With groundnut chosen, early leaf spot made up 260 of 624. **190, or 30%, were "healthy".**

## A. Wrong crop

| | Cotton sent as groundnut, or the reverse | Another crop |
| --- | --- | --- |
| V1 notices? | No | No |
| Name without a warning? | **Yes, about half** | **Yes, a quarter to a half** |
| Helps today | 0.70 limit, partly | 0.70 limit, partly |
| Missing evidence | How often farmers choose wrongly | Weeds and look-alikes from Gujarat |
| Software alone? | **Partly.** Notice when the crop record and the crop type differ. The photo itself stays unchecked | No |

## B. No plant

| | Person, animal, soil, equipment, building, empty field, other object |
| --- | --- |
| V1 notices? | No |
| Name without a warning? | **Yes, possible.** Colour noise was named with confidence 1.00. The rate for real photos is unknown |
| Helps today | 0.70 limit, partly. Quality warning if the photo is also blurred or dark |
| Missing evidence | All real photos: 650 lost, and none of people or animals ever existed |
| Software alone? | No. Clear instructions and an example photo may reduce it. Not measured |

## C. Unknown disease or unfamiliar plant

| | Unknown disease | Healthy crop, new variety or place |
| --- | --- | --- |
| V1 notices? | No | No |
| Name without a warning? | **Yes**, 53 of 65 cotton, 58 of 116 groundnut | **Yes.** In new places, 13 healthy leaves were called sick |
| Helps today | 0.70 limit, partly | Same |
| Missing evidence | Expert-checked photos of unknown diseases from India | Any photo from Gujarat |
| Software alone? | No. The app can say which diseases it knows | No |

**V1 is weak in new places even with the right crop:** of 174 names shown for known diseases, 59 agreed with the publisher's label. No expert has checked those labels.

## D. Poor photo

| Problem | V1 notices? | Name without a warning? | Software alone? |
| --- | --- | --- | --- |
| Blur | Partly, in the middle of the photo | In the AI service no, **in the app yes** (gap 1) | **Yes**, for strong blur |
| Low light, overexposed | Only extreme cases, by average brightness | Same | **Yes**, for extreme cases |
| Strong shadows | No | Yes | Not reliably |
| Partial leaf, leaf hidden | No | Yes | No |
| Low resolution | Only under 32 pixels | Possible. Tiny test photos were held back | **Yes**, a higher minimum. The value needs a test |
| Damaged file | **Yes**, refused | No | Done |

Missing evidence: real poor photos. The 480 artificial ones are lost, and the blur limits come from good and artificially blurred photos.

## E. Unclear content

| Problem | V1 notices? | Name without a warning? | Software alone? |
| --- | --- | --- | --- |
| Several crops | No | Yes | No. Ask for one plant |
| Several leaves | No. One answer for the whole photo | Yes. The training photos also show this | No |
| Crop not recognisable | No | Yes | No |
| Plant small or barely visible | No | Yes | No. Good instructions may help |

Missing evidence: we have no photos marked with these problems, except that plants are often small in the new cotton source.

## F. Uncertain model

| Problem | V1 notices? | Name without a warning? | Software alone? |
| --- | --- | --- | --- |
| Low confidence | **Yes**, under 0.70 | In the AI service no. The app shows it with a warning | **Yes**, hide the name in the app |
| Two close classes | **Yes**, `AMBIGUOUS` | Same | **Yes**, same |
| Unstable: a slightly different photo gives another answer | No | Yes | Possible, but never measured |
| Confidence not valid for this kind of photo | No | **Yes. This is the core problem** | No. It needs photos from new places |

## Summary

| Can be contained by software alone | Cannot |
| --- | --- |
| Broken, very small, very blurred or very dark photos | Other crops and wrong crop in the photo |
| Uncertain labels, once the app hides them | Photos without a plant |
| A crop choice that contradicts the crop record | Unknown diseases |
| | Any photo on which V1 is sure and wrong |
