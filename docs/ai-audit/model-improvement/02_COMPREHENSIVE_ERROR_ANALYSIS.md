# 02. Error analysis

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Status: measured on 4,032 existing photos. Nothing was trained or changed. "Right" means "agrees with the publisher's label". No expert has confirmed any label.**

> 1. **V1 works only on the photo collections it learned from.** Right class: cotton 98 % there, 31 % in new collections. Groundnut 92 % and 37 %.
> 2. **V1 gives wrong crops a disease name** in 753 of 1,680 requests for cotton and 438 of 1,440 for groundnut.
> 3. **Its confidence means nothing in new places.** Cotton answers with 90 % or more were right in 16 of 79 cases.
> 4. V3 X2 names no wrong crop in this test, but it also gives almost no answers in a place it has not learned, and it names an unknown groundnut disease in 50 of 116 cases.

## 1. Method

- Each photo was prepared as each model expects it. 7 automatic checks compare the scripts with the real service and with earlier reports.
- **Named** means the user would see a disease or "healthy". **Held back** covers all other results.
- V1 and V3 were tested on the same photos, none of which either model had learned. V1 was also tested on more photos from Kenya and Pakistan, which V3 X2 had learned.
- Photo numbers such as `v3_01224` are anonymous. Every answer: [predictions.csv](metrics/predictions.csv). Summary: [summary.csv](metrics/summary.csv).

**Terms.** False acceptance rate: share of the wrong answers that were named. False rejection rate: share of the right answers that were held back.

## 2. Right crop, known disease

### Cotton

| Photos | Model | Photos | Right class | Macro precision / recall / F1 | Named right / wrong | Held back | False acceptance / rejection |
| --- | --- | ---: | ---: | --- | --- | ---: | --- |
| Known collections | V1 | 485 | 476 (98.1 %) | 0.98 / 0.98 / 0.98 | 458 / 4 | 23 | 44 % / 4 % |
| | V3 X2 | 485 | 478 (98.6 %) | 0.99 / 0.99 / 0.99 | 435 / 3 | 47 | 43 % / 9 % |
| Complete V1 test set | V1 | 492 | 480 (97.6 %) | 0.98 / 0.97 / 0.97 | 462 / 7 | 23 | 58 % / 4 % |
| **Pakistan** | V1 | 98 | **31 (31.6 %)** | 0.55 / 0.32 / 0.37 | 19 / **44** | 35 | 66 % / 39 % |
| | V3 X2, learned other photos from there | 98 | 98 (100 %) | 1.00 / 1.00 / 1.00 | 93 / 0 | 5 | none wrong / 5 % |
| Pakistan, all photos | V1 | 288 | 93 (32.3 %) | 0.59 / 0.33 / 0.38 | 59 / 124 | 105 | 64 % / 37 % |
| **6hm6pc3y43, new for all** | V1 | 58 | **17 (29.3 %)** | 0.31 / 0.31 / 0.31 | 14 / **37** | 7 | 90 % / 18 % |
| | V3 X2 | 58 | **21 (36.2 %)** | 0.50 / 0.38 / 0.40 | 1 / 0 | **57** | 0 % / 95 % |
| Healthy leaves, origin unclear | V1 | 500 | 461 (92.2 %) | one class only | 430 / 10 | 60 | 26 % / 7 % |
| | V3 X2 | 500 | 495 (99.0 %) | one class only | 178 / 0 | 322 | 0 % / 64 % |

### Groundnut

| Photos | Model | Photos | Right class | Macro precision / recall / F1 | Named right / wrong | Held back | False acceptance / rejection |
| --- | --- | ---: | ---: | --- | --- | ---: | --- |
| Known collections | V1 | 697 | 639 (91.7 %) | 0.94 / 0.92 / 0.93 | 601 / 38 | 58 | 66 % / 6 % |
| | V3 X2 | 697 | 629 (90.2 %) | 0.93 / 0.91 / 0.92 | 541 / 26 | 130 | 38 % / 14 % |
| Complete V1 test set, with rosette | V1 | 712 | 653 (91.7 %) | 0.95 / 0.92 / 0.93 | 601 / 39 | 72 | 66 % / 8 % |
| **Kenya** | V1 | 92 | **31 (33.7 %)** | 0.44 / 0.33 / 0.36 | 7 / 17 | 68 | 28 % / 77 % |
| | V3 X2, learned other photos from there | 92 | 84 (91.3 %) | 0.90 / 0.90 / 0.90 | 77 / 6 | 9 | 75 % / 8 % |
| Kenya, all photos | V1 | 456 | 170 (37.3 %) | 0.69 / 0.35 / 0.39 | 44 / 72 | 340 | 25 % / 74 % |

