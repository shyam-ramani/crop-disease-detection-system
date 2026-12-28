# 02. What V1, V2 and the experiments learned from

For the project lead, reviewers and the AI team. 26 December 2026.

> **Every trained model in this project is for research only.** All of them started from ImageNet weights. Every V1 and V2 model also learned from at least one dataset with conflicting licence statements.
>
> Retraining or fine-tuning any of them **does not remove** those questions. No model file was changed for this audit.

"Verified" and the other evidence labels are explained in the [dataset inventory](01_COMMERCIAL_DATASET_INVENTORY.md#how-to-read-this-page).

## How we checked

| Check | Result | Kind of evidence |
| --- | --- | --- |
| Hash of every model file | 19 weight files, 16 different models. Three are exact copies made for export | Verified |
| V1 against the [approved list](../../../ai-service/model_registry.json) | Same hashes | Verified |
| Training code and settings | [V1 code](../../../ml/training/train_baseline.py) and the settings of E1 to E7 load ImageNet weights | From the repository |
| Weights compared with the ImageNet files | See the next section | Verified |
| Training lists against the saved hashes | E2, E3 and E4 match exactly | Verified |
| V1 and E1 training lists | No hash was saved. V1's photo counts and class weights match its list exactly | Verified match, but **high confidence, not proof** |

## The ImageNet weights are still inside

We compared each trained model, layer by layer, with the ImageNet file that the code downloads.

| Models | Finding |
| --- | --- |
| All 12 EfficientNet-B0 models: V1, V2 and experiments | 104 of 211 shared blocks of numbers are **exactly identical** to the ImageNet file. All the early layers are unchanged |
| Two ResNet18 models | 30 of 60 are exactly identical |
| Two crop check models (MobileNetV3-Small) | All layers changed a little. They remain almost the same as ImageNet (median similarity 0.9995 out of 1) |

So the link is measured, not only written in the settings.

## V1: the default models

| | Cotton | Groundnut |
| --- | --- | --- |
| File | `ml/models/cotton_efficientnet_b0_best.pt` | `ml/models/groundnut_efficientnet_b0_best.pt` |
| Hash starts with | `f88e6e5e528f` | `2945f7618795` |
| Design | EfficientNet-B0, 10 classes | EfficientNet-B0, 8 classes |
| Starting weights | ImageNet (IMAGENET1K_V1) | ImageNet (IMAGENET1K_V1) |
| Training photos | 4,592, half of them altered copies | 6,656, half of them altered copies |
| No conflict found | SAR-CLD-2024: 2,984 | 22p2vcbxfk: 4,280 |
| **Conflicting licence** | **t9hgvk2h9p: 1,608 (35%)** | **x6x5jkk873: 2,376 (36%)** |
| Confidence setting (temperature) | Tuned on photos from the same datasets | Same |

## V2: off by default

| Part | Hash starts with | Training photos | From sources with a conflict or unknown owners |
| --- | --- | --- | --- |
| Cotton disease model (E3-A) | `a9ce83b1f8b1` | 2,275 | t9hgvk2h9p: 787 (35%) |
| Groundnut disease model (E4) | `9ab0cf2c62f4` | 3,326 | x6x5jkk873: 1,186 (36%) |
| Crop check, weighted (E5-B2) | `ef001df63fbb` | 10,435 from 12 sources | Four conflicted datasets: 4,045 (39%). PlantDoc: 1,648 (16%) |
| Unknown-photo check, cotton | `9451dbd88ba0` | Averages computed from the 2,275 cotton photos | Same as the cotton model |
| Unknown-photo check, groundnut | `c1926c8088ba` | Averages computed from the 3,326 groundnut photos | Same as the groundnut model |
| Photo quality check | No learned weights | Limits only | Some limits were tuned on project photos |

- The four conflicted datasets in the crop check are t9hgvk2h9p (787), x6x5jkk873 (1,186), chilli tf9dtfz9m6 (1,352) and tomato rnbsw72zb5 (720).
- V1 and V2 use **different** weights, but the same four disease datasets.
- The unknown-photo check was tuned and tested with 640 photos of other crops, from the same chilli, tomato, wheat and PlantDoc sources.

## Experiments and older models

| Model | Hash starts with | Data | Starting weights |
| --- | --- | --- | --- |
| ResNet18 cotton, groundnut | `625094fadc0f`, `ce993c7fd28f` | Settings match the V1 lists | ImageNet |
| E1 cotton, groundnut | `9825efee23fe`, `0f10edc1218b` | Same four disease datasets | ImageNet |
| E2 cotton, groundnut | `ae09c9618d66`, `0847bf3cf3f4` | Same | ImageNet |
| E3-A groundnut | `65b44db89ca4` | x6x5jkk873 and 22p2vcbxfk | ImageNet |
| E3-B cotton, groundnut | `fe644d3186c4`, `c692dda5df48` | Same four disease datasets | ImageNet |
| Crop check, unweighted | `764dec4bedcd` | Same as the V2 crop check | ImageNet |
| E7 groundnut web blotch | `339dbce75019` | 460 Kenyan photos, Zenodo 17053222 | ImageNet |

The E7 model stays blocked. Its [record](../../../ml/experiments/e7_missing_diseases/experimental_registry.json) says that it cannot be selected and is not approved for India. Its companion file (`eb843913a8f8`) stores numbers computed from every training photo.

## Things that also carry the history

A new model could take in the old questions without using an old weight file. Keep these out of commercial training too:

- Labels suggested by V1, V2 or an experiment.
- A new model taught to copy the answers of an old one.
- Averages, limits and confidence settings computed from research photos.
- Altered, cropped or resized copies of research photos, and synthetic photos made from them.

**Legal question:** whether a trained model legally "contains" its photos or starting weights is unsettled for us. We take the cautious view and treat it as if it does.

## Evaluation limits

- On photos that neither version had seen, cotton scored 0.963 (V1) and 0.976 (V2) on 82 photos. Groundnut scored 0.958 for both on 96. See the [readiness report](../../ai-audit/89_AI_SERVICE_PRODUCTION_READINESS.md).
- These are small public sets. **There is no Gujarat field test**, so they do not show how a product would perform.
- Testing a commercial model on non-commercial photos may itself be commercial use. Test photos need the same checks as training photos.

## Backups

A backup from 26 December 2026 holds 34 files with a list of hashes. The [final report](09_FINAL_COMMERCIAL_READINESS_REPORT.md#checks-at-the-end) gives the latest comparison.

## Gaps in the history

| # | Gap | Effect | Who |
| --- | --- | --- | --- |
| M1 | V1 and E1 saved no hash of their training list | Strong match, but no final proof | Member 1: record this; do not edit the old settings |
| M2 | Training settings do not record licences | Lineage had to be rebuilt by hand | Member 1, in any future pipeline |
| M3 | Starting weights were chosen by name, not by a saved hash | We matched them afterwards | Member 1, in any future pipeline |
