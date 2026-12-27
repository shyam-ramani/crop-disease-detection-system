# 03. Results

For the project lead and the AI team. 26 December 2026. Status: **tested**, except real non-plant photos (**blocked**).

> **The crop check stops nearly all photos of other crops. It also rejects 94 of 123 real cotton photos and all 616 real groundnut photos from new places.**

6,262 comparisons ran through both pipelines without an error. 8 generated damaged files were refused by both, as intended. There is no overall accuracy, because the groups answer different questions.

"Named" means that V1 showed a label without a warning. Brackets hold the exact 95% confidence interval.

## Wrong photos

| Photos | Count | V1 alone named | With guard | Wrong names stopped | Photos rejected |
| --- | ---: | ---: | ---: | --- | --- |
| Other crops, known sources | 1,801 | 462 | 2 | 460 of 462, 99.6% (98.4–99.9) | 1,796, 99.7% |
| – without the large wheat set | 874 | 462 | 2 | The same 460 of 462 | 869, 99.4% |
| Chilli, **new source** | 561 | 259 | 2 | 257 of 259, 99.2% (97.2–99.9) | 557, 99.3% |
| Wrong crop chosen, known sources | 1,201 | 608 | 0 | 608 of 608, 100% (99.4–100) | 1,201, 100% |
| – groundnut sent as cotton | 715 | 404 | 0 | 404 of 404 | 715 |
| – cotton sent as groundnut | 486 | 204 | 0 | 204 of 204 | 486 |
| Wrong crop chosen, **new source** | 739 | 375 | **60** | 315 of 375, **84.0%** (79.9–87.6) | 658, 89.0% |
| – groundnut sent as cotton | 616 | 320 | 54 | 266 of 320, 83.1% (78.6–87.1) | 545, 88.5% |
| – cotton sent as groundnut | 123 | 55 | 6 | 49 of 55, 89.1% (77.8–95.9) | 113, 91.9% |
| Drawings and noise, **generated** | 12 | 2 | 0 | 2 of 2 | 12 |
| **Real non-plant photos** | **0** | – | – | **Blocked** | – |

V1 returned some label for every readable photo. Counting labels with a warning too, the guard let 5 of 1,801 other-crop, 4 of 561 chilli, 0 of 1,201 and 81 of 739 wrong-crop photos through.

## Real cotton and groundnut

A rejection here is a false rejection.

| Photos | Total | Accepted | Rejected | False rejection rate |
| --- | ---: | ---: | ---: | --- |
| **Cotton, known sources** | 486 | 485 | 1 | 0.2% (0.0–1.1) |
| – strictly independent | 82 | 81 | 1 | 1.2% (0.0–6.6) |
| **Groundnut, known sources** | 715 | 703 | 12 | 1.7% (0.9–2.9) |
| – strictly independent | 96 | 96 | 0 | 0% (0.0–3.8) |
| **Cotton, new source** | 123 | 29 | 94 | **76.4%** (67.9–83.6) |
| – known classes | 58 | 13 | 45 | 77.6% (64.7–87.5) |
| – unknown diseases | 65 | 16 | 49 | 75.4% (63.1–85.2) |
| **Groundnut, new source (Kenya)** | 616 | 0 | 616 | **100%** (99.4–100) |
| – known classes | 500 | 0 | 500 | 100% (99.3–100) |
| – unknown disease | 116 | 0 | 116 | 100% (96.9–100) |

### By source

| Crop | Source | Rejected |
| --- | --- | --- |
| Cotton | Gazipur, Bangladesh | 1 of 319 |
| Cotton | Ripon, Bangladesh | 0 of 167 |
| Cotton | AgML, origin unclear | 94 of 123 |
| Groundnut | Karnataka | 10 of 460, 2.2% (1.1–4.0) |
| Groundnut | West Bengal | 2 of 255, 0.8% (0.1–2.8) |
| Groundnut | Kenya | 616 of 616 |

### By disease

Known sources, cotton: leaf reddening 1 of 87. None of the other nine classes (399 photos).

| Groundnut class | Known sources | Kenya |
| --- | --- | --- |
| Healthy | 3 of 230 | 165 of 165 |
| Early leaf spot | 3 of 132 | 116 of 116 |
| Late leaf spot | 1 of 104 | 88 of 88 |
| Rust | 2 of 52 | 90 of 90 |
| Alternaria | 2 of 67 | – |
| Nutrition deficiency | 1 of 50 | – |
| Combined leaf spot | 0 of 65 | – |
| Rosette | 0 of 15 | 41 of 41 |
| Web blotch (unknown to V1) | – | 116 of 116 |

