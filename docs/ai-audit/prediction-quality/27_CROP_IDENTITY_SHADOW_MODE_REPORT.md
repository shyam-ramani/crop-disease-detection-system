# 27. Crop identity shadow mode: report

For: the project lead, Member 1, Member 2 and reviewers. Date: 27 December 2026.

**Status: SHADOW_MODE_IMPLEMENTED_AND_TESTED. Crop identity itself is not solved.**

> 1. **A second check can now look at V1's photos and write down which crop it sees.** It is off by default. V1 gave the same answer with and without it in 640 of 640 pairs of requests.
> 2. **The check is the crop check of V2, and it is not reliable in new places.** It is right for 98.1 % of photos from collections it learned from, but only for 33.0 % from other collections. It recognised none of 616 groundnut photos from Kenya.
> 3. **It must not accept or reject photos of farmers.** Shadow mode measures the problem. It does not repair it.
> 4. A reliable check needs photos from many more places. The plan is in [document 28](28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md).

"Right" always means "same as the publisher's label". No expert has checked a label, and no photo comes from Gujarat.

## 1. Starting point

| Item | State |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `8a02fed` |
| Uncommitted work before this task | 71 changed or new entries of both members. All are kept |
| Owners | `ai-service/` Member 1, `backend/` and `frontend/` Member 2. `ml/` has no line in [CODEOWNERS](../../../.github/CODEOWNERS) and is Member 1's work |
| Read first | Documents [25](25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md) and [26](26_CROP_IDENTITY_IMPLEMENTATION_PROPOSAL.md), the [earlier trial](../../ai-reliability/crop-check-guard-trial/05_FINAL_CROP_CHECK_GUARD_TRIAL_REPORT.md) and the [plan for a general crop check](../../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) |
| Not touched | Backend, app, database, models, limits, V1 and V2 settings |

## 2. The existing crop check