[Document 25](../prediction-quality/25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md) gave 185 of 500 (37.0 %) for Kenya, because it also counted the photos with the disputed rosette label.

**How results were held back** (known, all photos of the test)

| | V1 ambiguous | V1 low confidence | V1 review required | V3 crop not sure | V3 unfamiliar | V3 low confidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cotton, known (485) | 10 | 0 | 13 | 30 | 17 | 0 |
| Groundnut, known (697) | 48 | 0 | 10 | 31 | 16 | 83 |
| Cotton, Pakistan and 6hm6pc3y43 (156) | 39 | 2 | 1 | 62 | 0 | 0 |
| Groundnut, Kenya (92) | 49 | 15 | 4 | 6 | 0 | 3 |

V1 has no answer "unknown". That column does not exist for it.

## 3. Which classes are confused

All tables: [confusion.csv](metrics/confusion.csv) and [per_class.csv](metrics/per_class.csv).

### Cotton, V1

| Label | Known collections, right | New collections, right | Where the wrong answers go |
| --- | ---: | ---: | --- |
| **Alternaria leaf spot** | 24 of 26 | **0 of 18** | Known: 2 verticillium wilt. New: **16 leaf reddening**, 1 blight, 1 healthy |
| **Bacterial blight** | 65 of 67 | **0 of 22** | Known: 1 healthy, 1 verticillium. New: **22 leaf reddening** |
| Leaf reddening | 86 of 87 | No photos | 1 jassids |
| Curl virus | 63 of 64 | 23 of 148 | New: 69 healthy, 22 reddening, 21 jassids |
| Healthy | 64 of 64 | 70 of 140 (Pakistan), 17 of 18, 461 of 500 | Pakistan: **49 jassids** |
| Fusarium wilt | 45 of 48 | No photos | 2 verticillium, 1 healthy |
| Verticillium wilt | 41 of 43 | No photos | 2 blight |
| Herbicide damage, jassids, variegation | 42 of 42, 32 of 33, 18 of 18 | No photos | 1 reddening |

- **The reported confusion between Alternaria and blight is not the main pattern.** It occurs in 0 of 93 known photos and 1 of 40 new ones, and in the user's photo R1. The main pattern is that **both turn into leaf reddening.**
- V3 X2 does the same: 32 of 40 become leaf reddening. Here it holds back, so nobody sees it.

### Groundnut, V1

| Label | Known collections, right | Kenya, right | Where the wrong answers go |
| --- | ---: | ---: | --- |
| **Early leaf spot** | **96 of 132** | 28 of 115 | Known: **33 healthy**. Kenya: 40 Alternaria, 31 combined, 12 rust |
| **Late leaf spot** | 103 of 104 | **2 of 88** | Kenya: 23 combined, 22 early, **20 rust**, 17 Alternaria |
| **Rust** | 44 of 51 | 56 of 88 | Known: 3 nutrition, 2 early, 2 late. Kenya: 13 early, 12 combined |
| Healthy | 223 of 229 | 84 of 165 | Kenya: **65 early leaf spot** |
| Combined leaf spot | 61 of 65 | No photos | 4 healthy |
| Alternaria, nutrition | 65 of 66, 47 of 50 | No photos | 1 healthy; 2 early, 1 rust |

- **V3 X2 also calls 35 of 132 early leaf spot photos healthy,** 19 of them the same as V1. The unused ResNet18 agrees for 13. So some labels are doubtful, but not all of the errors can be explained this way (see [document 04](04_ROOT_CAUSE_ANALYSIS.md)).
- "Healthy" for a sick leaf is the most dangerous mistake. **V1 told the user "healthy" for 22 of the 132 early leaf spot photos,** V3 X2 for 14.

