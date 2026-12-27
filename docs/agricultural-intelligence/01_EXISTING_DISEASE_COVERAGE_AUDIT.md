# 01. Existing disease coverage audit

What the current models can recognise, what they were trained on, and where they are weak. Measured on 2026-12-26 from the training records in `ml/experiments/e1/data/`.

**Main findings**

- The models know 9 cotton problems and 7 groundnut problems, plus healthy leaves for each crop.
- **No photo comes from Gujarat.** Cotton photos are from Bangladesh; groundnut photos are from Karnataka and West Bengal.
- Most classes come from a single dataset, so a model can learn the dataset's look instead of the disease.
- **Some test photos show the same leaf as a training photo.** Leaving out all close matches lowers the V2 scores only slightly.
- On new photos from Kenya, both V1 and V2 do badly. Published scores should not be read as field accuracy.

## Classes and photo counts

The split below was used for V2. V1 used an earlier split, and only 82 cotton and 96 groundnut photos were held back from both.

| Cotton class | Train | Validation | Test | Total | Source |
| --- | ---: | ---: | ---: | ---: | --- |
| alternaria_leaf_spot | 111 | 24 | 23 | 158 | Ripon |
| bacterial_blight | 305 | 65 | 65 | 435 | SAR-CLD 250, Ripon 185 |
| curl_virus | 298 | 64 | 64 | 426 | SAR-CLD |
| fusarium_wilt | 220 | 49 | 47 | 316 | Ripon |
| healthy | 298 | 64 | 64 | 426 | SAR-CLD 252, Ripon 174 |
| herbicide_growth_damage | 196 | 42 | 42 | 280 | SAR-CLD |
| leaf_hopper_jassids | 158 | 34 | 33 | 225 | SAR-CLD |
| leaf_reddening | 404 | 87 | 87 | 578 | SAR-CLD |
| leaf_variegation | 81 | 17 | 18 | 116 | SAR-CLD |
| verticillium_wilt | 204 | 44 | 43 | 291 | Ripon |
| **Total** | 2275 | 490 | 486 | 3251 | |

| Groundnut class | Train | Validation | Test | Total | Source |
| --- | ---: | ---: | ---: | ---: | --- |
| alternaria_leaf_spot | 314 | 67 | 67 | 448 | West Bengal |
| early_leaf_spot | 620 | 133 | 132 | 885 | Karnataka |
| healthy | 1070 | 229 | 230 | 1529 | Karnataka 929, West Bengal 600 |
| late_leaf_spot | 482 | 103 | 104 | 689 | Karnataka |
| leaf_spot_combined | 302 | 65 | 65 | 432 | West Bengal |
| nutrition_deficiency | 230 | 49 | 50 | 329 | Karnataka |
| rosette_virus | 66 | 14 | 15 | 95 | West Bengal |
| rust | 242 | 52 | 52 | 346 | Karnataka 226, West Bengal 120 |
| **Total** | 3326 | 712 | 715 | 4753 | |

The class number each model outputs is the class's position in the tables above, starting at 0. This order is fixed in `ai-service/model_registry.json`.

## Models

| | V1 (default) | V2 (off by default) |
| --- | --- | --- |
| Disease model | EfficientNet-B0 per crop | EfficientNet-B0 per crop |
| Checks before naming a disease | Low-confidence flag and photo quality warnings | Photo quality, crop check, unfamiliar-photo check |
| Wrong crop or not a plant | Not detected | Rejected |
| Files | `ml/models/*_efficientnet_b0_best.pt` | `ml/experiments/e5b2/inference_artifacts/checkpoints/` |
| Response | `predicted_class`, `confidence`, `low_confidence`, `top_3`, `quality_warnings` and others | A `status`, plus a label only when accepted |

Full response format: [API contract](../ai-audit/67_FASTAPI_API_CONTRACT.md). Scores: [readiness report](../ai-audit/89_AI_SERVICE_PRODUCTION_READINESS.md).

## Is the test set independent?

| Check | Cotton | Groundnut |
| --- | ---: | ---: |
| Identical files in more than one split | 0 | 0 |
| Test photos very similar to a training photo | 104 of 486 | 91 of 715 |
| V2 macro F1, all test photos | 0.9713 | 0.9420 |
| V2 macro F1 without those photos | 0.9678 | 0.9369 |

We looked at 12 of the matched pairs. About 8 were clearly the same leaf photographed twice; the others were different healthy leaves that look alike. So the counts are a warning sign, not an exact number. The worst class is cotton verticillium_wilt, with 24 of 43 test photos matched.

No dataset records which farm or plant a photo came from, so leakage between photos of the same farm cannot be measured.

## Test on a new source

Both models were tested on 616 groundnut photos from Kenya that they had never seen. This table covers the 459 photos in the four classes they share.

| | V1 | V2 disease model, without its crop check |
| --- | ---: | ---: |
| Macro F1 | 0.42 | 0.48 |
| Early leaf spot found | 28% | 29% |
| Healthy found | 64% | 58% |
| Late leaf spot found | 5% | 28% |
| Rust found | 57% | 74% |

V2's crop check did not recognise any of the 616 photos as groundnut, so V2 as a whole would give no diagnosis. That is safe but not useful. These are close-up photos of picked leaves on coloured backgrounds, so this is a hard test and does not predict results in Gujarat. V1 would name a disease and often be wrong.

## Problems with the labels

| Class | Problem |
| --- | --- |
| rosette_virus | Our sources do not confirm rosette in India. The photos may show another virus. Only 95 photos. Results are now marked `EXPERT_VERIFICATION_REQUIRED` (document 10) |
| nutrition_deficiency | Does not say which nutrient is short, so it cannot support specific advice |
| leaf_spot_combined | Overlaps early and late leaf spot |
| leaf_variegation | Describes how a leaf looks, not a cause |
| fusarium_wilt, verticillium_wilt | Hard to tell apart from a leaf. The stem must be cut open |

## What is missing

23 knowledge base entries have no class in V1 or V2. Those rated high for Gujarat are cotton grey mildew, target spot, root rot and parawilt, and groundnut bud necrosis, stem rot, collar rot, dry root rot and aflatoxin risk. The full list is in document 04.

## Strategy

1. Give farmers reviewed information for every important disease, even when no model can recognise it.
2. Collect Gujarat photos, recording farm and plant, before training anything for production.
3. Keep V1 and V2 as they are. Test any new model as a separate experiment.