| # | Question | Answer |
| --- | --- | --- |
| 1 | Which model and function? | `e5b2_weighted_calibrated_v2`, a small MobileNetV3. `CropSignal` in [models.py](../../../ai-service/app/services/image_analysis/models.py#L45) runs it, `apply_gate_abstention` in [reliability_manager.py](../../../ai-service/app/services/reliability_manager.py#L46) decides |
| 2 | Which classes? | Cotton leaf, groundnut leaf, other crop leaf, no plant. "Uncertain" is a rule, not a class |
| 3 | Trained for cotton and groundnut? | Yes, with 2,275 and 3,326 photos, but from **two collections for each crop**. All cotton is from Bangladesh, all groundnut from India |
| 4 | Does it know tomato or other crops? | **It has no tomato class.** 1,314 tomato photos were part of "other crop", next to chilli, wheat and PlantDoc plants. It can only answer "other crop" |
| 5 | Does it know photos without a leaf? | It has a class, trained with only 325 photos. It found 43 of the 51 test photos we have |
| 6 | How does it handle doubt? | Scores are divided by 1.6212. "Uncertain" if the two best answers are less than 0.30 apart. The limit for the confidence itself is 0.0, so it never acts. **Nothing notices an unfamiliar photo** |
| 7 | Preprocessing? | Turned upright, RGB, shorter side 256 pixels, middle 224 x 224, ImageNet values. V1 squeezes the whole photo instead |
| 8 | What is behind "545 of 558"? | See below |
| 9 | Does it work for other sources? | **No.** See section 5 |

**The 558 photos** are leaves from collections that neither V1 nor the check had seen, with a disease that V1 knows:

| Collection | Photos | Crop not confirmed |
| --- | ---: | ---: |
| Cotton, [6hm6pc3y43](https://doi.org/10.17632/6hm6pc3y43.2), place not stated | 58 | 45 |
| Groundnut, [Zenodo 17053222](https://doi.org/10.5281/zenodo.17053222), Kenya | 500 | 500 |
| **Together** | **558** | **545** |

"Not confirmed" means that the check named something else or was uncertain. It does not mean that 545 leaves were called another crop.

**Is it safe in shadow mode? Yes,** because nothing depends on its answer. **Is it a reliable crop check? No.** The code, the [README](../../../ai-service/README.md) and the settings file say so.

## 3. How the shadow works

```mermaid
flowchart LR
    A[Photo] --> B[Decoding as before]
    B --> C[V1 as before] --> D[Answer to the backend]
    B -. small copy .-> Q[Short queue]
    C -. copies of four values .-> Q
    Q -.-> E[Crop check in the background] -.-> F[Record in memory]
```

No arrow leads from the shadow back to V1.

| What could go wrong? | What prevents it |
| --- | --- |
| The shadow changes V1's result | It gets its own small copy of the photo and copies of four values. Its functions return nothing that the answer uses |
| The shadow fails | Every step catches its own errors. The record says `ERROR`, V1 answers as usual |
| It cannot be loaded, or its file was changed | The service starts without it |
| It is slow or hangs | V1 answers before the check runs. Only making the copy comes first, and V1 waits at most 1 second for it |
| Too many photos wait | At most 8 wait. More are skipped and counted |
| It takes memory from V1's graphics card | It always runs on the processor |

**One record** holds the two results next to each other. Its form is in [crop_identity.py](../../../ai-service/app/schemas/crop_identity.py):

| Field | Meaning |
| --- | --- |
| `selected_crop` | Crop chosen in the request |
| `shadow_status` | `COTTON`, `GROUNDNUT`, `OTHER_CROP`, `NON_LEAF`, `UNCERTAIN`, `POOR_IMAGE`, `NOT_SUPPORTED`, `ERROR` |
| `shadow_predicted_crop` | `cotton`, `groundnut` or empty. Never "tomato", because the check has no such class |
| `crop_match` | `MATCH`, `MISMATCH`, `UNSUPPORTED_CROP` or `NOT_DETERMINED` |
| `shadow_confidence`, `shadow_margin`, `shadow_model_answer`, `quality_warnings` | Details of the check |
| `v1_prediction_reference` and V1's status, class and confidence | Copies, for comparing only |
| `shadow_model_version`, `preprocessing_version`, `evaluation_timestamp`, `duration_ms`, `error` | For repeating and finding faults |
| `authoritative` | Always `false`. No other value is possible |

`POOR_IMAGE` uses the present limits for blur and light. `NOT_SUPPORTED` means that the chosen crop is not cotton or groundnut. Without a chosen crop, the record names the crop but compares nothing.

## 4. Data for the measurement

4,307 photos that were already on this computer. Nothing was downloaded. **Familiar** and **unseen** collections are never added together.

| Collection | Shows | Photos | Kind |
| --- | --- | ---: | --- |
| Ripon and SAR-CLD, Bangladesh | Cotton | 167 + 319 | Familiar |
| 10361 and 1720, India | Groundnut | 460 + 255 | Familiar |
| PlantDoc, two tomato collections | Tomato | 103 + 154 + 16 | Familiar |
| PlantDoc, chilli, wheat | Other plants | 250 + 290 + 61 | Familiar |
| Wheat on black paper | Other plants | 100 of 927 | Familiar, shown apart because it is too easy |
| Wikimedia Commons | No leaf | 51 | Familiar |
| 6hm6pc3y43, place not stated | Cotton | 123 | **Unseen** |
| CoSEV, Pakistan | Cotton | 481 | **Unseen** |
| Zenodo 17011709, origin unclear | Cotton | 300 of 856 | **Unseen**, shown apart |
| Zenodo 17053222, Kenya | Groundnut | 616 | **Unseen** |
| Chilli from Kaggle, origin unclear | Chilli | 561 | **Unseen** |

- **Familiar** photos are the check's own test photos. It did not learn from them, but from others of the same collections.
- **Unseen** means that the check learned nothing from the collection. We had already measured with three of these collections, so this is not a locked final test.
- Labels come from the datasets, never from file names.

**NOT_EVALUABLE, so no number is given:**

| Asked for | Why not |
| --- | --- |
| Tomato from a new source | Every tomato collection we have was also used for training |
| Photos without a leaf from a new source | The only collection was also used for training |
| Several leaves, complex backgrounds | The labels do not say it, or only for 7 photos |
| Really blurred, dark or overexposed photos | No collection marks them. We used copies made poor by software |
| Gujarat | No photo exists |
| Photos known only by their file name | A file name is not a label |

## 5. Results

Brackets show the 95 % interval. Groups below 30 photos get no percentage. Photos of one collection are alike, so the real uncertainty is larger than the interval.

### A. Does it recognise the crop?

| | Familiar (2,126 photos) | **Unseen (1,781 photos)** |
| --- | ---: | ---: |
| Accuracy | 98.1 % (97.4 to 98.6) | **33.0 % (30.8 to 35.2)** |
| Macro F1 | 0.965 (4 classes) | **0.248** (3 classes, no photos without a leaf) |
| Wrong with a confidence of 0.9 or more | 7 photos, 0.3 % | **579 photos, 32.5 %** |

Accuracy and F1 count "uncertain" as not right.

| Class | Set | Photos | Recall | Precision | F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| Cotton | Familiar | 486 | 99.8 % | 98.6 % | 0.992 |
| Groundnut | Familiar | 715 | 98.3 % | 99.9 % | 0.991 |
| Other crop | Familiar | 874 | 97.7 % | 98.8 % | 0.983 |
| No leaf | Familiar | 51 | 84.3 % (72.0 to 91.8) | 95.6 % | 0.896 |
| Cotton | **Unseen** | 604 | **14.4 %** (11.8 to 17.4) | 54.4 % | 0.228 |
| Groundnut | **Unseen** | 616 | **0 %** (0 to 0.6) | Not reported, 13 answers | 0 |
| Other crop (chilli) | **Unseen** | 561 | 89.1 % (86.3 to 91.4) | 36.3 % | 0.516 |

Confusion tables. Rows show the real content, columns the answer:

| Familiar | Cotton | Groundnut | Other crop | No leaf | Uncertain |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cotton | **485** | 0 | 0 | 0 | 1 |
| Groundnut | 0 | **703** | 4 | 1 | 7 |
| Other crop | 5 | 1 | **854** | 1 | 13 |
| No leaf | 2 | 0 | 6 | **43** | 0 |

| Unseen | Cotton | Groundnut | Other crop | No leaf | Uncertain |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cotton | **87** | 10 | 375 | 6 | 126 |
| Groundnut | 71 | **0** | 503 | 3 | 39 |
| Chilli | 2 | 3 | **500** | 16 | 40 |

> **The good result for chilli is not a skill.** The check says "other crop" for most unfamiliar photos: 89 % of chilli, but also 62 % of cotton and 82 % of groundnut.

Single unseen collections: 6hm6pc3y43 29 of 123 right (23.6 %), CoSEV 58 of 481 (12.1 %), Kenya 0 of 616, chilli 500 of 561 (89.1 %). Shown apart: Zenodo 17011709 198 of 300 (66.0 %), wheat on black paper 100 of 100.

### B. What would happen if it decided?

It does not decide. This table shows why it should not. The poor-photo rule is included here.

| | Cotton chosen, familiar | Groundnut chosen, familiar | **Cotton chosen, unseen** | **Groundnut chosen, unseen** |
| --- | ---: | ---: | ---: | ---: |
| **Right crop not confirmed** (false rejection) | 8 of 486, 1.6 % | 30 of 715, 4.2 % | **518 of 604, 85.8 %** | **616 of 616, 100 %** |
| of these: something false is said | 0 | 5 | **378, 62.6 %** | **560, 90.9 %** |
| of these: uncertain or poor photo | 8 | 25 | 140 | 56 |
| **Other supported crop accepted** | 0 of 715 | 0 of 486 | **60 of 616, 9.7 %** | 10 of 604, 1.7 % |
| Unsupported crop accepted | 5 of 874, 0.6 % | 1 of 874, 0.1 % | 2 of 561, 0.4 % | 3 of 561, 0.5 % |
| Unsupported crop recognised | 94.3 % of 874 | 95.9 % of 874 | 87.9 % of 561 | 88.2 % of 561 |
| Photo without a leaf accepted | 1 of 51, 2.0 % | 0 of 51 | Not evaluable | Not evaluable |
| Photo without a leaf recognised | 29 of 51, 56.9 % | 34 of 51, 66.7 % | Not evaluable | Not evaluable |
| Supported leaves called uncertain | 1 of 486 | 7 of 715 | 120 of 604, 19.9 % | 37 of 616, 6.0 % |

Photos without a leaf are recognised less often here than in part A, because many are first called poor photos.

### C. Chosen crop against photo

"As expected" means that the record says exactly what the table asks for.

| Chosen | Photo shows | Expected | Familiar, as expected | Unseen, as expected |
| --- | --- | --- | ---: | ---: |
| Cotton | Cotton | Match | 478 of 486, 98.4 % | **86 of 604, 14.2 %** |
| Groundnut | Groundnut | Match | 685 of 715, 95.8 % | **0 of 616** |
| Cotton | Groundnut | Mismatch | 663 of 715, 92.7 % | **0 of 616** |
| Groundnut | Cotton | Mismatch | 482 of 486, 99.2 % | **87 of 604, 14.4 %** |
| Cotton | Tomato | Unsupported crop | 263 of 273, 96.3 % | Not evaluable |
| Groundnut | Tomato | Unsupported crop | 264 of 273, 96.7 % | Not evaluable |
| Cotton | Other plants | Unsupported crop | 561 of 601, 93.3 % | 493 of 561, 87.9 % |
| Groundnut | Other plants | Unsupported crop | 574 of 601, 95.5 % | 495 of 561, 88.2 % |

No tomato photo was accepted as cotton or groundnut. **But all of them come from collections used in training,** so this says nothing about a tomato photo from a new place.

### D. Poor photos, made by software

100 cotton and 100 groundnut photos from familiar collections were changed on purpose.

| Change | Called a poor photo |
| --- | ---: |
| Blurred | 200 of 200 |
| Dark | 200 of 200 |
| Overexposed | 192 of 200 |

This is the work of the present blur and light limits. Without them, the check called 80 of the 200 dark and 129 of the 200 overexposed leaves "no plant". Real poor photos were not tested.

### E. Next to V1's accepted answers

320 photos went through the real service with the real V1, each with cotton and with groundnut chosen. V1 accepted 317 of these 640 cases. What did the shadow write down?

| Chosen crop and photo | V1 accepted | Shadow: same crop | Shadow: something else | Shadow: no statement |
| --- | ---: | ---: | ---: | ---: |
| **Right crop**, familiar | 78 of 80 | 78 | 0 | 0 |
| **Right crop**, unseen | 39 of 80 | **6** | **27** | 6 |
| Wrong crop or no leaf, familiar | 130 of 320 | 2 | 127 | 1 |
| Wrong crop, unseen | 70 of 160 | 5 | 53 | 12 |

- In familiar collections the shadow objects to 127 of the 130 names for a wrong photo, and to none of the 78 for the right crop. It cannot see a wrong disease.
- In unseen collections it contradicts V1 for right and wrong crops alike: 27 of 39 and 53 of 70. **Its objection there says little.**

## 6. Cost

Measured on this computer with the processor only, and with nothing else running. The brackets show the time that 95 % of the requests stay below.

| | Shadow off | Shadow on |
| --- | ---: | ---: |
| One request at a time, median | 46.7 ms (284) | 55.4 ms (325) |
| Requests back to back | 47.0 ms (294) | 57.1 ms (329) |
| Four requests at once | 180.9 ms (780) | 201.2 ms (786) |
| Memory after 160 requests | 439 MB | 453 MB |
| Highest memory | 664 MB | 678 MB |

| Item | Value |
| --- | --- |
| Time of the check in the background | 11.3 ms (13.3) |
| Making the small copy | 3 ms at 1024 x 768, 30 ms at 4000 x 3000, 112 ms at 8000 x 6000 |
| Model | 1.52 million parameters, 6.2 MB, already part of V2 |
| Errors of the shadow | 0 of 640 |
| Photos skipped because too many waited | 0 |
| New packages | None |

## 7. Tests

| # | Required test | Result |
| --- | --- | --- |
| 1 | Shadow disabled | Nothing is loaded, copied or counted. Only the word `true` switches it on |
| 2 | Shadow enabled | One record with both results |
| 3, 4, 5 | Shadow agrees, disagrees, is uncertain | V1's whole answer is the same |
| 6 | Shadow fails | Same answer for errors in loading, copying, checking, queueing, counting and recording, for a hanging check and for a slow copy |
| 7 | Unsupported crop | `UNSUPPORTED_CROP` for the photo, `NOT_SUPPORTED` for the choice. The name tomato cannot appear |
| 8 | No leaf | `NON_LEAF`, V1's answer is the same |
| 9 | Invalid image | Same error message as before. The shadow gets nothing |
| 10 | No crop chosen | Crop named, nothing compared. The address itself still needs a crop |
| 11 | Wrong kind of answer from the check | Becomes `ERROR`, also when it tries to add a status or call itself authoritative |
| 12 | Old V1 tests | All pass, with the shadow off **and** on |

"Same answer" covers status, headers and all fields, except the random number of the prediction and the measured time.

**Further proof that V1 cannot be changed:**

- A hostile check that paints over its photo and returns its own status changes nothing.
- 320 real photos with two crop choices: **640 of 640** answers of the real V1 are identical.
- The public description of the service and its health pages are the same.
- We damaged the code on purpose in 20 ways, for example by handing over V1's own photo. The tests noticed all 20.

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service, shadow off | 1,308 | 2 | 0 |
| The same tests again, shadow on | 1,308 | 2 | 0 |
| ML | 976 | 0 | 0 |
| Backend, with type check and lint | 179 | 0 | 0 |
| App, with lint | 25 | 0 | 0 |
| **Total, shadow off** | **2,488** | **2** | **0** |

71 tests of the service and 19 of the measuring scripts are new. No old test was made weaker. The two skipped tests need a graphics card and the Windows right to create links.

**Nothing else changed.** 52 model and settings files of V1 and V2 have the same checksums as before. Of 1,214 project files recorded before this task, only the 9 files named in section 9 differ, none of them in the backend or the app. That is why the complete run with database and app was not repeated.

## 8. Privacy

| Safeguard | How |
| --- | --- |
| No new storage | The newest 200 records stay in memory. They are gone after a restart. No file, no database table |
| No photo is kept | The small copy exists only until it is checked. It has no camera data and no position |
| No personal data in a record | No name, farm, place, file name or request. A test sends a photo with a name, an artist and a position in it and finds none of them again |
| Nothing about a single photo in the log | Only the start of the shadow and failures are logged |
| Totals only | `GET /metrics` shows counts by chosen crop, status and match |
| No address returns a record | They can only be read inside the service process |
| Nothing leaves the computer | No outside service is called |

The record holds V1's random prediction number. The backend stores the same number with the farmer's request, so a record could be linked to a person **there**. We therefore treat records of real farmers as personal data.

**Do not switch the shadow on for photos of farmers yet.** Using their photos to test a model is a new purpose. It needs a decision of the project lead and probably consent.

### If results must be kept one day (proposal only, nothing built)

Not needed now: the measurements above come from the scripts, not from users.

| Topic | Proposal |
| --- | --- |
| Data minimisation | Keep daily totals only. If single results are needed: chosen crop, status, match, confidence in steps of 0.1, model version, week. No photo, no farm, no prediction number |
| Consent | A separate, optional question in Gujarati and English. "No" changes nothing for the farmer. The institution decides whether consent is the right basis |
| Retention | Single results 90 days, totals 2 years |
| Deletion | Automatic, with a test that proves it. On request at once, which needs a key that only the backend can link to the farmer |
| Access control | Member 1 reads totals. Single results only for named people, for a written reason |
| Auditability | A log of who read or deleted what and when, without the contents |
| Before building | Approval of the project lead, check by the institution, database design by Member 2 |

The numbers are first ideas. This is not legal advice.

## 9. Files

| File | Change |
| --- | --- |
| [services/crop_identity_shadow.py](../../../ai-service/app/services/crop_identity_shadow.py) | **New.** The shadow |
| [schemas/crop_identity.py](../../../ai-service/app/schemas/crop_identity.py) | **New.** The record |
| [api/routes.py](../../../ai-service/app/api/routes.py#L139) | Copy before V1, hand-over after V1's answer is complete |
| [main.py](../../../ai-service/app/main.py#L73), [config.py](../../../ai-service/app/core/config.py#L49), [metrics.py](../../../ai-service/app/core/metrics.py#L19) | Start and stop, setting, totals |
| [image_analysis/models.py](../../../ai-service/app/services/image_analysis/models.py#L55) | One line: the check tells its preprocessing |
| `.env.example`, `README.md` of the AI service | Setting explained |
| [test_crop_identity_shadow.py](../../../ai-service/tests/test_crop_identity_shadow.py), `conftest.py` | **New** tests, and preparation for them |
| [e10_crop_identity_shadow](../../../ml/experiments/e10_crop_identity_shadow/evaluate.py) | **New.** Measuring scripts, tests and results |
| This report, [document 28](28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md), correction in [document 25](25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md#13-correction-of-27-december-2026) | Documents |

**For Member 2: nothing to change.** The answer to the backend has the same fields and the same values. A contract is only needed if a crop check may decide one day. It is drafted in [document 28](28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md#12-contract-with-v1).

## 10. Use and repeat

Internal tests only. In `ai-service`, set `ENABLE_CROP_IDENTITY_SHADOW=true` in `.env` and start the service. `GET /metrics` then shows the totals. To switch it off, remove the line and start the service again.

| Step | Command from the project folder, with `ai-service\venv\Scripts\python.exe -m` |
| --- | --- |
| Choose photos | `ml.experiments.e10_crop_identity_shadow.evaluate list <folder>` |
| Run in 3 parts | `ml.experiments.e10_crop_identity_shadow.evaluate run <folder> 0 3`, then `1 3` and `2 3` |
| Report | `ml.experiments.e10_crop_identity_shadow.evaluate report <folder> 3` |
| Real service | `ml.experiments.e10_crop_identity_shadow.service_trial`, steps `answers`, `cost`, `memory`, `report` |

The results are in [results.json](../../../ml/experiments/e10_crop_identity_shadow/results.json) and [service_trial_results.json](../../../ml/experiments/e10_crop_identity_shadow/service_trial_results.json). The random choice of photos is fixed. We repeated it and got the same list, and measured 144 of the photos again: all answers were the same to the last digit. The photos are not in the repository.

A new crop model can be measured in the same way. It only needs a function `look(photo, selected_crop)`.

## 11. Limits and known gaps

- **The check fails in new places.** No limit can repair this, because it is often wrong and sure.
- **Tomato and photos without a leaf are tested only with familiar collections,** and photos without a leaf only with 51 pictures. 21 of these 51 were made again by the website and differ slightly from the originals.
- **No Gujarat photo, no expert label, no real poor photo.**
- The shadow runs inside the service. Errors, slowness and hanging are covered. But a hard crash of the program, for example in the model library, would stop V1 too. Before any use with farmers the shadow should run as its own process.
- It costs a little time and shares the processor with V1.
- Records cannot be read from outside the service, and a restart deletes them. This is intended.
- **An older gap, found on the way:** with `LOG_LEVEL=DEBUG`, the picture library writes camera data of a photo into the log, which can include the position. The normal setting `INFO` does not. Not repaired here, because it is not part of this task. Do not use `DEBUG` with real photos. **Later on 27 December 2026:** repaired, see [document 29](29_IMAGE_METADATA_LOGGING_PRIVACY_FIX_REPORT.md).
- **V1 still gives tomato leaves cotton diseases.** Shadow mode changes nothing about that.

## 12. Decisions needed

| # | Decision | Who |
| --- | --- | --- |
| 1 | Start the first 10 farms of the plan in [document 28](28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md)? | Project lead |
| 2 | Build the "crop not confirmed" step of [document 25](25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md#the-smallest-safe-correction) for internal tests? Still open, and not part of this work | Project lead |
| 3 | May photos of consenting farmers ever be used in shadow mode? | Project lead and institution |
