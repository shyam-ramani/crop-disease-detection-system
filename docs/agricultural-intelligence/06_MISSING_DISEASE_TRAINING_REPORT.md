# 06. Missing disease training report

**Result:** one experimental model was trained, for groundnut web blotch. **It must not be used in India.** It fails on Indian photos, does no better than a much simpler method, and web blotch is not reported from India. Every other missing disease is `BLOCKED_INSUFFICIENT_DATA` (document 04).

## The experiment

| | |
| --- | --- |
| Model | `groundnut-webblotch-e7-exp-0.1.0`, EfficientNet-B0, 16.4 MB |
| Classes | early leaf spot, healthy, late leaf spot, rust, web blotch |
| Photos | 575 from Kenya (460 to develop, 115 held out), [CC BY 4.0](https://doi.org/10.5281/zenodo.17053222) |
| Record | `ml/experiments/e7_missing_diseases/experimental_registry.json` |
| Region | **Kenya only** |
| Approval | `not_approved`, not approved for India, and not selectable for production |

## Why it is not approved for India

1. Web blotch is not in ICRISAT's list of diseases found in India.
2. Every training photo comes from Kenya.
3. It failed on Indian groundnut photos (below).
4. No plant pathologist checked the labels.
5. There has been no field test in Gujarat.

## What stops it being used by accident

- Its files are in `ml/models/experimental/`, and the AI service refuses to load anything from a folder with that name.
- The service also refuses a registry entry marked `experimental` or `production_selectable: false`.
- A test checks that neither its files nor its web blotch class appear in the V1 or V2 configuration.
- Every result from its test script says `geographic_domain: Kenya` and `approved_for_india: false`.

The results below have not changed since the first report.

## Choosing a model

Average over 4 folds of the development photos:

| Method | Macro F1 |
| --- | ---: |
| Always guess the most common class | 0.089 |
| Background only | 0.641 |
| Simple classifier on a ready-made network | **0.843** |
| Fine-tuned network, standard augmentation (chosen) | 0.821 |
| Fine-tuned network, strong augmentation | 0.800 |

We kept the better of the two fine-tuned networks, but the simple classifier did as well or better. The background-only score shows that the photos leak the answer.

## Results on the 115 held-out photos

| Measure | Value |
| --- | ---: |
| Macro F1 | 0.828 (95% interval 0.745 to 0.887) |
| Balanced accuracy | 0.831 |
| Accuracy | 0.843 |
| Calibration error (ECE) | 0.069 |
| Answered after the confidence and unfamiliar-photo checks | 95 of 115 |
| Accuracy when it answered | 0.905 |
| Simple classifier, same photos: macro F1 | 0.845 (0.767 to 0.908) |

| Class | Precision | Recall | F1 | Photos |
| --- | ---: | ---: | ---: | ---: |
| Early leaf spot | 0.652 | 0.625 | 0.638 | 24 |
| Healthy | 1.000 | 1.000 | 1.000 | 33 |
| Late leaf spot | 0.750 | 0.706 | 0.727 | 17 |
| Rust | 0.900 | 1.000 | 0.947 | 18 |
| Web blotch | 0.826 | 0.826 | 0.826 | 23 |

Confusion matrix (rows are the true class):

| | Early | Healthy | Late | Rust | Web blotch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 15 | 0 | 4 | 2 | 3 |
| Healthy | 0 | 33 | 0 | 0 | 0 |
| Late | 4 | 0 | 12 | 0 | 1 |
| Rust | 0 | 0 | 0 | 18 | 0 |
| Web blotch | 4 | 0 | 0 | 0 | 19 |

The model mostly confuses early leaf spot with late leaf spot and web blotch.

## Results on Indian photos

On 518 Indian groundnut photos, macro F1 was 0.433. It found 27% of early leaf spot, 74% of healthy, 31% of late leaf spot and 27% of rust, and wrongly called 72 photos web blotch. With its safety checks on, it marked all 518 as unknown, so it gave no wrong answer but no useful one either.

## Unfamiliar photos

| Input | Safety checks inside the model only | With the existing V2 photo and crop checks first |
| --- | --- | --- |
| Kenyan rosette, not trained | 14 of 41 wrongly given a name | 41 of 41 rejected: wrong or unclear crop |
| Kenyan held-out photos | 95 of 115 answered | 60 of 60 rejected: wrong or unclear crop |
| Indian groundnut | 0 of 100 named (classes it was not trained on) | 55 unknown, 3 poor quality, 1 not a plant, 1 wrong or unclear crop |
| Other crops / cotton | 0 of 100 other-crop photos named | 60 of 60 cotton photos rejected |
| Not a plant | Not tested | Not tested: the photos are not on this machine |

With the existing crop check in front, the model never gave an answer in these tests, even on the kind of photo it was trained on. It cannot be used end to end.

## Speed

The network alone took a median of 52 ms on CPU (p95 73 ms) and 18 ms on a GTX 1650 (p95 25 ms). This excludes loading the photo and the other checks.

## Limits

- The held-out photos come from the same place and photographers as the training photos.
- We do not know who labelled the photos.
- The training seed was not varied, so differences of 0.02 between methods mean little.

## To repeat

From the repository root, with `ml/.venv/Scripts/python.exe -m ml.experiments.e7_missing_diseases.` followed by `prepare_e7`, `train_e7`, `evaluate_e7`, `check_statuses`, `check_existing_models` or `check_existing_split`. Training took about 6 minutes on a GTX 1650.
