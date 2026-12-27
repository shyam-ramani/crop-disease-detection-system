# 04. Predictions, speed and memory

For the AI team. 26 December 2026. Status: **tested**.

> **Predictions for other photos did not change, and an MPO photo gets the same answer as the same picture without its previews.** Reading MPO costs no more than reading JPEG.

## Predictions

Both versions ran in the [isolated staging tool](../v2-staging-trial/06_STAGING_ISOLATION_AND_REGRESSION_TESTS.md), before and after the change.

| Photos | Count, per version | Differences |
| --- | ---: | --- |
| Cotton and groundnut test photos (JPEG) | 178 | **None**: label, confidence, margin, status, crop check and unfamiliar-photo score |
| Other unknown-disease photos (JPEG and PNG) | 118 | None |
| Drawings, noise and damaged files | 20 | None |
| Real MPO photos, read directly now, against the PNG copies used in the trial | 63 | **None** |

- We compared the 178 photos using the same number of processor threads. With another number, one confidence and one score moved by 0.0001. That is rounding, not this change.
- For three committed leaf photos, both versions gave the same full answer for JPEG and MPO.
- The model input has the same shape (3 × 224 × 224) and the same values, for V1, for V2 and for the crop check.

The [accuracy figures of the trial](../v2-staging-trial/07_FINAL_V2_STAGING_TRIAL_REPORT.md) stay as they were.

## What the models say about the newly readable photos

The 63 photos show cotton diseases that neither version knows, so no answer can be right.

| | V1 | V2 |
| --- | ---: | ---: |
| Refused before | 63 | 63 |
| **Now named without a warning** | **51** | **3** |
| Now uncertain or needs review | 12 | 5 |
| Now rejected by V2's checks | – | 55 |

**This is a side effect to know about.** Refusing these files hid V1's old weakness for them. V1 now treats them like any JPEG, and names a wrong disease just as easily.

The staging tool does not apply the 10 MB file limit. In the real service, 6 of these 63 photos would be refused for their size.

## Speed and memory

One real photo of 6000 × 4000 pixels, on a Ryzen 5 5600H, 15 repeats, one process per format.

| | JPEG | MPO | PNG |
| --- | ---: | ---: | ---: |
| File size | 8.5 MB | 9.2 MB | 37.9 MB |
| Reading and checking, with conversion to RGB (median) | 262 ms | 250 ms | 578 ms |
| Preparing the model input (median) | 70 ms | 69 ms | 70 ms |
| Both together (median) | 335 ms | 333 ms | 661 ms |
| Highest memory of the process | 754 MB | 754 MB | 782 MB |

- With the models loaded and no photo, the process needed 377 MB.
- The JPEG is the first picture cut out of the MPO file. The PNG is above the service's file limit and only shows the cost of the format.
- Conversion to RGB is part of the first step and was not timed alone.
- These numbers do not show how many users the service can handle.
- Reading photos uses the processor only, so a graphics card makes no difference here.

```
ai-service\venv\Scripts\python.exe ai-service\benchmarks\benchmark_decoding.py CAMERA_PHOTO.jpg
```

## Test suites

| Suite | Command | Result |
| --- | --- | --- |
| New MPO tests | `python -m pytest tests/test_mpo_images.py` in `ai-service` | 29 passed |
| AI service, with the MPO, image and backend contract tests | `python -m pytest -ra` in `ai-service` | **297 passed, 2 skipped** (268 before) |
| Machine learning | `ml\.venv\Scripts\python.exe -m pytest ml` | 227 passed |
| Backend, unchanged | `npm test` in `backend` | 127 passed |
| App, unchanged | `npm test` in `frontend` | 7 passed |

The Python suites ran in parallel parts. The two skipped tests need Windows developer rights and a graphics-card version of PyTorch. With the old format list, 19 of the 29 new tests fail. The other 10 check behaviour that was already right.

The test with real photos uses four of them and is skipped where the local dataset is missing.
