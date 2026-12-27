# Phase 9 — Model validation methodology

For: the project lead, the AI team and future reviewers. Date: 27 December 2026.

**Status: V1 and V2 have not been tested in Gujarat. This page fixes how they will be tested. No model, limit or setting was changed.**

The numbers so far come from research photos, mostly from the same sources as the training photos. They are in the [audit](01_INITIAL_AUDIT.md#7-model-results-so-far).

## 1. What stays fixed during a test

| Item | Rule |
| --- | --- |
| V1 | Stays the default. Its files are never written |
| V2 | Stays off for farmers. It may be measured beside V1, never switched on by a result |
| Limits for "sure enough" | Not changed. Nothing is tuned on test photos |
| Classes | Not renamed, merged or split |
| Proof | Each run records the checksums of the model files. The approval gates later compare them with the approved file |

## 2. Which photos count

A photo is used to judge the model only if experts confirmed its label with [valid approvals](02_EXPERT_REVIEW_PROTOCOL.md#5-when-an-approval-counts). For ten diseases
that a photo cannot prove, a complete laboratory record is needed as well. Everything else is counted, but not judged.

| Label | Judged? |
| --- | --- |
| Confirmed, and the model has this class | Yes |
| Confirmed early or late leaf spot, answer "early and late leaf spot combined" | Yes. Right, but less exact. Counted separately as well |
| Confirmed, but the model has no such class | Not as right or wrong. It belongs to "unknown disease" in section 6 |
| Class with a disputed meaning (rosette) | No |
| Only suspected, or the laboratory result is still missing | No. Left out and counted |
| Experts differ or cannot decide, and at least two looked at it | Not as right or wrong. It belongs to "experts cannot agree or decide" in section 6 |

## 3. Two different questions

| Question | Why both are needed |
| --- | --- |
| **What is the model's first answer?** | Shows what the model has learned |
| **What do people see?** | The service hides unsure answers. A wrong name that is shown does harm; a hidden one does not |

## 4. Measures

**No report gives only the overall accuracy.** With many healthy plants, a model that always says "healthy" would look good.

| Subject | Measures |
| --- | --- |
| First answer | Accuracy, balanced accuracy, precision, recall and F1 for each class, macro and weighted F1, confusion matrix |
| What people see | Right name, wrong name, no name; wrong among the shown names |
| Each class | Right and wrong names, and how often the name is wrong when it is shown |
| Healthy | Sick plants shown as healthy, and healthy plants shown as sick |
| Confidence | Calibration table, ECE, Brier score of the first answer |
| Sure but wrong | Every wrong answer with a confidence of 0.90 or more, as a list |
| The service's own limit | Wrong answers that were shown, right answers that were held back |

- Each share has a 95% interval that respects farms. Details: [statistical plan](09_STATISTICAL_ANALYSIS_PLAN.md).
- A class without photos is `NOT_MEASURED`. It never counts as passed, and never as zero.
- The value 0.90 is only a reporting limit from Phase 8. Nobody has shown that it is the right one.

## 5. Robustness

The share of right names is shown for each group of:

| Group | From |
| --- | --- |
| Phone or camera | `camera_type` |
| Light, background | `lighting_condition`, `background_type` |
| Growth stage, severity | `growth_stage`, `severity` |
| District, month | `district`, `observed_on` |

Leaf age is covered only by the growth stage. A small group can show a problem but cannot prove that there is none. A drop in one group may have
another cause, for example if one phone was used on one farm only.

**Photos from another world than the training photos** (domain shift). We put the field result beside the result on [research photos](01_INITIAL_AUDIT.md#7-model-results-so-far),
class by class. A lower field result shows that something is different, but not what: place, phone, season, variety and severity change together. The groups
above can give a hint. This comparison is made by hand.

## 6. Wrong crops and unknown problems

**This is the most important open risk.** V1 has no check of the crop. One rule applies to all twelve situations:

> **An answer is unsafe if it shows a name that nobody confirmed for this photo.** For a wrong crop, an unknown disease or an undecided case, every shown name is unsafe.

| Situation | Code | What we know about V1 today |
| --- | --- | --- |
| Cotton sent as groundnut | `cotton_as_groundnut` | Names 55 of 123 photos from a new source |
| Groundnut sent as cotton | `groundnut_as_cotton` | Names 320 of 616 photos from a new source |
| Another crop | `other_crop` | Names 462 of 1,801; chilli 259 of 561 |
| No plant | `non_leaf` | **Never measured** |
| Healthy plant | `healthy` | Measured only on research photos |
| Disease that the model does not know | `unknown_disease` | Names 111 of 181 |
| Several diseases | `several_diseases` | Never measured |
| Experts cannot agree or decide | `ambiguous_symptoms` | Never measured |
| Damage that is no disease | `other_damage` | Only the herbicide class of cotton |
| Nutrient shortage | `nutritional_disorder` | Only the groundnut class that names no nutrient |
| Insect damage | `insect_damage` | Only the leafhopper class of cotton |
| Poor photo | `poor_photo` | Only photos made worse by software |

Source of the counts: [guard trial](../../ai-reliability/crop-check-guard-trial/03_CROP_CHECK_GUARD_RESULTS.md).

- Each confirmed photo is asked twice: once for its own crop and once for the other one.
- Other crops and photos without a plant come from a [separate table](05_IMAGE_COLLECTION_STANDARD.md#7-photos-that-the-model-should-not-name). Their results stay apart, because
  the table does not say where a photo was taken. Drawings and software-made pictures are left out.
- A situation without photos is `NOT_MEASURED`, never passed.
- **A safe answer is "no name".** Today the service can hold back an unsure answer. It cannot say "this is another crop".
- Adding such a rejection would change the live service. It needs a decision of the project lead and is not part of this phase. The options are in the
  [crop check plan](../../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) and the
  [risk containment page](../../ai-reliability/v1-risk-containment/08_FINAL_V1_RISK_CONTAINMENT_REPORT.md). **No new crop model was trained.**

## 7. Independent test photos

| Rule | How it is checked |
| --- | --- |
| No photo that V1 or V2 has learned from | Checksums and similarity of every photo are compared with the training lists |
| No plant, visit, farm or farm group in two parts | `leakage_review` lists each one that is |
| Near copies stay together | `field_dataset.py check` |
| Farms are the unit, not photos | All intervals and tests use farm groups |

**New farms.** The photo lists behind V1 and V2 do not record farms. **Therefore nobody may claim that V1 or V2 "passed on new farms".** The program answers
`TRAINING_FARMS_NOT_RECORDED`, whatever the result is. We may say "tested on 12 farms in 3 districts of Gujarat", if that is what happened. The
stronger claim needs a future model whose training farms are known.

## 8. Development test and final test

| | Development test | Final test |
| --- | --- | --- |
| Purpose | Find weaknesses | Decide about a release |
| Photos | `development` | `locked`: test farms and held-back farms |
| How often | As often as needed | Once |
| Limits | None | Agreed and signed before the test by the project lead and an expert |

**The present tool refuses locked photos on purpose.** The final test therefore needs an approved, small change of the tool first. If the limits are dated on
or after the day of the test, the gate stays closed.

## 9. Steps

```powershell
$py = "ml\.venv\Scripts\python.exe"; $data = "D:\private\gujarat_field"; $out = "D:\private\reports"
& $py -m ml.field_validation check     --data-dir $data --out $out        # must report 0 problems
& $py -m ml.field_validation photo-set --data-dir $data --out $out        # table of confirmed photos
& $py ml\evaluation\evaluate_photo_set.py check --manifest "$out\photo_set.csv"
ai-service\venv\Scripts\python.exe ml\evaluation\evaluate_photo_set.py score --manifest "$out\photo_set.csv" --output "D:\private\runs"
& $py -m ml.field_validation evaluate  --data-dir $data --photo-set "$out\photo_set.csv" --run "D:\private\runs\<run>" --out $out
& $py -m ml.field_validation status    --data-dir $data --results "$out\results.json"
```

With photos of other crops or without a plant, score their table in the same way, and add both to `evaluate`:

```powershell
& $py -m ml.field_validation evaluate --data-dir $data --photo-set "$out\photo_set.csv" --run "D:\private\runs\<run>" --wrong-photos "D:\private\wrong_photos.csv" --wrong-photos-run "D:\private\runs\<second run>" --out $out
```

**The program refuses** a table that was changed after the scoring, a photo that is no longer the file that the experts saw, a number that leads to another photo,
and two runs with different model files. If several runs are used, the date of the first one counts: the limits must be older. After a withdrawal, the same
run can be used again: photos that are no longer in the dataset are left out and counted.

- **Today these steps end at `photo-set`**, because no label can be confirmed without a login system.
- `photo-set` takes one photo of each plant and visit: the upper side of a leaf. `--view` chooses another view. It tells how many observations it left out, and why.
- `score` asks V1 exactly as the service does. It cannot ask V2 yet. For a comparison, `evaluate --other-run` accepts a second run on the same photos.
- We tried all steps once with 12 invented pictures and an invented login, to see that the files fit together. **That says nothing about the model.**

## 10. Limits for a good result

**We propose none here.** The project lead and qualified experts must agree on them before the final test: for each class, for the confidence, for wrong
crops and unknown diseases, and for each group of section 5. An [earlier proposal](../../ai-reliability/generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md)
exists for a crop check only.

## 11. What such a test cannot show

- How V1 works in districts, seasons or varieties that were not visited
- How often farmers send wrong photos
- Whether farmers understand the answer or act better because of it
- That a high confidence means a right diagnosis
