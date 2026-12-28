# 03. Comparison of V1, V2 and V3

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Status: comparison for a decision. V1 stays the default, V2 stays off, V3 stays research. Nothing here is a reason to release a model.**

> 1. **On known collections V1 and V3 X2 are equally good.** V3 X2 names less.
> 2. **V3 X2 is much safer for wrong crops,** but most of these crops come from collections it learned from.
> 3. **V3 X2 gains only in the places that were added to its training.** In the one collection with diseases that is new to both, it recognises 21 of 58 leaves, V1 17 of 58.

## 1. Roles

| | V1 | V2 | V3 |
| --- | --- | --- | --- |
| Task | Disease of the chosen crop | Crop check, disease, unfamiliar photo | One model for both crops and "other crop" |
| Used by the app | **Yes, default** | No, off | No, not connected |
| Compared here | Yes | Crop check only | X2 mainly, X0 and X1 for reasons |

**V2's disease models are not compared.** They learned some of the photos in this test, so their numbers would be too good.

## 2. V1 and V3 X2 on the same photos

| Metric | Cotton V1 | Cotton V3 | Groundnut V1 | Groundnut V3 |
| --- | ---: | ---: | ---: | ---: |
| **Known collections, photos** | 485 | 485 | 697 | 697 |
| Accuracy | 98.1 % | 98.6 % | 91.7 % | 90.2 % |
| 95 % interval | 96.5 to 99.0 % | 97.0 to 99.3 % | 89.4 to 93.5 % | 87.8 to 92.2 % |
| Macro precision | 98.2 % | 98.9 % | 94.4 % | 92.7 % |
| Macro recall | 98.2 % | 98.7 % | 91.7 % | 91.1 % |
| Macro F1 | 98.2 % | 98.8 % | 92.8 % | 91.7 % |
| Weakest class, recall | Fusarium 94 % | Verticillium 95 % | **Early leaf spot 73 %** | **Early leaf spot 70 %** |
| Named right / wrong | 458 / 4 | 435 / 3 | 601 / 38 | 541 / 26 |
| Calibration error / Brier | 0.008 / 0.03 | 0.013 / 0.03 | 0.032 / 0.13 | 0.007 / 0.14 |
| **Place added for V3 X2 only** | Pakistan, 98 | same | Kenya, 92 | same |
| Accuracy | 31.6 % | 100 % | 33.7 % | 91.3 % |
| Named right / wrong | 19 / 44 | 93 / 0 | 7 / 17 | 77 / 6 |
| Calibration error | 0.47 | 0.01 | 0.27 | 0.05 |
| **New for both** | 6hm6pc3y43, 58 | same | **No such photos** | **No such photos** |
| Accuracy | **29.3 %** | **36.2 %** | - | - |
| Named right / wrong / held back | 14 / 37 / 7 | 1 / 0 / 57 | - | - |
| Calibration error | 0.63 | 0.41 | - | - |
| **Healthy leaves, new for both** (500) named right / wrong | 430 / 10 | 178 / 0 | - | - |
| **Wrong crop or no leaf, named** | 753 of 1,680 | 0 of 1,680 | 438 of 1,440 | 0 of 1,440 |
| Tomato, named | 64 of 100 | 0 of 100 | 42 of 100 | 0 of 100 |
| **Unknown disease, held back** | 12 of 65 | 65 of 65 | 58 of 116 | 66 of 116 |
| **Middle 90 % of the photo, class changed**, known | 5 of 200 | 2 of 200 | 12 of 200 | 10 of 200 |
| Same, new places | 17 of 156 | 7 of 156 | 24 of 92 | 3 of 92 |
| Other model's input step, right names, known | 187 to 190 | **177 to 133** | 175 to 176 | **160 to 130** |
| Calculation, processor / graphics card | 20 / 11 ms | 21 / 11 ms | 20 / 11 ms | same model |
| Graphics memory, peak | 61 MB | 61 MB | 61 MB | same model |
| Size on disk | 16.4 MB | 16.4 MB for both crops | 16.4 MB | same file |

Recall and precision for each class: [per_class.csv](metrics/per_class.csv). Times are the median for one photo without reading and resizing ([speed.json](metrics/speed.json)). Main memory was not measured.

**What cannot be compared fairly**

| Comparison | Why |
| --- | --- |
| Pakistan and Kenya | V3 X2 learned other photos of the same collections. **This shows what new data does, not that V3 is a better design** |
| Groundnut in a place that is new for both | No collection is left |
| Wrong crops | V3 learned from the tomato, chilli and PlantDoc collections. V1 never had an "other crop" class |
| Confidence | V3's confidence counts only the classes of the chosen crop. Its crop and "unfamiliar" rules are separate |
| Rosette | V3 has no such class |
| Limits | V3's limits were tuned on Kenya and Pakistan too. V1 has one general limit |

## 3. What changed V3: X0, X1 and X2

| | X0: V1's recipe, joint model | X1: stronger picture changes | X2: X1 plus Kenya and Pakistan |
| --- | ---: | ---: | ---: |
| Pakistan, right class of 98 | 36 | 34 | **98** |
| Kenya, right class of 92 | 19 | 45 | **84** |
| 6hm6pc3y43, right class of 58 | **30** | 22 | 21 |
| Web blotch named, of 116 | 0 | 0 | **50** |

- **Only new data from the same place helped much.**
- More places did not help for the next new place: 30, 22 and 21 of 58. With 58 photos this may be chance.
- X2 lost X0's and X1's caution in Kenya. It now trusts the place, and with it an unknown disease.

## 4. The V2 crop check alone

| Photos | Photos | Best answer is the right crop | Same, and sure enough |
| --- | ---: | ---: | ---: |
| Cotton, known collections, partly learned | 485 | 485 | 484 |
| Groundnut, known collections, partly learned | 697 | 696 | 695 |
| **Cotton, Pakistan** | 485 | **96** | **58** |
| **Cotton, 6hm6pc3y43** | 123 | **38** | **29** |
| Cotton, origin unclear | 856 | 600 | 529 |
| **Groundnut, Kenya** | 630 | **0** | **0** |
| Tomato, collections of a kind it knows | 100 | 100 | 100 |
| No crop leaf, partly learned | 134 | 116 | 116 |

It costs 6 ms, 42 MB of graphics memory and 6.2 MB on disk. It would stop tomato, but also most real leaves from new places. **It must not guard V1 without a new decision** ([document 27](../prediction-quality/27_CROP_IDENTITY_SHADOW_MODE_REPORT.md)).

## 5. Does another design help?

The unused ResNet18 learned from the same photos with the same recipe as V1.

| Photos | V1, EfficientNet-B0, right | ResNet18, right | V1 named wrongly | ResNet18 named wrongly |
| --- | ---: | ---: | ---: | ---: |
| Cotton, known (485) | 476 | 473 | 4 | 6 |
| Cotton, Pakistan (288) | 93 | 93 | 124 | 127 |
| Cotton, 6hm6pc3y43 (58) | 17 | 18 | 37 | 38 |
| Groundnut, known (697) | 639 | 641 | 38 | 41 |
| Groundnut, Kenya (456) | 170 | 112 | 72 | 223 |
| Tomato as cotton / groundnut (100) | - | - | 64 / 42 | 78 / 58 |

**Two different designs fail in the same places.** ResNet18 has nearly three times as many weights and is not better. It has no fitted temperature, so its numbers of names are not exactly comparable, but its right classes are.
