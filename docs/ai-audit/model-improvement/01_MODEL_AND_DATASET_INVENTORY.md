# 01. Inventory of models and photos

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Status: read-only inventory. No model, photo, label or setting was changed.**

> 1. **V1 learned each crop from only two photo collections,** and 14 of its 18 classes come from a single one.
> 2. **The larger cotton collection (2,137 photos, 7 classes) is one camera on 4 days.** Its test photos were taken seconds away from its training photos.
> 3. No photo is known to come from Gujarat. No label was checked by an expert of this project.

## 1. Models

22 model files exist. All checksums, sizes and class lists are in [models.csv](metrics/models.csv).

| Generation | Files | Task and classes | Status |
| --- | --- | --- | --- |
| **V1 cotton** | [cotton_efficientnet_b0_best.pt](../../../ml/models/cotton_efficientnet_b0_best.pt), sha256 `f88e6e5e…` | 10 classes | **Production default** |
| **V1 groundnut** | [groundnut_efficientnet_b0_best.pt](../../../ml/models/groundnut_efficientnet_b0_best.pt), sha256 `2945f761…` | 8 classes | **Production default** |
| V1, not chosen | Two ResNet18 files, 44.8 MB each | Same classes as V1 | Unused. Useful here to compare designs |
| **V2 crop check** | `mobilenet_v3_small_gate_weighted_best.pt`, sha256 `ef001df6…` | Cotton, groundnut, other crop, no plant | Off by default. Shadow mode only measures |
| V2 disease models | Cotton E3a, groundnut E4 | 10 and 8 classes | Off by default |
| E1 to E4 | 9 files | Steps towards V2: clean preparation, stronger picture changes, label smoothing, learning rates, focal loss | Research |
| Web blotch E7 | 1 file with a novelty file | 5 groundnut classes | Experimental, not enabled |
| **V3 X0, X1, X2** | `v3_x0_best.pt`, `v3_x1_best.pt`, `v3_x2_best.pt` (sha256 `7e883913…`) | One model: 10 cotton, 7 groundnut, "other crop" | **REVIEW_REQUIRED**, research only |

The files of the V2 service folder are exact copies of E3a, E4 and the weighted crop check.

| Property | V1 | V2 crop check | V3 X2 |
| --- | --- | --- | --- |
| Design | EfficientNet-B0, 4.0 million weights, 16.4 MB | MobileNetV3-Small, 1.5 million, 6.2 MB | EfficientNet-B0, 4.0 million, 16.4 MB |
| Input step | Squeezed to 224 x 224, bilinear | Shorter side 256, middle 224 | Shorter side 256, JPEG 92, squeezed to 224 x 224 |
| Colour values | ImageNet mean and spread | Same | Same |
| Temperature | Cotton 1.0989, groundnut 1.4766 | 1.6212 | 1.0063 |
| Holds back | Below 0.70, poor photo, rosette | Best two answers less than 0.30 apart | Cotton below 0.50, groundnut below 0.72; also "crop not sure" and "unfamiliar" |
| Knows "unknown" | **No** | Not for diseases | Partly |
| Checks the crop | **No** | This is its only task | Built in |
| Training | Seed 42, 4 + 12 rounds, AdamW, class weights, one changed copy per photo | See [document 49](../49_E5B2_TRAINING_IMPLEMENTATION_REPORT.md) | Seed fixed, 7 to 9 minutes, 813 MB graphics memory |
| Registry | [model_registry.json](../../../ai-service/model_registry.json) | Own settings in `e5b2/inference_artifacts` | [candidate_registry.json](../../../ml/v3_candidate/candidate_registry.json), not read by the service |

