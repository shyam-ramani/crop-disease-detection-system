# 04. Groundnut: V1 and V2 compared

For the project lead and the AI team. 26 December 2026. Status: **tested**, on a small sample.

> **V2 does not name groundnut diseases better than V1.** Both were right on 92 of the 96 fair photos.
>
> V2 is more careful: it showed fewer wrong labels, but it also gave no answer more often.

## Fair comparison

These 96 photos were test photos for **both** versions. The last columns use 436 photos that neither version was trained on. They are less strict, because some of them helped to choose settings.

| Disease model, every photo | V1 (96) | V2 (96) | V1 (436) | V2 (436) |
| --- | ---: | ---: | ---: | ---: |
| Accuracy | 0.958 | 0.958 | 0.924 | 0.924 |
| Macro precision | 0.973 | 0.965 | 0.955 | 0.944 |
| Macro recall | 0.969 | 0.968 | 0.936 | 0.941 |
| Macro F1 | 0.970 | 0.966 | 0.943 | 0.942 |

The accuracy difference on the 96 photos is 0, with a 95% interval from −5.3 to +5.3 points. Each version was right on 3 photos that the other got wrong. On the 436 photos it was 19 each.

## What a user would see

A label counts as shown only if its status is `ACCEPTED`. The app does not use this status yet.

| | V1 (96) | V2 (96) | V1 (436) | V2 (436) |
| --- | ---: | ---: | ---: | ---: |
| Label shown (coverage) | 85, 88.5% | 78, 81.2% | 388, 89.0% | 359, 82.3% |
| Of those, wrong | 1 | 1 | **18** | **13** |
| Photo rejected | 0 | 9, 9.4% | 0 | 35, 8.0% |
| Wrong labels that are still shown (false acceptance) | 1 of 4 | 1 of 4 | 18 of 33 | 13 of 33 |
| Correct labels not shown (false rejection) | 8.7% | 16.3% | 8.2% | 14.1% |
| Low confidence | 0% | 0% | 0% | 0% |
| Ambiguous | 5.2% | 7.3% | 8.0% | 8.5% |
| Held back: rosette, or V1's photo warnings | 6.2% | 2.1% | 3.0% | 1.1% |
| Sick plant shown as healthy | 0 | 0 | **13** | **6** |
| Calibration error (ECE) | 0.043 | 0.062 | 0.024 | 0.029 |

**How rejected photos count:** they stay in every number. In the first table, we use the label V2's model would have given. In this table, a rejected photo is one without an answer.

**Sick plants shown as healthy** is the most harmful error. Among 292 sick plants, only V1 made it on 8 photos, only V2 on 1, and both on 5 (p = 0.04). This hints that V2 is safer. It is not proof: we made many comparisons, and some of these photos helped to choose settings.

## By class

Precision / recall / F1 on the 96 photos, and F1 on the 436. Most classes have fewer than 15 fair photos, so no class can be judged alone.

| Class | Photos | V1 | V2 | Photos | V1 F1 | V2 F1 |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| Alternaria leaf spot | 13 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 43 | 0.98 | 1.00 |
| Early leaf spot | 14 | 0.92 / 0.79 / 0.85 | 0.92 / 0.86 / 0.89 | 75 | 0.81 | 0.83 |
| Healthy | 33 | 0.94 / 0.97 / 0.96 | 0.94 / 0.97 / 0.96 | 144 | 0.92 | 0.92 |
| Late leaf spot | 12 | 0.92 / 1.00 / 0.96 | 1.00 / 0.92 / 0.96 | 62 | 0.97 | 0.95 |
| Leaf spot combined | 7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 42 | 0.95 | 0.98 |
| Nutrition deficiency | 6 | 1.00 / 1.00 / 1.00 | 0.86 / 1.00 / 0.92 | 32 | 0.97 | 0.92 |
| Rosette virus | 3 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 7 | 1.00 | 1.00 |
| Rust | 8 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 31 | 0.95 | 0.94 |

**Early leaf spot is the weak point of both versions.** On its own test split, V1 called 33 early leaf spot photos healthy, and V2 called 21 healthy. Some of these labels are themselves [uncertain](02_GROUNDNUT_FALSE_REJECTION_INVESTIGATION.md#uncertain-labels).

**Confusion on the 96 photos.** Every other photo was right.

- V1: two early leaf spot called healthy, one early leaf spot called late leaf spot, one healthy called early leaf spot.
- V2: two early leaf spot called healthy, one healthy called early leaf spot, one late leaf spot called nutrition deficiency.

## Confidence and margin

Number of photos among the 436. The margin is the best score minus the second best.

| Value | V1 confidence | V2 confidence | V1 margin | V2 margin |
| --- | ---: | ---: | ---: | ---: |
| Below 0.50 | 3 | 8 | 41 | 65 |
| 0.50 to 0.70 | 32 | 38 | 16 | 37 |
| 0.70 to 0.90 | 43 | 95 | 43 | 79 |
| 0.90 to 0.99 | 127 | 153 | 131 | 151 |
| 0.99 and more | 231 | 142 | 205 | 104 |

V2 is less often almost certain.

## Each version on its own test split

Different photos, so **do not compare the columns**. They confirm the earlier reports.

| | V1 (712) | V2 (715) |
| --- | ---: | ---: |
| Accuracy | 0.917 | 0.926 |
| Macro F1 | 0.932 | 0.942 |
| Label shown | 640 | 575 |
| Of those, wrong | 39 | 20 |
| Sick plant shown as healthy | 27 | 8 |

Two numbers differ from the previous report, for known reasons:

- V2 showed 589 there. It counted 14 rosette results that the service now always holds back.
- V1 showed 28 sick plants as healthy there. One of those photos also gets a warning about its quality.

Speed is in the [cotton report](03_COTTON_V1_V2_COMPARISON.md#speed).

## Limits

- 96 photos cannot show differences smaller than about 5 points.
- All photos come from the two datasets used for training. An earlier check found that 91 of V2's 715 test photos closely resemble a training photo.
- "Leaf spot combined" overlaps with early and late leaf spot, so some errors between them may not be real.
- No expert has checked the labels, and no photo is from a Gujarat field test.