## 4. Photos that no name can fit

Share that still got a name. Every such name is wrong.

| Photo shows | V1, cotton chosen | V1, groundnut chosen | V3 X2, both |
| --- | ---: | ---: | ---: |
| **Tomato** | **64 of 100** | **42 of 100** | 0 |
| Chilli | 71 of 100 | 60 of 100 | 0 |
| Mixed crops (PlantDoc) | 54 of 100 | 42 of 100 | 0 |
| Wheat | 2 of 300 | 6 of 300 | 0 |
| The other supported crop, known collections | 399 of 697 | 185 of 485 | 0 |
| The other supported crop, new collections | 130 of 249 | 69 of 221 | 0 |
| No crop leaf | 33 of 134 | 34 of 134 | 0 |
| **All** | **753 of 1,680 (44.8 %)** | **438 of 1,440 (30.4 %)** | **0 of 3,120** |

Tomato becomes curl virus (42 of 64) for cotton and rust (24 of 42) for groundnut. A larger test with 274 tomato photos gave 157 and 121 ([document 25](../prediction-quality/25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md)).

**V3's zeros are partly too good.** Its tomato, chilli and PlantDoc photos come from collections it learned from. Only the wheat is new to it.

| Unknown disease | V1 named | V3 X2 named |
| --- | ---: | ---: |
| Cotton: cercospora and grey mildew (65), new place for both | **53 (82 %)**, mostly leaf reddening | 0 |
| Groundnut: web blotch (116), a place that X2 knows | **58 (50 %)**, mostly Alternaria and early leaf spot | **50 (43 %)**, early and late leaf spot |
| Cotton with two conditions (170), names not judged | 66 | 78, all curl virus |

V3 X0 and X1, which do not know Kenya, named 0 of 116. **So V3 rejects unknown places, not unknown diseases.**

## 5. Small changes of the photo

748 photos, 34 changes each. All results: [sensitivity.csv](metrics/sensitivity.csv). The table shows how many photos got **another best class**, and in brackets how many switched between named and held back.

| Change | Cotton known, V1 (200) | Cotton new, V1 (156) | Groundnut known, V1 (200) | Kenya, V1 (92) | Cotton new, V3 X2 (156) | Kenya, V3 X2 (92) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Middle 95 % | 1 (6) | **18 (19)** | 6 (12) | 14 (14) | 6 (0) | 1 (6) |
| Middle 90 % | 5 (7) | **17 (28)** | 12 (14) | 24 (11) | 7 (3) | 3 (4) |
| Middle 80 % | 4 (9) | **26 (35)** | 13 (16) | 31 (19) | 11 (11) | 4 (4) |
| Turned by 90 degrees | 4 (6) | 27 (35) | 24 (25) | 29 (28) | 12 (7) | 3 (36) |
| Mirrored | 2 (2) | 19 (30) | 11 (13) | 20 (18) | 4 (3) | 3 (10) |
| Reduced to 1024 first | 0 (0) | 1 (1) | 0 (1) | 0 (0) | 2 (0) | 0 (0) |
| Reduced to 1024, JPEG 40 | 1 (2) | 14 (19) | 4 (8) | 1 (6) | 5 (0) | 0 (4) |
| Whole photo kept in shape, grey border | 0 (0) | 59 (50) | **136 (146)** | 63 (32) | 51 (22) | 12 (38) |
| V1's training step | 3 (6) | 17 (16) | 7 (10) | 11 (14) | 35 (63) | 15 (59) |

- **The reported instability is real, and mostly a problem of new places.** On known cotton 5 of 200 answers change after a 10 % crop, on new cotton 17 of 156.
- **Making the photo smaller in the app first is harmless** at 1024 points: 1 of 648 answers of V1 changed its class, and 8 of 648 with JPEG 85.
- **Never add a border or skip the turning by EXIF.** Groundnut falls from 183 to 63 right of 200 with a border, and from 183 to 172 when turned.
- **V3 depends strongly on its own input step.** With V1's live step, its right names fall from 177 to 133 (known cotton), 94 to 46 (new cotton) and 77 to 41 (Kenya). Any test of V3 must use exactly its own step.
- Swapped colours or missing normalisation make all models much worse. The present code does both steps correctly.

