# 06. Should groundnut "healthy" need more confidence?

For the project lead. 26 December 2026.

> **Recommendation C: the evidence is not enough to recommend any change.** The limit stays at 0.70.
>
> A stricter limit does show fewer sick plants as healthy. But 22 of the 27 cases have the label early leaf spot, which no expert has checked and which looks doubtful for about half of them, and "healthy" would almost disappear for photos from a new place.

## What was compared

A label is "shown" only if the answer is `ACCEPTED`. We raised the limit **only for the label healthy**. The five limits were given in the task. No model and no setting was changed.

| Photos | V1 | V2 (off) |
| --- | --- | --- |
| Own test photos | 712: 483 sick, 229 healthy | 715: 485 sick, 230 healthy |
| Fair photos, new to both versions | 96: 63 sick, 33 healthy | Same 96 |
| New place: Kenya | 500: 335 sick, 165 healthy | Not compared |

V1 and V2 have different test photos. **Never compare their rows directly.** Only the 96 fair photos are the same for both.

## V1

| Limit | Sick shown as healthy | 95% range | Of these, early leaf spot labels | Healthy still shown | No answer |
| ---: | ---: | --- | ---: | ---: | ---: |
| **0.70 (now)** | **27 of 483 (5.6%)** | 3.7–8.0% | 22 | 212 of 229 | 72 (10.1%) |
| 0.80 | 20 | 2.6–6.3% | 16 | 208 | 83 (11.7%) |
| 0.85 | 18 | 2.2–5.8% | 14 | 205 | 88 (12.4%) |
| 0.90 | 12 | 1.3–4.3% | 11 | 194 | 105 (14.7%) |
| 0.95 | 5 | 0.3–2.4% | 5 | 183 | 123 (17.3%) |

- A healthy plant was shown as sick 4 times, at every limit. This limit cannot change that.
- Of 239 "healthy" answers at 0.70, 27 were for plants labelled sick.
- The ranges treat every photo as independent. They are probably too narrow.

### What each step costs

| Step | Fewer sick shown as healthy | Healthy plants that lose their answer |
| --- | ---: | ---: |
| 0.70 → 0.80 | 7 | 4 |
| 0.80 → 0.85 | 2 | 3 |
| 0.85 → 0.90 | 6 | 11 |
| 0.90 → 0.95 | 7 | 11 |

We do not say how many lost answers one avoided mistake is worth. That is a decision about farmers, not about numbers.

## Four reasons against a change now

**1. The gain rests on labels that need an expert.** In 12 of the 22 early leaf spot photos we could see no clear dark spot. Without early leaf spot, few cases remain:

| Limit | 0.70 | 0.80 | 0.85 | 0.90 | 0.95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sick shown as healthy, of 351 | 5 | 4 | 4 | 1 | 0 |

**2. One dataset causes most of it.**

| Dataset | Sick shown as healthy at the five limits | Healthy still shown |
| --- | --- | --- |
| `22p2vcbxfk`: 320 sick, 140 healthy | 22, 16, 14, 11, 5 (all early leaf spot) | 123, 119, 116, 105, 96 |
| `x6x5jkk873`: 163 sick, 89 healthy | 5, 4, 4, 1, 0 | 89, 89, 89, 89, 87 |

**3. The fair photos show no gain.** No sick plant of 63 was shown as healthy, at any limit. With so few photos, the true share could still be up to 5.7%. Healthy still shown: 31, 31, 31, 29, 28 of 33.

**4. In a new place, "healthy" almost disappears.** Kenya, publisher's labels:

| Limit | 0.70 | 0.80 | 0.85 | 0.90 | 0.95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Healthy still shown, of 165 | **15** | 3 | 1 | 0 | 0 |
| Sick shown as healthy, of 335 | 1 | 1 | 0 | 0 | 0 |

Even at 0.70, V1 shows only 15 of 165 healthy Kenyan plants as healthy. It called 84 of them healthy, but held back 69 because it was unsure or the photo was poor. A stricter limit makes this worse. We do not know if Gujarat is similar.

## Wrong photos

A stricter limit also helps against photos of other crops, but does not solve the problem. These photos were sent as groundnut:

| Limit | 0.70 | 0.80 | 0.85 | 0.90 | 0.95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shown as healthy groundnut, of 1,789 | 190 | 139 | 112 | 77 | 46 |

This needs a [crop check](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md).

## A stricter limit for all labels?

Then fewer correct disease names would be shown too. Correct disease names held back: 41, 54, 68, 81, 100. No answer at all: 72, 99, 122, 155, 193 of 712. We do not recommend it either.

## V2, for information only

V2 is off. Its earlier checks already hold back many photos.

| Limit | Sick shown as healthy, of 485 | Healthy still shown, of 230 | No answer |
| ---: | ---: | ---: | ---: |
| 0.70 | 8 (7 early leaf spot) | 189 | 140 (19.6%) |
| 0.80 | 4 | 173 | 160 (22.4%) |
| 0.85 | 2 | 168 | 167 (23.4%) |
| 0.90 | 1 | 146 | 190 (26.6%) |
| 0.95 | 1 | 116 | 220 (30.8%) |

Fair photos: 0 of 63 sick shown as healthy at every limit. Healthy still shown: 28, 26, 25, 22, 14 of 33.

## Which labels are mixed up?

| V1, before any limit | Photos |
| --- | ---: |
| Early leaf spot called healthy | 33 |
| Combined leaf spot called healthy | 4 |
| Alternaria called healthy | 1 |
| Rosette called healthy | 1 |
| Healthy called early leaf spot | 6 |

## What is at stake

| Mistake | Possible harm |
| --- | --- |
| Sick shown as healthy | Treatment starts late, the disease spreads, trust is lost |
| Healthy shown as sick | Unneeded spraying, cost, harm to people and nature |
| No answer | Extra photo or expert needed. The farmer may give up |

**How to decide later:** the project lead and an agronomist write down, *before* seeing new results, how many lost answers they accept for each avoided mistake. Until then we give counts and no ratio.

## The three possible conclusions

| | Fits? |
| --- | --- |
| A. The present limit is well enough supported for restricted test use | No. 0.70 was never tested in the field, and 27 cases are open |
| B. Another limit looks promising | Not yet. The gain on reliable labels is only 5 cases |
| **C. Not enough evidence to recommend a change** | **Yes** |

**What could change this:** the [expert review](05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md) says that most of the 22 plants are really sick, **and** judged photos from new farms show a gain. The range 0.80 to 0.95 should then be tested again, with the limit chosen on other photos than the ones used for testing.

Numbers: [healthy_threshold_analysis.json](../../../ml/evaluation/healthy_threshold_analysis.json). Repeat with [analyse_healthy_threshold.py](../../../ml/evaluation/analyse_healthy_threshold.py). It also includes the results for the tuning photos, which point the same way.
