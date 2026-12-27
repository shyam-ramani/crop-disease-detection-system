# 01. Which photos can test the crop check

For the project lead and the AI team. 26 December 2026. Written before the test tool.

> **We can measure how the crop check treats known datasets, other crops and three outside photo sources. We cannot measure real non-plant photos, and nothing here shows how it would do in Gujarat.**

The idea under test: V2's crop check looks at a photo first, and V1 names a disease only if the check says "this is the crop you chose".

## Starting point

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Git status | Nothing staged, 20 files modified, 57 untracked entries. All are earlier work and stay as they are |
| Model, configuration and manifest files | 52 of 52 match their recorded hashes. 32 of 32 model files match the backup |
| Default version | V1. V2 is switched off |
| Reports read first | [Phase 1](../09_FINAL_AI_RELIABILITY_REPORT.md), [V2 trial](../v2-staging-trial/07_FINAL_V2_STAGING_TRIAL_REPORT.md), [MPO](../mpo-compatibility/05_FINAL_MPO_COMPATIBILITY_REPORT.md) |

## Photo groups

"Seen" means used for training, validation or settings. Every count is of photos we have on disk and can use.

| Group | Photos | Seen by V1? | Seen by the crop check? | Good for |
| --- | ---: | --- | --- | --- |
| **A. Strictly independent** (test photos of both) | 82 cotton, 96 groundnut | No | No, but its training used the same datasets | Everything |
| **B. Contaminated for V1** (the rest of the crop check's test photos) | 404 cotton, 619 groundnut | Most: 347 and 509 trained V1, 57 and 110 were its validation photos | No, same note | False rejections only. V1 looks too good here |
| **C. New location, known classes** | 58 cotton, 500 groundnut | No | No, and the source is new too | False rejections, blocked correct answers |
| **G. New location, unknown disease** | 65 cotton, 116 groundnut | No | No, new source | Wrong names, false rejections |
| **D1. Other crops, known sources** | 1,801 | No | No, same datasets as its training | Wrong-photo protection |
| **D2. Other crop, new source** (chilli, web collection) | 561 | No | No, new source | Wrong-photo protection |
| **E1. Cotton sent as groundnut, or the reverse** | 1,201 | See A and B | See A and B | Wrong-photo protection |
| **E2. The same with new-location photos** | 739 | No | No, new source | Wrong-photo protection |
| **F. Real non-plant photos** | **0** | – | – | **Unavailable** |
| **H. Camera files (MPO)** | 115 of the 123 new-location cotton photos | No | No | Overlaps with C and G, not extra photos |

Groups A, C and G were already used in earlier trials to *measure* the models. Nobody changed a model or a setting because of them.

## Sources

| Source | Crop | Origin, as published | Labels |
| --- | --- | --- | --- |
| SAR-CLD-2024 (b3jy2p6k8w) | Cotton | Gazipur, Bangladesh | Publisher only |
| Ripon (t9hgvk2h9p) | Cotton | Bangladesh | Publisher only |
| 22p2vcbxfk ("10361") | Groundnut | Karnataka, India | Publisher only. Some early leaf spot labels look doubtful |
| x6x5jkk873 ("1720") | Groundnut | West Bengal, India. Not checked | Publisher only |
| Zenodo 17053222 | Groundnut | Kenya | Publisher only. Method not documented |
| AgML copy of 6hm6pc3y43 | Cotton | Unclear. One photo has a position in central India | Publisher only. A copy mentions synthetic pictures |
| Chilli, tomato (2), wheat (2), PlantDoc | Other | Various. PlantDoc is from the web | Only "not cotton or groundnut" matters |
| Chilli, Kaggle (ravindubandara3002) | Chilli | Web pictures and greenhouse photos, origin unclear | Same |

**No label in this project has been checked by a plant disease expert.** We therefore say that V1 "agrees with the published label", not that it is right.

## Label reliability

| Mark | Photos |
| --- | --- |
| Published label | SAR-CLD, Ripon, 10361 and 1720, except the classes below |
| **Uncertain label** | All Kenyan and AgML photos; groundnut early leaf spot and rosette; cotton leaf variegation, which is not a diagnosis |

Results are given separately for both marks.

## The new chilli photos

The crop check never saw this dataset. Earlier work left it out because the origin is unclear. Its status stays **quarantined**: we only measure with it, and it may not train anything.

- The folders `test` and `valid` hold 592 photos. We did not use `train`, which is mostly artificial copies.
- We removed 8 exact copies, 8 near copies, 1 photo close to a crop-check photo, and 14 flipped or rotated pictures. **561 remain.**
- Many show fruit, whole plants or seedlings, not single leaves. Some were sharpened heavily.

## Overlap we checked

- The crop check and V2's disease models use the same split. No crop-check test photo is in its training or validation list.
- No Kenyan or AgML photo is in any training list, by hash.
- Near copies exist inside the sets. The 486 cotton photos form 475 groups, 715 groundnut 670, 616 Kenyan 500, and 1,801 other-crop photos 910. Confidence intervals treat photos as independent, so they are a little too narrow.

## Missing

| Missing | Effect |
| --- | --- |
| Real non-plant photos: 650 are listed, 0 are on disk | We cannot test soil, tools or surroundings |
| Photos of people and animals: never existed | Same |
| Blurry and dark photos: 480 were lost | We cannot test bad photos |
| Gujarat field photos: none | No statement about Gujarat is possible |
| Phone photos with known origin | Unknown effect of phone cameras |
| Expert labels: none | "Correct" always means "same as the publisher" |

Drawings and noise from our automatic tests are used too, but reported as **generated pictures**, never as real evidence.

## Limits of a fair comparison

- Groups A, B, D1 and E1 come from the datasets that trained the crop check. They show the best case.
- Groups C, G, D2 and E2 are new to it, but they are only three sources, and each has its own style of photo.
- 927 of the 1,801 other-crop photos are one wheat dataset. We show results without it as well.
- 17 of the 123 AgML photos are larger than 10 MB. The service would refuse them because of size, and the app's 5 MB limit would refuse nearly all. We still test them, because the question here is the crop check.