| Cotton class, new source | Rejected |
| --- | --- |
| Alternaria | 18 of 18 (81–100%) |
| Bacterial blight | 19 of 22 (65–97%) |
| Cercospora (unknown to V1) | 33 of 40 (67–93%) |
| Grey mildew (unknown to V1) | 16 of 25 (43–82%) |
| Healthy | 8 of 18 (22–69%) |

## What happens to V1's answers

"Agrees" means the same as the published label. No expert has checked those labels. A rejected photo is not a correct answer.

| Photos | V1's named answers | Alone | With guard | Stopped |
| --- | --- | ---: | ---: | --- |
| Cotton, independent (82) | Agree | 75 | 74 | 1 |
| | Differ | 2 | 2 | 0 |
| Groundnut, independent (96) | Agree | 84 | 84 | 0 |
| | Differ | 1 | 1 | 0 |
| Cotton, seen by V1 (404) | Agree | 396 | 396 | 0 |
| | Differ | 0 | 0 | 0 |
| Groundnut, seen by V1 (619) | Agree | 580 | 568 | 12 |
| | Differ | 3 | 3 | 0 |
| Cotton, new source, known classes (58) | Agree | 14 | 7 | **7 of 14** (23–77%) |
| | Differ | 37 | 4 | 33 of 37 (75–97%) |
| Groundnut, Kenya, known classes (500) | Agree | 45 | 0 | **45 of 45** |
| | Differ | 78 | 0 | 78 of 78 |

"Seen by V1" photos make V1 look better than it is. Use them only for the rejections.

**The guard does not improve V1 on known sources.** It stopped 13 agreeing answers there and none of the 6 that differed.

| Error | Alone | With guard |
| --- | ---: | ---: |
| Sick called healthy, known sources | 3 | 3 |
| Healthy called sick, known sources | 1 | 1 |
| Sick called healthy, new sources, known classes | 1 | 0 |
| Healthy called sick, new sources | 13 | 1 |

| Share of photos with a named answer | Alone | With guard |
| --- | --- | --- |
| Cotton, independent | 77 of 82, 94% | 76 of 82, 93% |
| Groundnut, independent | 85 of 96, 89% | 85 of 96, 89% |
| Cotton, new source, known classes | 51 of 58, 88% | 11 of 58, 19% |
| Groundnut, Kenya, known classes | 123 of 500, 25% | 0 of 500 |

### Published and uncertain labels

Every new-source label is uncertain. On known sources:

| Crop | Label | Photos | Falsely rejected |
| --- | --- | ---: | ---: |
| Cotton | Published | 468 | 1 |
| Cotton | Uncertain | 18 | 0 |
| Groundnut | Published | 568 | 9 |
| Groundnut | Uncertain | 147 | 3 |

## Unknown diseases

V1 does not know these diseases, so every name is wrong. The labels are uncertain.

| Photos | Count | V1 alone named | With guard | Rejected by the crop check |
| --- | ---: | ---: | ---: | ---: |
| Web blotch, groundnut, Kenya | 116 | 58 | 0 | 116 |
| Cercospora and grey mildew, cotton | 65 | 53 | **11** | 49 |

- The 11 remaining wrong names are leaf reddening (7) and curl virus (4).
- **The guard did not recognise the unknown diseases.** It rejected photos with known diseases from the same sources just as often.
- A rejection is not proof that the photo shows another crop. All of these photos show the chosen crop.

## Camera files

115 cotton photos are MPO files. The guard rejected 87 of them. All could be read. They are part of the new-source numbers above.

Without the 17 photos over the service's 10 MB limit, the guard rejected 83 of 106 new cotton photos (78%).

## Cost

| Time per photo, 178 photos | Middle value | 95% are faster than |
| --- | ---: | ---: |
| Reading the photo | 8 ms | 130 ms |
| V1 alone | 46 ms | 209 ms |
| Crop check alone | 17 ms | 64 ms |
| Crop check and V1 | 63 ms | 271 ms |

- The guard adds about 17 ms, or a third of V1's time. A rejected photo costs only the crop check.
- Peak memory: V1 alone 399 to 400 MB, with the crop check 398 to 399 MB. We could not measure a difference.
- Computer: AMD Ryzen 5 5600H, 6 GB memory, Windows 11, PyTorch 2.15 on the processor with 6 threads, one photo at a time. This says nothing about many users at once.

## Same results as before?

- The crop check gave the same answer for all 3,001 photos that we could match with the earlier V2 runs.
- The earlier report says that V2 accepted 1 of 1,801 other-crop photos. That run used all of V2's checks. The crop check alone accepts 5.
- The 1,801st photo is a camera file that earlier runs could not read.

All numbers are in [crop_check_guard_results.json](../../../ml/evaluation/crop_check_guard_results.json).
