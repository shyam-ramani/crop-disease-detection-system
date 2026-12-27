# 03. Cotton: V1 and V2 compared

For the project lead and the AI team. 26 December 2026. Status: **tested**, on a small sample.

> **V2 has not been shown to be better than V1 for cotton.** On the only fair photos, V2 was right on 80 of 82 and V1 on 79. That is chance.
>
> V2 answers slightly less often. Its advantage is the [protection against wrong photos](05_WRONG_PHOTO_AND_OOD_TRIAL.md).

## Fair comparison

These 82 photos were test photos for **both** versions. The last columns use 291 photos that neither version was trained on. They are less strict, because some of them helped to choose settings.

| Disease model, every photo | V1 (82) | V2 (82) | V1 (291) | V2 (291) |
| --- | ---: | ---: | ---: | ---: |
| Accuracy | 0.963 | 0.976 | 0.976 | 0.976 |
| Macro precision | 0.960 | 0.981 | 0.978 | 0.979 |
| Macro recall | 0.960 | 0.969 | 0.971 | 0.975 |
| Macro F1 | 0.959 | 0.973 | 0.974 | 0.976 |

The accuracy difference on the 82 photos is +1.2 points, with a 95% interval from −2.4 to +4.9. Only V1 was right on 1 photo, and only V2 on 2 (exact McNemar test, p = 1.0).

## What a user would see

A label counts as shown only if its status is `ACCEPTED`. The app does not use this status yet.

| | V1 (82) | V2 (82) | V1 (291) | V2 (291) |
| --- | ---: | ---: | ---: | ---: |
| Label shown (coverage) | 77, 93.9% | 76, 92.7% | 275, 94.5% | 268, 92.1% |
| Of those, wrong | 2 | 2 | 2 | 4 |
| Photo rejected | 0 | 4, 4.9% | 0 | 17, 5.8% |
| Wrong labels that are still shown (false acceptance) | 2 of 3 | 2 of 2 | 2 of 7 | 4 of 7 |
| Correct labels not shown (false rejection) | 5.1% | 7.5% | 3.9% | 7.0% |
| Low confidence | 0% | 0% | 0% | 0.3% |
| Ambiguous | 3.7% | 2.4% | 3.4% | 1.7% |
| Held back by V1's photo warnings | 2.4% | – | 2.1% | – |
| Sick plant shown as healthy | 1 | 0 | 1 | 1 |
| Calibration error (ECE) | 0.036 | 0.029 | 0.012 | 0.018 |

**How rejected photos count:** they stay in every number. In the first table, we use the label V2's model would have given. In this table, a rejected photo is one without an answer.

## By class

Precision / recall / F1 on the 82 photos, and F1 on the 291. Most classes have fewer than 15 fair photos, so no class can be judged alone.

| Class | Photos | V1 | V2 | Photos | V1 F1 | V2 F1 |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| Alternaria leaf spot | 3 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 10 | 1.00 | 1.00 |
| Bacterial blight | 9 | 0.89 / 0.89 / 0.89 | 0.89 / 0.89 / 0.89 | 43 | 0.95 | 0.94 |
| Curl virus | 12 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 44 | 1.00 | 1.00 |
| Fusarium wilt | 11 | 1.00 / 0.91 / 0.95 | 0.92 / 1.00 / 0.96 | 31 | 0.97 | 0.95 |
| Healthy | 10 | 0.91 / 1.00 / 0.95 | 1.00 / 1.00 / 1.00 | 32 | 0.98 | 0.98 |
| Herbicide growth damage | 10 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 25 | 1.00 | 1.00 |
| Leaf hopper jassids | 3 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 20 | 0.95 | 0.95 |
| Leaf reddening | 15 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 56 | 0.99 | 0.99 |
| Leaf variegation | 4 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 11 | 1.00 | 1.00 |
| Verticillium wilt | 5 | 0.80 / 0.80 / 0.80 | 1.00 / 0.80 / 0.89 | 19 | 0.89 | 0.95 |

**Confusion on the 82 photos.** Every other photo was right.

- V1: one bacterial blight called healthy, one Fusarium wilt called Verticillium wilt, one Verticillium wilt called bacterial blight.
- V2: one bacterial blight called Fusarium wilt, one Verticillium wilt called bacterial blight.

## Confidence and margin

Number of photos among the 291. The margin is the best score minus the second best.

| Value | V1 confidence | V2 confidence | V1 margin | V2 margin |
| --- | ---: | ---: | ---: | ---: |
| Below 0.50 | 3 | 4 | 10 | 11 |
| 0.50 to 0.70 | 7 | 8 | 5 | 6 |
| 0.70 to 0.90 | 6 | 17 | 8 | 22 |
| 0.90 to 0.99 | 20 | 74 | 24 | 88 |
| 0.99 and more | 255 | 188 | 244 | 164 |

V2 is less often almost certain.

## Each version on its own test split

Different photos, so **do not compare the columns**. They confirm the earlier reports.

| | V1 (492) | V2 (486) |
| --- | ---: | ---: |
| Accuracy | 0.976 | 0.967 |
| Macro F1 | 0.974 | 0.971 |
| Label shown | 469 | 449 |
| Of those, wrong | 7 | 6 |

## Speed

178 fair photos of both crops, one at a time, on a Ryzen 5 5600H. The first five are not counted.

| | V1 | V2 |
| --- | ---: | ---: |
| Reading the photo, median | 8 ms | 8 ms |
| Prediction, median | 43 ms | 57 ms |
| Total, median | 51 ms | 66 ms |
| Total, slowest 5% above | 348 ms | 315 ms |
| Processor cores in use, average over the whole run | 4.5 of 12 | 5.2 of 12 |
| Graphics card (GTX 1650), prediction, cotton / groundnut | 20 / 16 ms | 40 / 33 ms |

The core count for V2 includes extra analysis that the service does not do.

## Limits

- 82 photos cannot show differences smaller than about 5 points.
- All photos come from the two datasets used for training. An earlier check found that 104 of V2's 486 test photos closely resemble a training photo.
- No expert has checked the labels, and no photo is from a Gujarat field test.
