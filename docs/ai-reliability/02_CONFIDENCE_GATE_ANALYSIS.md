# 02. When is a disease label good enough to show?

For the project lead and the AI team. 26 December 2026.

> **We kept the 0.70 confidence limit.** A second limit, on the gap between the two best classes, was tested and did not earn its place.
>
> **The limit misses many errors.** It lets through 47% to 69% of the wrong labels. Confidence alone cannot fix this.

## Method

- **Photos:** the frozen validation and test lists of each model, 4,686 photos in all. Nothing was trained.
- **Rule fixed first:** on validation photos, choose the largest gap that holds back at most 5% of the correct labels.
- **Test photos** were used only to report results. Earlier project reports have used the same test photos, so they are not completely fresh.
- **Stricter condition added later:** the gap must also hold back more errors on validation photos, beyond chance. We added this after seeing the results. It can only prevent a change.
- **Fewer than 10 errors** means no conclusion.

Script: [analyse_decision_gates.py](../../ml/evaluation/analyse_decision_gates.py). All numbers: [decision_gate_analysis.json](../../ml/evaluation/decision_gate_analysis.json).

## How the 0.70 limit performs

Test photos, disease model only:

| Model | Photos | Wrong labels | Wrong labels let through | Correct labels held back | Labels shown | Errors among shown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 cotton | 492 | 12 | 7 (58%) | 1.0% | 98.0% | 1.5% |
| V2 cotton | 486 | 16 | 9 (56%) | 2.3% | 96.3% | 1.9% |
| V1 groundnut | 712 | 59 | 41 (69%) | 4.6% | 93.3% | 6.2% |
| V2 groundnut | 715 | 53 | 25 (47%) | 7.9% | 88.8% | 3.9% |

V1 and V2 use different test lists, so do not compare their rows directly.

With all of V2's checks switched on, fewer errors remain:

| V2, complete | Shown without a warning | Of those, wrong | Correct labels held back or rejected |
| --- | ---: | ---: | ---: |
| Cotton, 486 photos | 449 | 6 (1.3%) | 27 |
| Groundnut, 715 photos | 589 | 20 (3.4%) | 93 |

## Is another signal better?

How well each signal separates wrong from correct labels. 0.5 is guessing and 1.0 is perfect.

| Test photos | Confidence | Gap between best two | Entropy (spread over all classes) |
| --- | ---: | ---: | ---: |
| V1 cotton | 0.854 | 0.856 | 0.848 |
| V2 cotton | 0.920 | 0.923 | 0.916 |
| V1 groundnut | 0.901 | 0.900 | 0.901 |
| V2 groundnut | 0.881 | 0.881 | 0.876 |

**All three say almost the same thing.** Also, a confidence of 0.70 always leaves a gap of at least 0.40, so an accepted label never has a close rival.

| Model | Gap chosen by the rule | Extra errors held, validation | Decision |
| --- | --- | --- | --- |
| V1 cotton | 0.90 | 2 of 4 | **Inconclusive.** Too few errors |
| V2 cotton | 0.70 | 0 of 15 | Not adopted. It held 4 more of 16 on test photos, but choosing it for that reason would misuse the test |
| V1 groundnut | 0.45 | 2 of 53, could be chance | Not adopted |
| V2 groundnut | None allowed | | The present limit already holds back 9.4% of correct labels |

## What the service now says

| `prediction_status` | When | Label may be shown? |
| --- | --- | --- |
| `ACCEPTED` | Confidence of at least 0.70, and no other warning | Yes |
| `AMBIGUOUS` | Below 0.70, but the best two classes together reach 0.70 | No |
| `LOW_CONFIDENCE` | Below 0.70, and nothing is clear | No |
| `REVIEW_REQUIRED` | Rosette, or V1 with a blurry, dark or overexposed photo | No |
| `UNKNOWN` | V2 rejected the photo | There is no label |

- **`AMBIGUOUS` is useful to a reviewer.** On test photos, the right class was one of the best two in 145 of 151 such cases.
- Only the reason is new. The same labels are held back as before.
- `displayable_class` holds the class only for `ACCEPTED`. The old field `predicted_class` stays, because the backend needs it.
- The confidence is never changed. `raw_confidence` is the value before calibration.

## Sick groundnut leaves called healthy

This is the most serious error, because a farmer may do nothing.

| Test photos | Sick leaves called healthy | Shown without a warning | What they mostly were |
| --- | ---: | ---: | --- |
| V1 groundnut | 39 of 262 "healthy" results | **28** | Early leaf spot (33) |
| V2 groundnut | 22 of 239 | 10, before the other checks | Early leaf spot (21) |

A stricter limit for "healthy" alone would help, at a price:

| V1 groundnut: limit for "healthy" | Sick leaves held back (of 39) | Healthy leaves also held back (of 229) |
| --- | ---: | ---: |
| 0.70 (now) | 11 | 9 |
| 0.90 | 27 | 27 |
| 0.95 | 34 | 38 |

Validation photos show the same direction (16, 20 and 26 of 32). **We did not switch this on.** It breaks the 5% rule fixed above, and how many extra warnings are acceptable is a decision for the project lead.

## Limits

- Errors per class are too few for most conclusions. Only groundnut `healthy` and `early_leaf_spot` have at least 10 wrong labels.
- All photos come from public datasets. There is no Gujarat field photo.
- V1's correct result on its own groundnut test list is 91.7% through the service. The 95.8% in an earlier report used only 96 photos.
