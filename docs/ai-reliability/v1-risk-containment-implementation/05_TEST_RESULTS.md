# 05. Test results

For the AI team and the project lead. 26 December 2026.

> **All 352 AI service tests that could run passed. 2 were skipped.** Real photos keep the same labels.

## Test suites

From `ai-service/`, with Node.js on `PATH`:

```powershell
.\venv\Scripts\python.exe -m pytest -q -rs
```

We ran the files in two halves at the same time.

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| New file and the two closest ones, first | 49 | 0 | 0 |
| **Complete AI service suite** | **352** | **0** | **2** |

The skipped tests need Windows rights for links and a graphics card.

**Not run:** ML, backend and app tests, because nothing changed there. The backend's real client and advice code did run, inside the AI service suite, without a database. Not tested on Linux.

## New tests

[test_poor_photo_and_crop_transparency.py](../../../ai-service/tests/test_poor_photo_and_crop_transparency.py), 30 tests:

| Topic | Checked |
| --- | --- |
| Poor photo | Status, message, flags, no accepted label, never "healthy", for blurred, dark and bright photos and both crops |
| Mixed cases | Uncertain and poor, rosette and poor |
| Good photo | Answer as before |
| Limit of the check | Blur outside the middle is not found |
| Crop field | False in V1 and V2, for accepted, uncertain, poor, rejected and failed. `true` is refused |
| Contract | Earlier fields and types kept, exactly two added, errors unchanged |
| Settings | V1 default, V2 off, limits, class order |
| Backend | Real client: severity withheld for a poor photo |

**On the old code, 27 tests fail:** 26 of the new ones and the changed one. So they do detect the change.

**One old test changed:** `test_unverified_label_and_poor_photo_need_review_even_when_confident` now expects `low_confidence` to be true. See the [reason](01_IMPLEMENTATION_DESIGN.md#the-one-existing-value-that-changed).

## Real photos

| Check | Result |
| --- | --- |
| 572 photos compared with the results stored before the change: right crop, wrong crop, other crops, new places | 572 with the same label, status and confidence |
| Real chain with the backend's code, 13 cases | The blurred leaf no longer gets "verified" advice. Tomato as groundnut and noise as cotton still do |

Generated pictures test the software only. **They say nothing about how well real poor photos are found.**
