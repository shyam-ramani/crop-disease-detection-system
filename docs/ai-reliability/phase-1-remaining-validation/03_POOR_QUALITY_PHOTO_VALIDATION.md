# 03. Poor photos: what the check sees and what it misses

For the project lead and the AI team. 26 December 2026.

> **The warning works as built, but we cannot say how many poor photos it finds.** No person has ever judged our photos as good or poor.
>
> **Do not simply switch to checking the whole photo.** It would also warn about good close-ups with a soft background.

## How the check works

| Step | Behaviour |
| --- | --- |
| Where it looks | The middle of the photo: the short side becomes 256 pixels, then a 224 × 224 square |
| Blur | Warns below 76.09 for cotton and 57.95 for groundnut |
| Light | Warns below 35 (too dark) and above 225 (too bright) |
| Effect | Status `REVIEW_REQUIRED`, no label to show, `do_not_rely_on_prediction: true` |
| Origin of the blur limits | The lowest 2% of V2's tuning photos. **Not based on what people see as blurry** |

The model itself uses the whole photo, squeezed to 224 × 224. So the check and the model do not see the same picture.

## The two earlier numbers are confirmed

| On the same 766 photos | Result |
| --- | ---: |
| Share of the photo that the check sees | lowest 38%, **median 57%**, highest 77% |
| Warned when looking at the middle (live) | **22** |
| Warned when looking at the whole squeezed photo | **10** |

## Why the methods differ

We repeated the test on all 1,940 real cotton and groundnut photos of our test groups. Every warning was about blur. None was about light.

| Method | Warned | Only this method, compared with the middle | Missed, but the middle warned | Sharpness compared with the middle |
| --- | ---: | ---: | ---: | ---: |
| Middle (live) | 45 | – | – | 1 |
| Whole photo, same scale | 63 | 31 | 13 | 0.88 times |
| Whole photo, squeezed | 17 | 6 | 34 | 1.19 times |

Two effects work against each other:

1. **More picture lowers the sharpness.** The added border is often a soft background.
2. **More shrinking raises the sharpness.** Blur disappears when a photo is made smaller.

So "10 instead of 22" does not mean that 12 warnings were wrong. The limits were set for the middle and do not fit another method.

### Which photos change?

We looked at small copies. This is an impression, not a judgement by reviewers.

| Group | Photos | What we saw |
| --- | ---: | --- |
| Only the whole photo warns | 31 | Mostly good close-ups with a soft background |
| Only the middle warns | 13 | Mostly sharp, smooth leaves on a plain background; 10 are from Kenya |

**Yes, both methods would hold back valid leaves.** The check partly confuses smooth leaves with blur. Only a few of the warned photos look clearly out of focus.

### Warnings for each group

| Photos | Total | Middle | Whole | Squeezed |
| --- | ---: | ---: | ---: | ---: |
| Fair test, cotton | 82 | 2 | 3 | 0 |
| Fair test, groundnut | 96 | 3 | 7 | 1 |
| Seen by V1, cotton | 404 | 5 | 10 | 5 |
| Seen by V1, groundnut | 619 | 15 | 22 | 2 |
| New places, cotton | 58 | 0 | 1 | 0 |
| New places, groundnut | 500 | 15 | 8 | 3 |
| Unknown diseases, cotton | 65 | 1 | 10 | 6 |
| Unknown diseases, groundnut | 116 | 4 | 2 | 0 |

"Seen by V1" means that V1 was trained or tuned on them. They say how the check behaves, but nothing about how well V1 works.

## Does a warning go along with a wrong label?

V1's own test photos. A label "differs" if it is not the publisher's label. No expert checked these.

| | Photos | Label differs | Differs, and V1 was sure |
| --- | ---: | ---: | ---: |
| Cotton, warned | 13 | 0 | 0 |
| Cotton, not warned | 479 | 12 | 7 |
| Groundnut, warned | 14 | 4 | 2 |
| Groundnut, not warned | 698 | 55 | 39 |

