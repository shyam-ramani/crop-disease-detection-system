# 29. Photo metadata in the log: repair and report

For: the project lead, Member 1, Member 2 and reviewers. Date: 27 December 2026.

**Status: IMPLEMENTED_AND_TESTED for the log of the AI service. Not committed, not deployed.**

> 1. **The leak was real.** With `LOG_LEVEL=DEBUG`, the picture library Pillow wrote the camera data of each photo into the log: maker, model, name of the owner, GPS position. With the normal setting `INFO` it did not.
> 2. **It is closed.** In the same test with real models and 50 real photos, the invented camera maker appeared 624 times in the log before and 0 times after.
> 3. **Answers did not change.** All 150 answers were the same before and after, for V1, V2 and damaged photos.
> 4. **This repairs one log, not the privacy of the application.** Stored photos, the backend and old log files are not covered. See section 7.

## 1. What leaked, and where

| Path | Before | After |
| --- | --- | --- |
| Pillow reads a photo, `DEBUG` | Every EXIF value is written, also for photos that are then refused as damaged | Nothing from Pillow is written, at any level |
| Pillow reads a photo, `INFO` and above | No EXIF values seen | Same |
| Photo is refused (damaged, too small, wrong type) | Our own line holds only an error code | Same |
| An error while a photo is checked or predicted | The full error text is written, at `ERROR`. If a text held metadata, it was written too. No real case was found | If the error comes from Pillow or its text speaks of metadata, the text is replaced. The kind of error and the lines of code stay |
| Unexpected error, written a second time by the web server (uvicorn) | Same risk | Same protection |
| Error in the shadow check or while loading models | Same risk | Same protection |
| Our own log lines | No line with camera data was found | Checked as well, in case somebody adds one |

The replacement text is `[withheld: may hold image metadata]`.

## 2. How it works

The protection is in [log_privacy.py](../../../ai-service/app/core/log_privacy.py) and works on log records only. It never sees or changes the photo that goes to a model.

1. **Pillow's messages go nowhere.** This also holds if one of its parts gets its own log level.
2. **Every other log record is checked before any handler sees it**, at every level and also for uvicorn. These are replaced: raw bytes, objects of Pillow, and texts with words such as EXIF, GPS, XMP, latitude or camera model.
3. **Errors are checked with their causes, notes and groups.** Ordinary errors keep their full text, because the team needs it to find faults.
4. **If the check itself fails, the record is withheld** and the request continues.

It is always on. There is no setting to turn it off.

## 3. Files

| File | Change |
| --- | --- |
| [ai-service/app/core/log_privacy.py](../../../ai-service/app/core/log_privacy.py) | New: the protection |
| [ai-service/app/core/logging.py](../../../ai-service/app/core/logging.py) | Turns it on at start, checks the fields of our own log lines, and prints the cleaned error in JSON |
| [ai-service/tests/test_log_privacy.py](../../../ai-service/tests/test_log_privacy.py) | New: 74 tests |
| This document | New |
| [Document 27](27_CROP_IDENTITY_SHADOW_MODE_REPORT.md) | One sentence added: the gap it named is repaired |

Not changed: models, settings, limits, image validation, preprocessing, V1, V2, shadow mode, backend, app, database.

## 4. Tests

The photos are made by the tests. They hold an invented maker, model, serial number, lens, owner, time, comment, XMP block and GPS position.

| What is tested | Result |
| --- | --- |
| Control: without the protection, the same photo does leak | Leaks, as expected |
| JPEG, MPO, PNG and WebP through V1 (cotton, groundnut) and V2, text and JSON log, everything from `DEBUG` up | Nothing found |
| Damaged, too small, too thin and wrong type of photo; damaged EXIF block | Nothing found |
| Errors with metadata in the text, the cause, a note, a group, or raised inside Pillow | Text withheld, place kept |
| Unexpected errors in our log and in that of uvicorn; error in the shadow check | Text withheld |
| Careless log lines at `DEBUG`, `INFO`, `WARNING`, `ERROR` and `CRITICAL` | Values withheld |
| The service's own setup in a new process at `DEBUG` | Nothing found |
| Ordinary errors keep their text; access log and JSON stay valid | Yes |
| The photo, its EXIF and the numbers given to the model stay the same | Yes |