**A mismatch in V1:** its training copies were made with Lanczos and JPEG 95, the live service uses bilinear without JPEG. The effect is in [document 02](02_COMPREHENSIVE_ERROR_ANALYSIS.md#5-small-changes-of-the-photo).

## 2. Photo collections

12,927 photos are in the V3 list. Counts for each class and split: [photos_by_source_and_class.csv](metrics/photos_by_source_and_class.csv). Formats, sizes and licences: [photos_by_source.csv](metrics/photos_by_source.csv).

| Collection | Photos | Place, as published | Learned by | Notes |
| --- | ---: | --- | --- | --- |
| Cotton SAR-CLD-2024 | 2,137 | Bangladesh | V1, V2, V3 | 800 x 800. **One camera, 4 days** |
| Cotton Ripon | 1,373 | Bangladesh | V1, V2, V3 | 700 x 700. 224 exact copies, 51 photos in groups with two labels. **Licence unresolved** |
| Groundnut 10361 | 3,058 | India | V1, V2, V3 | 1200 x 800 |
| Groundnut 1720 | 1,720 | India | V1, V2, V3 | 4624 x 3472. 25 exact copies. **Licence unresolved** |
| Groundnut Zenodo 17053222 | 630 | Kenya | V3 X2 | 4 photos in groups with two labels |
| Cotton CoSEV | 485 | Punjab, Pakistan | V3 X2 | 170 photos show two conditions |
| Cotton 6hm6pc3y43 | 132 | **Not stated** | None | 6000 x 4000. 8 exact copies |
| Cotton Zenodo 17011709 | 858 | Stated: Southern Punjab. **Origin unclear** | None | Sick leaves without a disease name |
| Chilli, tomato, PlantDoc | 2,100 | Mixed | V3, as "other crop". V2 learned other photos of some of these collections | V1 never saw them |
| Wheat | 300 | Mixed | Neither V1 nor V3 | Partly on black paper |
| Photos without a leaf | 134 | Web | Partly V2 | |

Field or studio, growth stage, plant variety, farm and phone are **unknown** for almost all photos.

## 3. Splits

| | Training | Tuning | Test, known collections | Test, new collections |
| --- | ---: | ---: | ---: | ---: |
| V1 cotton | 2,296 (+ 2,296 changed copies) | 493 | 492 | None planned |
| V1 groundnut | 3,328 (+ 3,328 changed copies) | 713 | 712 | None planned |
| V3 X2, all crops | 7,477 | 1,603 | 1,182 | 190 (known collections of X2) and 914 (outside) |

## 4. Quality of the splits

Checked again with [check_leakage.py](scripts/check_leakage.py). Results: [leakage.json](metrics/leakage.json).

| Check | Cotton V1 | Groundnut V1 |
| --- | --- | --- |
| Same file in two splits | 0 | 0 |
| Recorded near-duplicate group in two splits | 0 | 0 |
| Test photos with a very similar training photo (at most 4 of 64 fingerprint points differ) | 33 of 492 | 10 of 712 |
| **Same shooting series in training and test** | **Yes, all 6 series of SAR-CLD** | Cannot be checked, no camera times |

**The important new finding:** 313 of 319 SAR-CLD test photos have a training photo with the same label taken **within 10 seconds**. All 319 have one within a minute, and the median is 1 second. So the test asks "do you recognise this moment?", not "do you recognise this disease?".

- All photos of herbicide damage come from **one** series, leaf variegation from two, blight, healthy and jassids from three.
- The other three old collections store no camera time. Their numbered files are also split at random, so the same problem is likely there but not proven.
- V3 uses the same split of these collections and has the same problem.

**Class balance.** The largest class has 5.0 times as many V1 training photos as the smallest for cotton (404 to 81) and 16.2 times for groundnut (1,071 to 66). Class weights reduce this only partly.

**One collection per class.** For V1, only cotton blight, cotton healthy, groundnut healthy and groundnut rust come from two collections. All other 14 classes come from one.

**Doubtful labels**

| Case | Photos |
| --- | ---: |
| Same photo, two labels | 67 in 33 groups |
| Rosette from India, label disputed | 95 to 100 |
| "Early and late together" next to separate early and late classes | 432 used by V1 |
| Early leaf spot that a model calls healthy | V1 33 of 132 test photos, V3 X2 35, both 19. [61 photos are packed for two experts](../../ai-reliability/phase-1-remaining-validation/05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md) |
| V1 and V3 agree with each other, not with the publisher | 35, see [labels_to_check.csv](metrics/labels_to_check.csv) |

**Licences.** Two of the four V1 collections have a record that says CC BY 4.0 and an article that says something stricter. This is open and not a legal opinion.