## 6. Quality of the photo

Software-made damage on a smaller copy. Real dark or overexposed leaf photos are missing. The table shows V1's named right / named wrong.

| Damage | Cotton known (200) | Groundnut known (200) | Cotton new (156) | Stopped by V1's photo check? |
| --- | --- | --- | --- | --- |
| None | 184 / 3 | 171 / 14 | 32 / 82 | |
| Light or strong blur, 56 points | 0 / 0 | 0 / 0 | 0 / 0 | **Yes, all** |
| Half light | 25 / 2 | 31 / 1 | 4 / 16 | Mostly |
| Quarter light | 2 / 0 | 0 / 0 | 0 / 0 | Yes |
| Overexposed | 102 / 9 | 107 / 19 | 35 / 75 | **Only partly** (66, 26 and 0 warnings) |
| Shadow on half the photo | 169 / 3 | 149 / 18 | 38 / 63 | Rarely |
| Middle covered, 25 % | 141 / 13 | 32 / 40 | 15 / 38 | Rarely |
| Four copies in one photo | 148 / 15 | 119 / 33 | 21 / 54 | No |
| Only a part of the leaf | 134 / 27 | 123 / 12 | 19 / 79 | Rarely |
| **Small leaf on a busy background** | 68 / **45** | 22 / **83** | 6 / **85** | **No, 0 or 1 warnings** |

- **Failures of the photo:** blur and darkness. The check stops them. It is even strict: with light blur the class was still right for 185 of 200 cotton photos.
- **Failures of the model:** small leaf, busy background, covered or partial leaf. **V1 mostly does not notice them.** No rule asks "is one leaf filling the photo?"
- V3 X2 names none of the 356 small cotton leaves and 6 of the 292 small groundnut leaves, all wrong.
- Severe natural damage, several real leaves and real shadows could not be separated, because no collection records them.

## 7. Confidence

| Photos | Model | Median of the best three | Median gap | Mean confidence | Really right | Calibration error (ECE) | Brier |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cotton, known | V1 | 1.00, 0.00, 0.00 | 1.00 | 98.3 % | 98.1 % | 0.008 | 0.03 |
| Cotton, Pakistan | V1 | 0.86, 0.09, 0.02 | 0.76 | 78.8 % | 31.6 % | **0.47** | 1.15 |
| Cotton, 6hm6pc3y43 | V1 | 0.97, 0.02, 0.01 | 0.94 | 90.4 % | 29.3 % | **0.63** | 1.33 |
| Cotton, 6hm6pc3y43 | V3 X2 | 0.84, 0.08, 0.03 | 0.76 | 76.7 % | 36.2 % | **0.41** | 0.94 |
| Groundnut, known | V1 | 0.99, 0.00, 0.00 | 0.99 | 93.7 % | 91.7 % | 0.03 | 0.13 |
| Groundnut, known | V3 X2 | 0.98, 0.01, 0.00 | 0.97 | 90.6 % | 90.2 % | 0.007 | 0.14 |
| Groundnut, Kenya | V1 | 0.58, 0.20, 0.08 | 0.37 | 60.6 % | 33.7 % | **0.27** | 0.90 |
| Groundnut, Kenya | V3 X2 | 1.00, 0.00, 0.00 | 0.99 | 94.9 % | 91.3 % | 0.05 | 0.15 |

**How often V1 was right at each confidence:**

| Confidence | Cotton, known | Cotton, Pakistan (288) | Cotton, 6hm6pc3y43 (58) | Groundnut, known | Groundnut, Kenya (456) |
| --- | --- | --- | --- | --- | --- |
| Below 0.50 | 2 of 4 | 12 of 38 | 1 of 1 | 3 of 8 | 53 of 167 |
| 0.50 to 0.70 | 3 of 6 | 21 of 60 | 2 of 6 | 27 of 40 | 72 of 169 |
| 0.70 to 0.90 | 9 of 10 | 23 of 78 | 6 of 12 | 60 of 86 | 39 of 95 |
| 0.90 to 0.99 | 42 of 43 | 28 of 75 | **1 of 23** | 161 of 173 | 6 of 24 |
| 0.99 and more | 420 of 422 | **9 of 37** | 7 of 16 | 388 of 390 | 0 of 1 |