**A fault found by the tests:** Python takes a single dictionary in a log call apart, and Pillow's EXIF object counts as one. Its values passed the first version of the check. This is repaired and tested.

**Do the tests notice a broken protection?** The protection was broken on purpose in 16 ways, in a separate copy. The tests noticed 15. The last one removed the check for raw bytes, and nothing leaked, because the check of texts also finds printed bytes.

**All test suites, run after the change:**

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service (1,308 earlier tests and 74 new) | 1,382 | 2 | 0 |
| AI service again, with shadow mode on | 1,382 | 2 | 0 |
| ML | 976 | 0 | 0 |
| Backend | 179 | 0 | 0 |
| App | 25 | 0 | 0 |

Type check of the backend and code style check of backend and app: no errors. The two skipped tests need a right to create links and a graphics card, and were skipped before too. No existing test was changed.

## 5. Check with real models and photos

The old and the new code each ran as a real web server with the trained models, V2 and shadow mode switched on for this check only, and `LOG_LEVEL=DEBUG`. Both got the same 25 cotton and 25 groundnut photos, with invented camera data added. Each photo went to V1 and V2, and once to V1 cut in half.

| | Before | After |
| --- | ---: | ---: |
| Answers | 150 | 150 |
| Answers that differ | | **0** |
| Log lines | 3,411 | 315 |
| Lines from Pillow | 3,096 | 0 |
| Invented camera maker in the log | 624 | **0** |
| Invented camera model | 624 | **0** |
| Invented owner name | 524 | **0** |
| GPS latitude entry | 200 | **0** |
| Our own lines for finished and refused photos | 100 and 50 | 100 and 50 |

The answers were compared without the random `prediction_id` and the measured time, which differ in every request. This shows that answers are unchanged. It says nothing about whether they are right.

## 6. What the team should know

- Pillow's own messages can no longer be read in the log, including its rare errors. A photo it cannot read is still logged as refused, with our error code.
- An error from inside Pillow is shown without its text. The lines of code are still there.
- The check takes about 17 millionths of a second for each log line.

## 7. Remaining privacy risks

This list is why the application must not be called privacy compliant because of this repair.

| Risk | Who |
| --- | --- |
| **Old log files** written with `DEBUG` may hold camera data and positions. Nothing was searched or deleted | Project lead |
| **The original photo keeps its metadata.** The backend stores the uploaded file as it is, with EXIF and GPS, and this task does not change that. **Later on 27 December 2026:** changed for new photos, see [document 30](30_BACKEND_IMAGE_SANITIZATION_REPORT.md) | Member 2, project lead |
| **A bare value cannot be recognised.** If a future log line writes only `Canon` or two plain numbers, it is not caught. The rule stays: never log anything read from a photo | Everyone who writes code |
| **The backend and the app have their own logs.** The backend code was read and logs paths, status and ids, no photo data. It has no such protection and no new test | Member 2 |
| **Warnings that Pillow prints directly** do not pass through the log. Those seen in the tests hold sizes and tag numbers, no values | Member 1 |
| **Other programs:** a log handler that formats errors in its own way, an error tracking service, a proxy or a memory dump is outside this protection | Whoever adds it |
| Only the AI service started in the normal way is covered. Training and research scripts are not | Member 1 |

Other personal data, how long data is kept, consent and access rights were not examined here.

**Recommendation:** keep `LOG_LEVEL=INFO` with real photos of farmers. The next useful step is to decide whether the backend should remove metadata before it stores a photo. That needs a separate approval, because it is Member 2's area and changes stored data.