For cotton, all 13 warnings held back a label that matched. For groundnut, the warning stopped 2 sure labels that differed. **27 warned photos are too few to show a benefit.**

## Kinds of poor photos

Tested on 60 fair photos with **software-made defects. This is not evidence about real photos.** It only shows what the check can see.

| Problem | Warned | Label changed | Accepted with a changed label | Can the check see it? |
| --- | ---: | ---: | ---: | --- |
| None | 3 | 0 | 0 | – |
| Blur everywhere | 60 | 40 | 0 | Yes |
| Blur in the middle | 60 | 27 | 0 | Yes |
| Blur outside the middle | 3 | 8 | 3 | **No** |
| Very dark | 60 | 48 | 0 | Yes |
| Too bright | 57 | 45 | 1 | Mostly |
| Deep shadow on the upper half | 1 | 11 | 3 | **No** |
| 16% of the photo covered in the middle | 3 | 20 | 2 | **No** |
| Leaf at a quarter of its size | 9 | 53 | **19** | **No. The most serious gap** |

Not tested: several plants in one photo, movement in one direction, raindrops, strong compression.

## Evidence so far

| Kind of evidence | Photos | What it can show |
| --- | --- | --- |
| Known to V1 | 1,023 | Behaviour only |
| New to V1, publisher labels | 917 | Behaviour, and how often warnings occur |
| Real photos judged as poor | **0** | – |
| Software-made defects | 60 × 8; older set of 480 | What the check can detect in principle |

The share of real poor photos found, and of good photos warned, is therefore **unknown**.

## Photos needed

**A planning proposal, not a proven requirement.**

| Group | Photos | From |
| --- | ---: | --- |
| Poor: blurry leaf, all blurry, too dark, too bright, shadow, hidden or cut, too small, several plants | 60 of each, 480 | At least 20 farms for each kind |
| Good, including smooth leaves and soft backgrounds | 600 | At least 60 farms, or as many as possible |

- Take the poor photos on purpose or collect them as they happen. Record which. Do not make them with software.
- Two people judge each photo without seeing V1's answer. They say if a plant expert could use it, and what the problem is.
- Take a good photo of the same leaf as well. Then we can see if poor quality changed the label.
- With 60 photos of one kind and 80% found, the true share could be about 66–90%.
- With 600 good photos and 3% warned, the true share could be about 1–5%.

The [photo set tool](../../../ml/evaluation/evaluate_photo_set.py) already reports found poor photos and wrongly warned good photos for each problem.

## Safer check later: a proposal

**Not built. It would change live behaviour and needs the project lead's approval.**

| Candidate | Idea | Risk |
| --- | --- | --- |
| 1. Live check | Middle, as now | Misses small leaves, shadows, blurry edges |
| 2. Blocks | Measure 3 × 3 blocks. Warn if no block is sharp, or if a large part is very dark | May miss a blurry leaf before a sharp background |
| 3. Leaf first | Find the leaf, then check its sharpness, size and light | Needs a new model or a colour rule, and new training data |

**Test protocol:**

1. Fix the candidates, the measures and the pass marks in writing first.
2. Set each limit on development photos only.
3. Compare all candidates on the same judged photos from other farms.
4. Report poor photos found, good photos warned, and sick plants shown as healthy, for each problem and crop.
5. Pass only if the new check finds clearly more poor photos and does not warn about more good ones than an agreed limit.
6. Repeat once on the locked photos, after written approval.

## Status

| | |
| --- | --- |
| Inspected | Live check, 1,940 real photos, 1,204 stored answers, 8 software-made defects |
| Missing | Real photos judged by people |
| Why blocked | No collection approval |
| Needed | Approval to collect, and two reviewers for quality. They need not be plant experts |
| **Next action** | Add poor photos to the first approved field visit |

Repeat the numbers with [analyse_quality_check.py](../../../ml/evaluation/analyse_quality_check.py): `stored`, `photos`, `simulate`.