**Wrong answers are as confident as right ones** on new cotton (6hm6pc3y43: median 0.97 when wrong, 0.88 when right). So no confidence limit can separate them, and **no change of the limit is recommended.**

**Can confidence separate a known from an unknown disease in new places?** 0.5 is chance, 1.0 is perfect.

| | V1 | V3 X2 |
| --- | ---: | ---: |
| Cotton, unknown disease / tomato | **0.45** / 0.60 | 0.80 / 0.96 |
| Groundnut, unknown disease / tomato | **0.40** / 0.42 | 0.82 / 1.00 |

## 8. Known and new conditions

| Condition | What we know |
| --- | --- |
| Known and new collection | Measured, sections 2 to 7 |
| Country | Known: Bangladesh, India. New: Pakistan, Kenya. **Gujarat: no photo** |
| Camera | Only stored for SAR-CLD (one camera) and 6hm6pc3y43 (three). Otherwise unknown |
| Farm, phone, growth stage, variety, weather | **Unknown** |

Country, camera, light and background change together from one collection to the next. **We cannot say which of them causes the loss.**

## 9. Reported cases, repeated

The six photos came from websites. The disease comes from the file name. All answers, also after cropping: [reported_cases.csv](metrics/reported_cases.csv).

| Photo | Chosen | V1, best three | V1 result | After a crop | V3 X2 best class | V2 crop check | Failure type | Repeated? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 Alternaria | Cotton | blight 0.55, healthy 0.29, jassids 0.09 | Ambiguous | 95 %: blight 0.70 **named** | blight 0.48 | other crop | Disease confusion, unstable | Yes |
| R2 Tomato | Cotton | reddening 0.90, curl 0.07, jassids 0.01 | **Named** | 95 %: ambiguous, 90 %: named | reddening 0.78 | other crop | Wrong crop | Yes |
| R2 Tomato | Groundnut | rust 0.78, Alternaria 0.21, nutrition 0.01 | **Named** | 80 %: ambiguous | Alternaria 0.98 | other crop | Wrong crop | Yes |
| R3 Blight | Cotton | blight 0.47, jassids 0.33, reddening 0.19 | Ambiguous | 95 %: blight 0.78 named, 80 %: jassids 0.55 | blight 0.98 | other crop | Unstable | Yes |
| R4 Target spot | Cotton | reddening 0.99, blight 0.01, variegation 0.00 | **Named** | Always named | blight 0.34 | other crop | Unknown disease | Yes |
| R5 Early leaf spot | Groundnut | early 0.36, late 0.34, Alternaria 0.23 | Ambiguous | 80 %: Alternaria 0.78 **named** | early 0.48 | groundnut | Unstable | Yes |
| R6 Late leaf spot | Groundnut | rust 0.87, late 0.08, early 0.02 | **Named** | 95 %: ambiguous, 90 %: named | late 0.91 | other crop | Rust confusion | Yes |

- **V3 X2 held back all of them** with "crop not sure". Its best class fits the file name for R3, R5 and R6.
- **The V2 crop check takes four of the five cotton and groundnut leaves for another crop.** It would stop the tomato, but also the right leaves.
- V1's crops start from the original photo. Document 25 cut the photo after another step, so single values differ slightly, not the conclusion.

Up to five more examples for each failure type, crop and model, with all details: [cases.csv](metrics/cases.csv).

## 10. How to repeat

| Step | Command, from the project folder | Time |
| --- | --- | --- |
| Inventory, speed | `ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/inventory.py`, then again with `speed` | under 1 minute each |
| Shooting series | Same, `check_leakage.py` | 1 minute |
| Run the models | Same, `run_models.py base` and `run_models.py variants` | 3 and 9 minutes |
| Tables | Same, `analyse.py` | under 1 minute |
| Reported cases | Same, `reported_cases.py <folder with the photos>` | under 1 minute |
| Checks | `ml/.venv/Scripts/python.exe -m pytest docs/ai-audit/model-improvement/scripts/test_scripts.py -p no:cacheprovider` | 10 seconds |

The scripts write only to [metrics](metrics). The photos are not in the repository.
