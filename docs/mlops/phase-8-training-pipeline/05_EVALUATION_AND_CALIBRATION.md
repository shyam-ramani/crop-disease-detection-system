# Phase 8 — Evaluation and calibration

For: the AI team and reviewers of a model. Date: 26 December 2026.

**Key point: the new measuring code gives exactly the same results for V1 and V2 as the earlier project reports. It adds the uncertainty and the
number of photos behind each result.**

## What is measured

| Group | Measures |
| --- | --- |
| Overall | Accuracy, balanced accuracy, macro precision, recall and F1, weighted F1, top 3 |
| Each class | Precision, recall, F1, number of photos, and whether there are enough photos (20) |
| Confusion | Full table: true class by predicted class |
| Uncertainty | 95 % range of macro F1. Whole groups are drawn, not single photos |
| Confidence | ECE, Brier score, NLL, spread of confidence |
| Limit of 0.70 | Wrong answers above the limit, correct answers below it |
| Other photos | Share of other plants or poor photos about which the model is "sure", if such a set is given |
| Cost | Time for one photo on the processor, file size, memory of the weights |

- A class without test photos shows `NO_TEST_PHOTOS`. It does not get a zero, and it is not hidden.
- A set that was not given shows `NOT_MEASURED`.
- **The 0.70 limit is the one V1 and V2 use. Nobody has proven that it is right.** The 20 photos, 10 ECE steps and 0.90 for "confident" errors
  are engineering defaults.

## Calibration

A model may say 95 % and be right in only 85 % of the cases. Temperature scaling corrects this with one number.

1. The number is fitted on the **tuning** photos.
2. The report shows the test results before and after.
3. The predicted disease never changes, only the confidence.

**A good value does not mean that the confidence is right in a farmer's field.** It was measured on research photos.

## Check with V1 and V2

We measured the saved models again on the old V2 test set. Nothing was trained or changed.

| Model | Photos | Accuracy | Macro F1 (95 % range) | ECE | Same as the earlier report? |
| --- | --- | --- | --- | --- | --- |
| V2 cotton | 486 | 0.9671 | 0.9713 (0.955 to 0.984) | 0.0136 | Yes |
| V2 groundnut | 715 | 0.9259 | 0.9420 (0.923 to 0.958) | 0.0253 | Yes |
| V1 cotton | 486 | 0.9918 | 0.9930 | 0.0082 | Yes |
| V1 groundnut | 715 | 0.9846 | 0.9880 | 0.0084 | Yes |

**The V1 numbers in this table are too good and must not be used.** V1 learned from most of these photos. See the
[comparison page](06_ERROR_ANALYSIS_AND_BASELINE_COMPARISON.md).

"V2" here is only its disease classifier, without the crop, blur and unknown-photo checks.
