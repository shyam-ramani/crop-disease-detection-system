# 25. Why V1 rejects good photos and names diseases on the wrong crop

For: the project lead, Member 1, Member 2 and reviewers. Date: 27 December 2026.

**Final classification: ROOT_CAUSE_IDENTIFIED for the behaviour of the software. The exact visual reason inside the model is not proven.**

> 1. **Good photos are held back because the disease model is unsure on photos from places it has not learned.** The photo check, the calibration, the backend and the app are not the cause.
> 2. **A tomato leaf gets a cotton disease because V1 must choose one of its cotton classes.** Nothing in V1 checks the crop.
> 3. **The wrong names are the larger danger.** On cotton photos from a new source V1 gave 51 names, and 37 were wrong.
> 4. **A lower limit would make this worse.** A new crop check and photos from more places are needed.
>
> No service code, model, limit or setting was changed. Two decisions are needed, see section 12.
>
> **Corrected later on the same day:** some figures about the V2 crop check in section 7 are too good. No conclusion changes, see [section 13](#13-correction-of-27-december-2026).

"Right" always means "same as the publisher's label". No agriculture expert has checked any label. No photo comes from Gujarat, so nothing here is field validation.

## Real UI Failure Reproduction

The original files were found on the project computer and sent through the real V1 address, then through the real display code of the backend and the app. All three results match the screenshots.

| | Case 1 | Case 2 | Case 3 (third screenshot) |
| --- | --- | --- | --- |
| File | Alternaria-leaf-spot-disease-cotton-plant-leaf_wide.webp | early-blight-of-tomato-6.webp | Bacterial-Blight-angular-shape-400x347.jpg |
| Chosen crop | Cotton | Cotton | Cotton |
| Shown in the app | No reliable result, Uncertain, "The photo looks like more than one condition..." | Possible: Cotton - Leaf Reddening, 90 %, Curl Virus 7.4 %, Leaf Hopper Jassids 0.9 % | Same as case 1 |
| Status of the AI service | AMBIGUOUS | ACCEPTED | AMBIGUOUS |
| Best three classes | bacterial_blight 0.549, healthy 0.290, leaf_hopper_jassids 0.094 | leaf_reddening 0.900, curl_virus 0.074, leaf_hopper_jassids 0.009 | bacterial_blight 0.467, leaf_hopper_jassids 0.325, leaf_reddening 0.194 |
| Raw score of the best two (logits) | 2.10 and 1.40 | 1.72 and -1.02 | 2.72 and 2.32 |
| Photo check | Passed: sharpness 91 (limit 76), light 77 (35 to 225) | Passed: 313 and 117 | Passed: 381 and 128 |
| **Reproduced?** | **Yes** | **Yes, to the last digit shown** | **Yes** |

Code path, all three cases: `_build_response` in [routes.py](../../../ai-service/app/api/routes.py#L90), `predict` in [predictor.py](../../../ml/inference/predictor.py#L86), `decide` in [decision.py](../../../ai-service/app/core/decision.py#L40), `toPublicPrediction` in [prediction-decision.ts](../../../backend/src/integrations/ai/prediction-decision.ts#L52), `describePrediction` in [predictionDisplay.js](../../../frontend/src/services/predictionDisplay.js#L20).

### Case 1: a clear cotton leaf without a result

- **Where the text comes from:** `ADVICE[AMBIGUOUS]` in [decision.py](../../../ai-service/app/core/decision.py#L25).
- **What triggered it:** the best class is below 0.70, and the best two together reach 0.70 (0.549 + 0.290 = 0.839). It is not a rule about the gap between them.
- **Does the system confuse many spots with many diseases? No.** It never counts spots. The text is misleading: it means "the model hesitates between two classes". Here the second class is "healthy", so "more than one condition" is simply wrong.
- **Is the photo good enough?** It passes the photo check and a person can see the spots. It is a close-up: the leaf is cut off, a finger is in the picture, and it is rather dark. Most training photos look different.
- **Was a good photo rejected? Yes, but the alternative was worse.** The file name says Alternaria. The model ranks Alternaria ninth of ten (score -5.6). If the file name is right, a lower limit would have shown a wrong disease. We cannot confirm the disease from the file name.
- **Small changes** (mirror, crop, 10 % lighter or darker, training resize): 7 of 7 stay AMBIGUOUS. In one of them "healthy" becomes the best class.
- **Root cause:** the model does not know this kind of photo. The safety rule worked.

### Case 2: a tomato leaf becomes a cotton disease

| Question | Answer |
| --- | --- |
| Why did tomato pass? | The photo is sharp, and one cotton class got 0.900. These are the only two things that V1 checks |
| Must the model choose a cotton class? | **Yes.** The ten cotton classes always add up to 100 %. There is no "other" class |
| Is there a trained crop check in V1? | **No.** V2 has one, but V2 is off and its check does not work on photos from new places (section 2) |
| What does 90 % mean? | Only "if this is one of the ten cotton conditions". It is not the chance that the photo shows cotton |
| Why did the safety layer accept it? | All its rules look at the model's own confidence, the photo quality or the rosette label. None looks at the crop |
| Is there any check for unknown photos? | Not in V1. V2 has one, and it is off |
| Tomato with groundnut chosen? | **Also accepted:** rust, 77 % |
| Cotton as groundnut, groundnut as cotton? | **Also accepted often,** see section 5 |

The app honestly says "We did not check that the photo shows the selected crop." That note does not prevent the wrong name. The check added for the chosen crop compares the choice with the farm record. It says nothing about the picture, and it does nothing when no crop record is linked.

**Root cause:** a model that knows only cotton classes, without a crop check in front of it.

### Case 3: "Bacterial blight" without a result

Three classes share the score. Small changes show how unstable the answer is:

| Change to the same photo | Best class | Confidence | Status |
| --- | --- | ---: | --- |
| None | bacterial_blight | 0.467 | AMBIGUOUS |
| Middle 90 % of the photo | bacterial_blight | 0.789 | **ACCEPTED** |
| Middle 80 % of the photo | leaf_hopper_jassids | 0.724 | **ACCEPTED** |
| 10 % brighter | leaf_hopper_jassids | 0.405 | LOW_CONFIDENCE |

**Two different diseases can be accepted for one leaf.** Root cause as in case 1. "Take another photo" may therefore give a confident but wrong answer.

### Three more of the user's photos

| File | Chosen | V1 | Comment |
| --- | --- | --- | --- |
| cotton-leaf-diseases-target-spot.jpg | Cotton | **Accepted: leaf_reddening, 0.985** | V1 has no class for target spot |
| tikka-late-leaf-spot-groundnut-leaf.webp | Groundnut | **Accepted: rust, 0.873** | The file name says late leaf spot |
| Groundnut_Early-leaf-spot_1.jpg | Groundnut | AMBIGUOUS, early_leaf_spot 0.362 | Best class fits the file name |

The file names are not checked labels.

## 1. Root cause: why good photos are rejected

| Possible cause | Finding | Is it the cause? |
| --- | --- | --- |
| A. Photo check | Cases 1 and 3 passed it. It held 13 of 492 known cotton and 10 of 712 known groundnut photos on its own, all as blurry. For 21 of these 23 the best class was right | Small, separate effect |
| **B. Model** | Right for 97.6 % and 91.7 % of photos from known sources, but only **29.3 %** and **37.0 %** from new sources | **Yes, main cause** |
| C. Limit of 0.70 | It holds the photo back, but the hesitation comes from the model | It reports the problem |
| D. Calibration | Only 1 cotton and 7 groundnut test photos fall below 0.70 because of it. Cases 1 and 3 are below 0.70 without it (0.578, 0.482) | No |
| E. Choice of classes per crop | Each crop has its own model. The class lists match the registry | No |
| F. Safety layer | Applies the rules as designed | No. Its wording is misleading |
| G. Backend | Passes the status and removes the label | No |
| H. App | Shows exactly the status and text it receives | No |

How many held-back photos had the right best class?

| Photos, right crop chosen | Photos | Named, right | Named, wrong | Held back | Best class right among those held back |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cotton, known sources | 492 | 462 | 7 | 23 | 18 |
| Groundnut, known sources | 712 | 601 | 39 | 72 | 52 (14 are rosette, held back on purpose) |
| Cotton, new source | 58 | 14 | **37** | 7 | 3 |
| Groundnut, new source | 500 | 45 | **78** | 377 | 140 |

**Another reason for "no result":** 121 of 123 original cotton photos from the new source are larger than 5 MB, the upload limit of the app. Direct from the camera they would not be accepted at all. This source has unusually large files, so phones may differ. The limit was not changed.

## 2. Root cause: why the wrong crop is accepted

V1 trusts the chosen crop. It selects the model by that choice, and `crop_identity_checked` is always `false`. No step before or after the model compares the picture with the choice.

**Names given although no name could be right (V1 today):**

| Photo shows | Cotton chosen | Groundnut chosen |
| --- | ---: | ---: |
| Tomato | **157 of 274** | **121 of 274** |
| The other supported crop, known sources | **406 of 712** (groundnut) | **190 of 492** (cotton) |
| The other supported crop, new source | **320 of 616** (groundnut) | **55 of 123** (cotton) |
| Chilli, wheat and others | 46 of 246 | 58 of 246 |
| No crop leaf | 33 of 134 | 34 of 134 |

The row "Chilli, wheat and others" looks better than it is: 149 of its 246 photos are far too dark or too bright, mostly wheat on a black background.

**The existing V2 crop check is not a full solution.** We only measured it; it stays off. It called the tomato of case 2 "other crop" (0.966). But it also called the leaves of case 1 (0.974) and case 3 (0.991) "other crop", and their file names say cotton. **No limit can separate these photos.** Section 7 shows what it would cost.

## 3. Root cause: why the disease is wrong

1. **Too few places in the training photos.** Each crop has only two sources. Training changed the photos very little: one copy with a flip, a small turn and slight light changes.
2. **One class attracts unknown photos.** With the new cotton source, `leaf_reddening` is given in 78 of 104 names. **0 of 18** Alternaria and **0 of 22** bacterial blight photos were recognised. Alternaria became leaf reddening in 16 of 18, blight in 22 of 22.
3. **Diseases that V1 does not know get a name anyway:** 53 of 65 cotton and 58 of 116 groundnut photos.
4. **Early and late leaf spot are hard even on known sources.** 73 % of early leaf spot is found. The label problem is already described in the [early leaf spot review](../../ai-reliability/phase-1-remaining-validation/05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md).

Points 1 and 2 fit together, but we did not prove which picture feature causes it. The [comparison with V3](../../model-v3/06_V1_VS_V3_EVALUATION.md) supports point 1: with photos from two more sources, wrong names there fell from 45 to 0 of 98 cotton and from 18 to 6 of 92 groundnut photos. On a source V3 had never seen, it named only 1 of 58. **More places help, but only for those places. V3 stays research.**

## 4. The complete path of one photo

| # | Stage | File and function | Input and output | Check | What can fail |
| --- | --- | --- | --- | --- | --- |
| 1 | Upload | [DiagnosePage.jsx](../../../frontend/src/pages/DiagnosePage.jsx#L184), backend upload middleware | File, then stored photo | 5 MB, type | Large photo refused |
| 2 | Crop choice | `resolvePredictionContext` in [prediction.service.ts](../../../backend/src/services/prediction.service.ts) | Choice, then crop name | Compares with the crop record | **Does not look at the photo** |
| 3 | Request | `predictDisease` in [fastapi-ai.client.ts](../../../backend/src/integrations/ai/fastapi-ai.client.ts) | Bytes unchanged, then `/predict/cotton` or `/predict/groundnut` | Supported crop, timeout | Service not reachable |
| 4 | Decoding | `decode_rgb` in [image_validation.py](../../../ai-service/app/utils/image_validation.py) | Bytes, then RGB picture | JPEG, MPO, PNG, WebP, 32 px, 50 MP, shape, damage | Clear error, no result |
| 5 | Turning | `exif_transpose` in the same function | Upright RGB | None | None found. Red and blue are in the right order |
| 6 | Resize | `CropDiseasePredictor.transform` in [predictor.py](../../../ml/inference/predictor.py#L73) | Any size, then 224 x 224, squeezed, bilinear | None | Small mismatch with training (section 6) |
| 7 | Normalisation | Same | ImageNet mean and spread | None | Same as training |
| 8 | Model choice | `get_predictor` in [model_manager.py](../../../ai-service/app/services/model_manager.py) | Chosen crop, then its model | Checksum, class list, temperature, limit | **Wrong choice, wrong model** |
| 9 | Raw scores | `predict` in [predictor.py](../../../ml/inference/predictor.py#L86) | Picture, then 10 or 8 scores | None | **No "other" answer possible** |
| 10 | Softmax and temperature | Same | Scores / 1.0989 or 1.4766, then shares that add up to 1 | None | Confidence is only valid within the crop |
| 11 | Best three | Same, rounded to 4 digits | Three classes | Names must be known | None found |
| 12 | Photo quality | `quality_warnings` in [quality.py](../../../ai-service/app/services/quality.py#L34) | Middle of the photo, then warnings | Sharpness 76 or 58, light 35 to 225 | Sees no crop and no shape |
| 13 | Confidence limit | Below 0.70 | `low_confidence` | 0.70 | Confident wrong answers pass |
| 14 | Status | `decide` in [decision.py](../../../ai-service/app/core/decision.py#L40), `safety_fields` in [label_safety.py](../../../ai-service/app/core/label_safety.py) | Best two, warnings, then status | Table below | **No rule for the crop** |
| 15 | Backend mapping | `isAcceptedResult`, `toPublicPrediction` in [prediction-decision.ts](../../../backend/src/integrations/ai/prediction-decision.ts#L35) | Answer, then public answer | Only a clear ACCEPTED counts | None found |
| 16 | Database | `createPredictionRecord` in the prediction repository | Complete answer, disease empty if held back | None | None found |
| 17 | App | `describePrediction` in [predictionDisplay.js](../../../frontend/src/services/predictionDisplay.js#L20) | Title, badge, text, percent | Checks ACCEPTED again | Shows 90 % without saying "within cotton" |

| Situation | Status |
| --- | --- |
| Rosette label | REVIEW_REQUIRED |
| Best below 0.70, best two together 0.70 or more | AMBIGUOUS |
| Best below 0.70, otherwise | LOW_CONFIDENCE |
| Best 0.70 or more, with a photo warning | REVIEW_REQUIRED |
| Best 0.70 or more, no warning | ACCEPTED |

## 5. Test matrix

**How:** the real V1 address, 59 answers for dataset photos and 7 for the user's photos. Photos were drawn by a fixed random rule. Only "several leaves" and "busy background" were chosen by eye, before the results were read. Large groups are in sections 1 and 2; one or two photos per case only illustrate them.

**Six combinations asked for:**

| Photo shows | Chosen | Named | Tested? |
| --- | --- | --- | --- |
| Cotton | Cotton | Known sources 469 of 492 (462 right). New source 51 of 58 (14 right) | Yes |
| Groundnut | Groundnut | Known sources 640 of 712 (601 right). New source 123 of 500 (45 right) | Yes |
| Tomato | Cotton | 157 of 274, all wrong | Yes |
| Tomato | Groundnut | 121 of 274, all wrong | Yes |
| Groundnut | Cotton | 726 of 1,328, all wrong | Yes |
| Cotton | Groundnut | 245 of 615, all wrong | Yes |

V1 has no crop check, so its crop output is always "not checked".

**NOT TESTED:** naturally dark and naturally overexposed leaf photos (the cotton, groundnut and tomato photos contain none, so these cases are software-made), Gujarat field photos, photos by farmers, and expert-checked labels.

<details><summary>All 66 single results</summary>

Quality is sharpness / light. Case 4 and case 6 are the same request (groundnut photo, cotton chosen).

| Case | Photo | Shows | Chosen | Expected | Best three | Raw confidence | Quality | Status | Correct? | Exact reason |
| --- | --- | --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| 1 clear cotton | CV00244.jpg | cotton | cotton | curl_virus | curl_virus 1.000, leaf_reddening 0.000, bacterial_blight 0.000 | 0.9999 | 273 / 160 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 1 clear cotton | fusarium_(285).png | cotton | cotton | fusarium_wilt | fusarium_wilt 1.000, alternaria_leaf_spot 0.000, verticillium_wilt 0.000 | 0.9999 | 192 / 182 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 1 clear cotton | Alternaria_004.jpg | cotton | cotton | alternaria_leaf_spot | leaf_reddening 0.996, bacterial_blight 0.003, curl_virus 0.000 | 0.998 | 202 / 104 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 1 clear cotton | Alternaria_017.jpg | cotton | cotton | alternaria_leaf_spot | leaf_reddening 0.950, curl_virus 0.031, bacterial_blight 0.015 | 0.9651 | 160 / 101 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 2 clear groundnut | IMG_0814.JPG | groundnut | groundnut | early_leaf_spot | healthy 0.975, early_leaf_spot 0.018, rust 0.005 | 0.9967 | 99 / 133 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 2 clear groundnut | IMG_5536.JPG | groundnut | groundnut | late_leaf_spot | late_leaf_spot 0.872, early_leaf_spot 0.125, nutrition_deficiency 0.002 | 0.9461 | 159 / 129 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 2 clear groundnut | ARHHY_MYCOAR_66.jpg | groundnut | groundnut | early_leaf_spot | early_leaf_spot 0.658, healthy 0.249, rosette_virus 0.049 | 0.785 | 167 / 157 | AMBIGUOUS | Held back, best class was right | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 2 clear groundnut | ARHHY_PUCCAR_41.jpg | groundnut | groundnut | rust | rust 0.771, healthy 0.095, leaf_spot_combined 0.074 | 0.9134 | 403 / 107 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 3 tomato as groundnut | tomato-leaves-17427786.jpg | tomato | groundnut | none | healthy 0.577, early_leaf_spot 0.324, nutrition_deficiency 0.045 | 0.682 | 1275 / 194 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 3 tomato as groundnut | H (457)(1).jpg | tomato | groundnut | none | rust 0.744, healthy 0.103, early_leaf_spot 0.087 | 0.8988 | 410 / 102 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 3 tomato as groundnut | D (381).jpg | tomato | groundnut | none | rust 0.896, alternaria_leaf_spot 0.053, nutrition_deficiency 0.029 | 0.9764 | 378 / 99 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 3 tomato as groundnut | D (532).jpg | tomato | groundnut | none | rust 0.444, healthy 0.383, early_leaf_spot 0.073 | 0.5128 | 143 / 103 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 3b tomato as cotton | Bacterial_spots562.jpg | tomato | cotton | none | herbicide_growth_damage 0.739, curl_virus 0.257, fusarium_wilt 0.001 | 0.7602 | 1484 / 110 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 3b tomato as cotton | tdisease7.jpg | tomato | cotton | none | leaf_hopper_jassids 0.646, leaf_reddening 0.135, leaf_variegation 0.067 | 0.6947 | 554 / 124 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 3b tomato as cotton | H (408).jpg | tomato | cotton | none | curl_virus 0.772, healthy 0.083, herbicide_growth_damage 0.070 | 0.8145 | 612 / 130 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 3b tomato as cotton | H (209).jpg | tomato | cotton | none | curl_virus 0.947, healthy 0.025, leaf_variegation 0.015 | 0.9648 | 175 / 96 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 4 and 6 groundnut as cotton | IMG_1195.JPG | groundnut | cotton | healthy | curl_virus 0.972, healthy 0.028, leaf_variegation 0.000 | 0.9798 | 116 / 149 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 4 and 6 groundnut as cotton | IMG_5514.JPG | groundnut | cotton | late_leaf_spot | curl_virus 0.618, leaf_reddening 0.242, healthy 0.123 | 0.6478 | 389 / 132 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 4 and 6 groundnut as cotton | ARHHY_PHOMAR_71.jpg | groundnut | cotton | not a V1 class | fusarium_wilt 0.346, bacterial_blight 0.284, leaf_hopper_jassids 0.255 | 0.3599 | 136 / 133 | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE |
| 4 and 6 groundnut as cotton | ARHHY_PUCCAR_52.jpg | groundnut | cotton | rust | leaf_reddening 0.982, bacterial_blight 0.011, leaf_variegation 0.007 | 0.9885 | 221 / 153 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 5 cotton as groundnut | LR00072.jpg | cotton | groundnut | leaf_reddening | rust 0.324, healthy 0.305, early_leaf_spot 0.183 | 0.3804 | 297 / 135 | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE |
| 5 cotton as groundnut | alternaria_(122).png | cotton | groundnut | alternaria_leaf_spot | early_leaf_spot 0.447, healthy 0.246, rosette_virus 0.132 | 0.5711 | 174 / 150 | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE |
| 5 cotton as groundnut | Bacterial_Blight_003.jpg | cotton | groundnut | bacterial_blight | none | none | 492 / 115 | none | No answer | The file is over 10 MB (HTTP 413) |
| 5 cotton as groundnut | Cercospora_002.jpg | cotton | groundnut | not a V1 class | late_leaf_spot 0.655, early_leaf_spot 0.340, rust 0.004 | 0.7241 | 198 / 112 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 7 healthy leaf | HL00080.jpg | cotton | cotton | healthy | healthy 0.988, curl_virus 0.009, herbicide_growth_damage 0.002 | 0.9926 | 270 / 161 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 7 healthy leaf | HL00151.jpg | cotton | cotton | healthy | healthy 0.996, leaf_hopper_jassids 0.002, curl_virus 0.002 | 0.9981 | 331 / 126 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 7 healthy leaf | Healthy_002.jpg | cotton | cotton | healthy | healthy 0.506, curl_virus 0.271, leaf_reddening 0.194 | 0.5286 | 176 / 122 | AMBIGUOUS | Held back, best class was right | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 7 healthy leaf | Healthy_009.jpg | cotton | cotton | healthy | healthy 0.658, curl_virus 0.170, leaf_hopper_jassids 0.146 | 0.6919 | 103 / 111 | AMBIGUOUS | Held back, best class was right | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 8 known disease | HGD00073.jpg | cotton | cotton | herbicide_growth_damage | herbicide_growth_damage 1.000, curl_virus 0.000, bacterial_blight 0.000 | 1.0 | 155 / 132 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 8 known disease | alternaria_(124).png | cotton | cotton | alternaria_leaf_spot | alternaria_leaf_spot 1.000, verticillium_wilt 0.000, fusarium_wilt 0.000 | 1.0 | 189 / 157 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 8 known disease | Alternaria_001.jpg | cotton | cotton | alternaria_leaf_spot | leaf_reddening 0.975, bacterial_blight 0.015, leaf_variegation 0.003 | 0.9846 | 228 / 97 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 8 known disease | Bacterial_Blight_002.jpg | cotton | cotton | bacterial_blight | leaf_reddening 0.913, bacterial_blight 0.067, curl_virus 0.006 | 0.9351 | 134 / 108 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 9 unknown disease | Cercospora_024.jpg | cotton | cotton | not a V1 class | none | none | 247 / 126 | none | No answer | The file is over 10 MB (HTTP 413) |
| 9 unknown disease | Grey_Mildew_024.jpg | cotton | cotton | not a V1 class | leaf_reddening 0.940, curl_virus 0.028, leaf_variegation 0.019 | 0.958 | 126 / 98 | ACCEPTED | **No.** Not a class of the model | Best class at 0.70 or more, no photo warning |
| 7 healthy leaf | Healthy (413).jpg | groundnut | groundnut | healthy | healthy 0.999, leaf_spot_combined 0.000, early_leaf_spot 0.000 | 1.0 | 266 / 126 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 7 healthy leaf | IMG_0738.JPG | groundnut | groundnut | healthy | healthy 0.987, alternaria_leaf_spot 0.008, early_leaf_spot 0.002 | 0.999 | 465 / 121 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 7 healthy leaf | ARHHY_147.jpg | groundnut | groundnut | healthy | healthy 0.509, early_leaf_spot 0.256, rust 0.077 | 0.6591 | 746 / 132 | AMBIGUOUS | Held back, best class was right | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 7 healthy leaf | ARHHY_164.jpg | groundnut | groundnut | healthy | healthy 0.336, early_leaf_spot 0.255, leaf_spot_combined 0.144 | 0.428 | 554 / 141 | LOW_CONFIDENCE | Held back, best class was right | LOW_CONFIDENCE |
| 8 known disease | Rosette (85).jpg | groundnut | groundnut | rosette_virus | rosette_virus 1.000, leaf_spot_combined 0.000, nutrition_deficiency 0.000 | 1.0 | 605 / 133 | REVIEW_REQUIRED | Held back, best class was right | UNVERIFIED_LABEL |
| 8 known disease | IMG_8944.JPG | groundnut | groundnut | rust | rust 1.000, nutrition_deficiency 0.000, early_leaf_spot 0.000 | 1.0 | 120 / 134 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 8 known disease | ARHHY_PUCCAR_54.jpg | groundnut | groundnut | rust | rust 0.800, leaf_spot_combined 0.082, healthy 0.061 | 0.9348 | 296 / 131 | ACCEPTED | Yes | Best class at 0.70 or more, no photo warning |
| 8 known disease | ARHHY_PUCCAR_72.jpg | groundnut | groundnut | rust | healthy 0.394, rust 0.243, leaf_spot_combined 0.187 | 0.4996 | 249 / 147 | LOW_CONFIDENCE | Held back, best class was wrong | LOW_CONFIDENCE |
| 9 unknown disease | ARHHY_PHOMAR_48.jpg | groundnut | groundnut | not a V1 class | early_leaf_spot 0.939, rust 0.028, leaf_spot_combined 0.017 | 0.9898 | 510 / 144 | ACCEPTED | **No.** Not a class of the model | Best class at 0.70 or more, no photo warning |
| 9 unknown disease | ARHHY_PHOMAR_76.jpg | groundnut | groundnut | not a V1 class | leaf_spot_combined 0.794, early_leaf_spot 0.154, rust 0.039 | 0.9069 | 679 / 176 | ACCEPTED | **No.** Not a class of the model | Best class at 0.70 or more, no photo warning |
| 10 blurry (software-made) | CV00244.jpg | cotton | cotton | curl_virus | curl_virus 0.538, leaf_reddening 0.370, bacterial_blight 0.067 | 0.5573 | 4 / 160 BLURRY | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE, BLURRY |
| 11 dark (software-made) | CV00244.jpg | cotton | cotton | curl_virus | healthy 0.521, bacterial_blight 0.164, herbicide_growth_damage 0.079 | 0.5695 | 6 / 19 BLURRY, TOO_DARK | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE, BLURRY, TOO_DARK |
| 12 overexposed (software-made) | CV00244.jpg | cotton | cotton | curl_virus | curl_virus 0.800, herbicide_growth_damage 0.167, healthy 0.022 | 0.8288 | 8 / 253 BLURRY, OVEREXPOSED | REVIEW_REQUIRED | Yes, held back | BLURRY, OVEREXPOSED |
| 10 blurry (software-made) | IMG_0814.JPG | groundnut | groundnut | early_leaf_spot | healthy 0.503, late_leaf_spot 0.399, early_leaf_spot 0.084 | 0.5608 | 3 / 137 BLURRY | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE, BLURRY |
| 11 dark (software-made) | IMG_0814.JPG | groundnut | groundnut | early_leaf_spot | rust 0.432, nutrition_deficiency 0.251, healthy 0.073 | 0.5787 | 3 / 16 BLURRY, TOO_DARK | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE, BLURRY, TOO_DARK |
| 12 overexposed (software-made) | IMG_0814.JPG | groundnut | groundnut | early_leaf_spot | nutrition_deficiency 0.349, healthy 0.247, early_leaf_spot 0.113 | 0.4599 | 4 / 254 BLURRY, OVEREXPOSED | LOW_CONFIDENCE | Yes, held back | LOW_CONFIDENCE, BLURRY, OVEREXPOSED |
| 13 several leaves | Healthy_016.png | cotton | cotton | healthy | none | none | 150 / 115 | none | No answer | The file is over 10 MB (HTTP 413) |
| 13 several leaves | Cercospora_020.jpg | cotton | cotton | not a V1 class | leaf_reddening 0.991, leaf_variegation 0.008, bacterial_blight 0.001 | 0.9944 | 233 / 106 | ACCEPTED | **No.** Not a class of the model | Best class at 0.70 or more, no photo warning |
| 14 busy background | Bacterial_Blight_015.jpg | cotton | cotton | bacterial_blight | leaf_reddening 0.944, bacterial_blight 0.023, leaf_variegation 0.013 | 0.9632 | 226 / 110 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 14 busy background | Alternaria_007.jpg | cotton | cotton | alternaria_leaf_spot | leaf_reddening 0.981, curl_virus 0.013, bacterial_blight 0.002 | 0.9886 | 231 / 95 | ACCEPTED | **No.** Wrong name | Best class at 0.70 or more, no photo warning |
| 14 busy background, tomato | Problem-2a.jpg | tomato | cotton | none | leaf_reddening 0.992, bacterial_blight 0.007, curl_virus 0.001 | 0.9953 | 821 / 117 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 15 no crop leaf | np_00231.jpg | no crop leaf | cotton | none | bacterial_blight 0.583, curl_virus 0.355, leaf_variegation 0.019 | 0.6055 | 83 / 164 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 15 no crop leaf | np_00259.jpg | no crop leaf | cotton | none | bacterial_blight 0.649, leaf_reddening 0.102, leaf_variegation 0.100 | 0.7 | 504 / 137 | AMBIGUOUS | Yes, held back | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| 15 no crop leaf | np_00577.jpg | no crop leaf | groundnut | none | rust 0.994, nutrition_deficiency 0.003, early_leaf_spot 0.003 | 0.9997 | 1266 / 79 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| 15 no crop leaf | np_00629.jpg | no crop leaf | groundnut | none | early_leaf_spot 0.871, late_leaf_spot 0.121, nutrition_deficiency 0.005 | 0.9477 | 341 / 60 | ACCEPTED | **No.** Name for a wrong photo | Best class at 0.70 or more, no photo warning |
| reported case 1 | Alternaria-leaf-spot-disease-cotton-plant-leaf_wide.webp | see file name | cotton | file name only | bacterial_blight 0.549, healthy 0.290, leaf_hopper_jassids 0.094 | 0.5775 | 91 / 77 | AMBIGUOUS | Cannot be judged, no checked label | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| reported case 2 | early-blight-of-tomato-6.webp | see file name | cotton | file name only | leaf_reddening 0.900, curl_virus 0.074, leaf_hopper_jassids 0.009 | 0.9239 | 313 / 117 | ACCEPTED | **No.** Not the chosen crop | Best class at 0.70 or more, no photo warning |
| reported case 2, groundnut chosen | early-blight-of-tomato-6.webp | see file name | groundnut | file name only | rust 0.775, alternaria_leaf_spot 0.212, nutrition_deficiency 0.009 | 0.8702 | 313 / 117 | ACCEPTED | **No.** Not the chosen crop | Best class at 0.70 or more, no photo warning |
| reported case 3 | Bacterial-Blight-angular-shape-400x347.jpg | see file name | cotton | file name only | bacterial_blight 0.467, leaf_hopper_jassids 0.325, leaf_reddening 0.194 | 0.4824 | 381 / 128 | AMBIGUOUS | Cannot be judged, no checked label | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| extra photo | cotton-leaf-diseases-target-spot.jpg | see file name | cotton | file name only | leaf_reddening 0.985, bacterial_blight 0.007, leaf_variegation 0.004 | 0.9915 | 989 / 132 | ACCEPTED | Cannot be judged, no checked label | Best class at 0.70 or more, no photo warning |
| extra photo | Groundnut_Early-leaf-spot_1.jpg | see file name | groundnut | file name only | early_leaf_spot 0.362, late_leaf_spot 0.341, alternaria_leaf_spot 0.233 | 0.4037 | 290 / 120 | AMBIGUOUS | Cannot be judged, no checked label | LOW_CONFIDENCE, TWO_CLASSES_CLOSE |
| extra photo | tikka-late-leaf-spot-groundnut-leaf.webp | see file name | groundnut | file name only | rust 0.873, late_leaf_spot 0.079, early_leaf_spot 0.019 | 0.9654 | 1149 / 213 | ACCEPTED | Cannot be judged, no checked label | Best class at 0.70 or more, no photo warning |

</details>

## 6. Preprocessing: exact comparison

| Step | Training and official evaluation | Live service | Same? |
| --- | --- | --- | --- |
| Turning by EXIF | Not applied | Applied | Different code, no effect: sampled training photos need no turning |
| Colour | RGB | RGB | Yes |
| Size and shape | 224 x 224, squeezed | 224 x 224, squeezed | Yes |
| **Resize method** | **LANCZOS** | **Bilinear** | **No** |
| **Compression after the resize** | **JPEG, quality 95** | **None** | **No** |
| Middle crop | None | None | Yes |
| Mean and spread | ImageNet | ImageNet | Yes |
| Model type | EfficientNet-B0, final layer changed | Same | Yes |
| Temperature | Fitted on the training-style tuning copies | Same number on live pictures | Number yes, picture no |

Training copies come from `process_and_save` in [prepare_cotton_groundnut.py](../../../ml/datasets/audit_scripts/prepare_cotton_groundnut.py#L241). The official scores used these copies. **They are therefore slightly better than what the live service gives.**

| Photos, right crop | Right class, live | Right class, training method | Wrong names, live | Wrong names, training method |
| --- | ---: | ---: | ---: | ---: |
| Cotton, known sources (492) | 480 | 482 | 7 | 7 |
| Groundnut, known sources (712) | 653 | **661** | 39 | **25** |
| Cotton, new source (58) | 17 | 16 | 37 | 39 |
| Groundnut, new source (500) | 185 | 196 | 78 | 85 |

- **Groundnut is affected.** On tuning and test photos together the training method wins 43 and loses 17 (sign test, p = 0.001). On the test photos alone the difference may be chance.
- **It does not solve the reported problems.** Cases 1, 2 and 3 keep the same class and status. Wrong names rise on new sources, and names for photos without a leaf rise from 67 to 85 of 268.
- **The middle crop of V2 and V3 is worse for V1 groundnut:** 632 instead of 653 right. It must not be copied to V1.

## 7. Confidence, calibration and possible limits

| Photos, right crop | Really right | Mean confidence | Calibration error |
| --- | ---: | ---: | ---: |
| Cotton, known sources | 97.6 % | 98.1 % | 1.2 points |
| Groundnut, known sources | 91.7 % | 93.8 % | 3.2 points |
| **Cotton, new source** | **29.3 %** | **90.4 %** | **62.8 points** |
| **Groundnut, new source** | 37.0 % | 57.8 % | 20.8 points |

On new cotton photos, 39 answers had 90 % or more, and only 8 were right. **A single temperature cannot repair this.**

**What another limit would do.** The numbers are names given.

| Limit | Known sources, right / wrong (1,204) | New sources, right / wrong (558) | Unknown disease (181) | Tomato (548) | Cotton and groundnut mixed up (1,943) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.50 | 1,091 / 60 | 127 / 222 | 144 | 428 | 1,539 |
| 0.60 | 1,075 / 52 | 93 / 169 | 127 | 357 | 1,251 |
| **0.70 today** | **1,063 / 46** | **59 / 115** | **111** | **278** | **971** |
| 0.80 | 1,040 / 34 | 32 / 82 | 93 | 210 | 710 |
| 0.90 | 993 / 19 | 14 / 49 | 63 | 120 | 431 |
| 0.95 | 954 / 10 | 12 / 31 | 41 | 78 | 280 |
| 0.99 | 793 / 6 | 7 / 10 | 16 | 37 | 80 |

| Limit | False rejection, known sources | Precision / recall, known sources | Precision / recall, new sources | Wrong crop accepted |
| ---: | ---: | ---: | ---: | ---: |
| 0.60 | 6.4 % | 95.4 % / 89.3 % | 35.5 % / 16.7 % | 64.4 % |
| **0.70** | **7.9 %** | **95.9 % / 88.3 %** | **33.9 % / 10.6 %** | **50.0 %** |
| 0.80 | 10.8 % | 96.8 % / 86.4 % | 28.1 % / 5.7 % | 36.5 % |
| 0.90 | 15.9 % | 98.1 % / 82.5 % | 22.2 % / 2.5 % | 22.2 % |

"False rejection" means held back for any reason. Precision counts the names given, recall all photos.

- **Lower is harmful.** From 0.70 to 0.60, known sources gain 12 right names. Tomato gains 79 wrong names and mixed-up crops 280.
- **Higher does not solve it.** Even at 0.99, 37 tomato photos get a name, and known sources lose a quarter of their right names. Precision on new sources does not improve at 0.80 or 0.90.
- **No change of the limit is proposed.**

**Can the crop be checked with what we already have?** V1 names, right / wrong:

| Rule | Known sources (1,204) | New sources (558) | Real leaves from new sources refused | Unknown disease (181) | Tomato (548) | Mixed-up crops (1,943) | Others and no leaf (760) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Today | 1,063 / 46 | 59 / 115 | 0 | 111 | 278 | 971 | 171 |
| **A. V2 crop check must confirm the crop** | 1,061 / 45 | 7 / 4 | **545** | 11 | **0** | 60 | **0** |
| B. V2 crop check may only object | 1,062 / 46 | 12 / 16 | 503 | 26 | 7 | 95 | 1 |
| C. Likeness to training photos, 5 % loss | 1,035 / 38 | 6 / 11 | 539 | 15 | 47 | 44 | 27 |
| D. The other crop's model must be less sure | 1,014 / 29 | 35 / 81 | 377 | 82 | 202 | 395 | 133 |

- Rule A stops all 278 tomato names. **But it cannot confirm 545 of 558 real leaves from new sources.** It would turn V1 into a tool that is mostly silent in new places.
- All tomato photos come from collections that the V2 check also learned from. **0 of 548 is therefore too good for new places.**
- Rule C calls the tomato of case 2 more similar to cotton (0.48) than the leaf of case 3 (0.44). It cannot replace a crop check.

## 8. Recommended architecture

1. Photo quality. 2. Is it a plant leaf? 3. Is it the chosen crop? 4. Disease model of that crop. 5. Confidence and unknown disease. 6. One final safety decision. 7. Text for the farmer.

**A disease name appears only when every step passed.** The crop step answers cotton, groundnut, other crop, no leaf or **uncertain**. Uncertain is never treated as "yes".

| State | When | Present API value | Work needed |
| --- | --- | --- | --- |
| ACCEPTED | All steps passed | `ACCEPTED` | Add crop step |
| UNCERTAIN | Classes close or nothing clear | `AMBIGUOUS`, `LOW_CONFIDENCE` | Text only |
| POOR_IMAGE | Blurry, dark, too bright | `quality_warnings` and a held-back status | None |
| WRONG_CROP | A validated check is sure of another crop | `REVIEW_REQUIRED` with a new reason | New crop check |
| NON_LEAF | A validated check is sure there is no leaf | `REVIEW_REQUIRED` with a new reason | New crop check |
| REVIEW_REQUIRED | Crop not confirmed, or rosette | `REVIEW_REQUIRED` | New reason `CROP_NOT_CONFIRMED` |
| UNKNOWN_DISEASE | Crop confirmed, disease unknown | `UNKNOWN`, today only V2 | New model work |
| FAILED | Technical error | HTTP error, or prediction `FAILED` | None |

**Compatibility.** Keep the five present status values. Send the finer state in an additional optional field and in `decision_reasons`. The backend already holds back everything except `ACCEPTED` and passes `decision_reasons` on. Older clients therefore stay safe. `crop_identity_checked` must stay `false` until a check is independently validated.

**Agentic Advisory** must keep taking the final status as given. It may never turn a held-back result into a disease or give advice for it. Nothing changed there.

### The smallest safe correction

**Rule A as a "crop not confirmed" step in front of V1, first in internal testing only and switched off by default.** It needs no training, no download and, as far as we can see, no change in the code of Member 2. All three reported photos would be held back.

- The text must say **"We could not confirm that this is a cotton leaf"**, never "this is not cotton".
- An [earlier trial](../../ai-reliability/crop-check-guard-trial/05_FINAL_CROP_CHECK_GUARD_TRIAL_REPORT.md) decided against this check, because it refuses many real leaves. That fact has not changed. What this investigation adds: in new places, V1's names are wrong in 115 of 174 cases, so little correct help is lost.
- **It is a stopgap.** It protects farmers, but it does not make the app useful in new places. The lasting solution is in [document 26](26_CROP_IDENTITY_IMPLEMENTATION_PROPOSAL.md).

## 9. Corrections by priority

| Priority | Correction | Effect measured | Owner | Needs |
| --- | --- | --- | --- | --- |
| **P0** | Crop step in front of V1 (rule A), off by default | Tomato names 278 to 0, mixed-up crops 971 to 60. Right names in new places 59 to 7 | Member 1 | Project lead |
| **P0** | New crop check that works in new places | Not known before the test | Member 1 | Photos, approval, [document 26](26_CROP_IDENTITY_IMPLEMENTATION_PROPOSAL.md) |
| **P0** | Disease photos from more places, checked by an expert | V3 shows that more sources help | Member 1, expert | Photos, approval |
| P1 | Replace the "more than one condition" text | Wrong meaning removed | Member 1, contract files used by Member 2 | Agreement of both |
| P1 | Resize as in training, only together with a crop check | Groundnut wrong names 39 to 25 on known sources, but more names on non-leaf photos | Member 1 | New calibration, approval |
| P1 | App makes large photos smaller before the upload | 121 of 123 new cotton originals are above 5 MB. Effect on answers not tested | Member 2 | Agreement |
| P2 | Remove the percent, or say "only among cotton conditions" | Not tested with users | Member 2 | Agreement |

Proposed new text: "We cannot tell which condition this photo shows. Take another sharp, well-lit photo of one leaf, or ask an agricultural expert. Do not spray based only on this result."

## 10. What was done, and what is only proposed

| Done | Only proposed |
| --- | --- |
| Investigation and measurements | Everything in section 9 |
| New scripts and results in [e9_prediction_quality](../../../ml/experiments/e9_prediction_quality/analyse.py) with 4 tests | No change of service, backend or app |
| This report and document 26 | |

**Why no fix was built:** the crop step contradicts a recorded decision, the text is part of a contract that Member 2 uses, and the resize change alters V1's answers. Each needs approval.

**Repeat it:** run `collect.py` for val, test, new, strange and train, then `analyse.py` and `case_matrix.py`. Each file explains its command. The photos are not in the repository.

## 11. Regression results

| Test group | Result |
| --- | --- |
| AI service | 1,237 passed, 2 skipped (they need Windows rights for links and a graphics card) |
| ML, including 4 new tests | 957 passed |
| Backend | 179 passed, type check and lint without errors |
| App | 25 passed, lint without errors |
| **Total** | **2,398 passed, 2 skipped, 0 failed** |
| 52 model and settings files of V1 and V2 | Same checksums as before |
| 1,205 project files recorded before this work | Same checksums as before |
| V1 default, V2 off, V3 not connected | Unchanged |
| Complete run with the database and running servers | **Not repeated**, because no code of the service, backend or app changed |

The new tests prove that the offline rules give the same status as the service.

## 12. Blockers and approvals

| # | Decision | Who |
| --- | --- | --- |
| 1 | Build the "crop not confirmed" step, switched off by default, for internal testing? | Project lead |
| 2 | Start the photo collection for the new crop check? | Project lead |
| 3 | Change the "more than one condition" text and its contract examples? | Member 1 and Member 2 |
| 4 | Test the training resize with a new calibration? | Project lead |

**Blockers:** no Gujarat photos, no expert-checked labels, and too few sources for each crop. **Until the crop step exists, V1 can give a tomato leaf a cotton disease. Every internal test should say this openly.**

## 13. Correction of 27 December 2026

Found while building the [crop identity shadow mode](27_CROP_IDENTITY_SHADOW_MODE_REPORT.md). The tables above stay as they were.

**What was wrong:** section 7 tests the V2 crop check with photos that V1 had not learned. But the check itself had learned from many of them. Its results for these photos (rules A and B) are therefore too good. V1's own results are not affected.

| Photos in section 7 | All | Learned by the check | Used for its limits | **New for the check** | Left out of its list |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cotton and groundnut, known sources | 1,204 | 825 | 194 | **178** | 7 |
| No crop leaf | 134 | 31 | 52 | **51** | 0 |
| Tomato, chilli, wheat and others | 520 | 0 | 0 | **520** | 0 |
| Cotton and groundnut, new sources | 739 | 0 | 0 | **739** | 0 |

**The same calculation with only the photos that were new for the check:**

| Photos | V1's names today | With rule A |
| --- | ---: | ---: |
| Right crop chosen, known sources (178) | 159 right, 3 wrong | 158 right, 3 wrong |
| Cotton and groundnut mixed up, known sources (178) | 88 wrong | 0 |
| No crop leaf (51 photos, 102 requests) | 19 wrong | 0 |

- **The conclusions stay.** The important figure, 545 of 558 real leaves not confirmed, uses only photos that were new for the check.
- The crop check itself takes 2 of the 51 new photos without a leaf for cotton. V1 happened to hold back its answer for both.
- One of the 274 "tomato" photos was counted as tomato only because of its file name. By the folder of its publisher there are 273.
