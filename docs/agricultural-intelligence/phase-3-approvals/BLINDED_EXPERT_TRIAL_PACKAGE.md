# Blinded expert trial package

For the project lead and the data keeper. **Never send this page to a reviewer.**

**Status: the package is ready. No expert has received it, and there are no results.**

The trial tests the process with 20 public photos: are the instructions clear, how often do two experts agree, and do disagreements get recorded? It says nothing about accuracy in Gujarat.

## Where it is

| Folder on the project lead's computer | Contents | Send? |
| --- | --- | --- |
| `D:\SmartCropHealth_Expert_Trial_20261226\reviewer_1` and `reviewer_2` | One complete package for each expert | One folder to each expert |
| `D:\SmartCropHealth_Expert_Trial_KEY_DO_NOT_SEND_20261226` | The key, sources, licences and published labels | **Never** |

Both are outside Git. Make a backup of both, in separate places.

## What a reviewer receives

| File | Contents |
| --- | --- |
| `START_HERE.html` | Instructions, disease codes, the photos and photo credits |
| `photos` | 20 photos named by case code, such as `CASE-1A2B3C4D_1.jpg` |
| `review_sheet.csv` | One row for each case |
| `bud_necrosis_questions.csv` | 8 questions about signs, look-alikes, laboratory confirmation and samples |

| The sheet asks for | Column |
| --- | --- |
| Crop | `crop_seen` |
| Disease | `label` |
| Confidence | `confidence` |
| Uncertainty | `other_possible_labels`, `photo_good_enough` |
| Reasoning | `reasoning` |
| Laboratory need | `lab_test_needed` |
| Also | Severity, date, comments and the expert's code |

## What is hidden

| Hidden | How |
| --- | --- |
| Published label and original file name | New random names. The two experts get different names and a different order |
| Camera data | Photos were saved again without it |
| Crop | The sheet does not say it. It is a question |
| Model result | None was made for this package |
| The other expert's answers | Separate folders |
| Number of photos for each disease | Chosen at random. Only the key shows it |

**Limits.** The photos are public, so a determined person could find them online. The instructions ask reviewers not to. The photo credits name the datasets, as the licence requires, but not which photo is which. Some photos show a hand; none shows a face, and a person looked at all 20.

## Licence check

We read each licence on the dataset's own page on 26 December 2026.

| Dataset | Licence found | Used? |
| --- | --- | --- |
| Cotton, SAR-CLD-2024, [version 2](https://doi.org/10.17632/b3jy2p6k8w.2), Bangladesh | CC BY 4.0 | **Yes, 10 photos** |
| Groundnut leaf images, [version 3](https://doi.org/10.17632/22p2vcbxfk.3), Karnataka | CC BY 4.0 | **Yes, 10 photos** |
| Cotton, [t9hgvk2h9p](https://data.mendeley.com/datasets/t9hgvk2h9p/1) | Page: CC BY 4.0. A copy elsewhere: non-commercial | No, until the authors confirm |
| Groundnut, [x6x5jkk873](https://data.mendeley.com/datasets/x6x5jkk873/2) | Page: CC BY 4.0. The article's record: non-commercial, no changes | No, until the authors confirm |

As we read it, CC BY 4.0 allows sharing if we credit the authors, link to the licence and say what we changed. The reviewer page does this. `licence_and_source_manifest.csv` in the key folder keeps the source, licence, original file name and fingerprint of each photo.

**Commercial use.** `START_HERE.html` tells reviewers that the project may become commercial in the future, that this is not approved, and that their answers are used for research only unless they agree to more in writing. This trial is research. Using these photos or answers in a product is a separate question. See [permissions](COMMERCIAL_USE_AND_PERMISSIONS.md).

**No bud necrosis photo is included.** We found none with a clear licence and a laboratory-confirmed label. The 8 questions cover that disease instead. Grey mildew and target spot are missing for a similar reason.

## Run the trial

1. Get the project lead's approval, and check each expert's credentials.
2. Send one folder to each expert. They must not share answers.
3. Put the returned sheets back in the same folders. Keep the original replies too.
4. Compare them:

```powershell
$py = "ml\.venv\Scripts\python.exe"; $key = "D:\SmartCropHealth_Expert_Trial_KEY_DO_NOT_SEND_20261226"
& $py ml\experiments\e6_field_collection\expert_review.py compare --package-dir "D:\SmartCropHealth_Expert_Trial_20261226" --key-dir $key --report-dir "D:\trial_results" --predictions "$key\published_labels.csv"
```

`published_labels.csv` holds the dataset's own labels, not a model's. It uses the same layout, so the tool can set them beside the experts' answers. A published label can be wrong too. In this trial, `model_agrees` therefore means "agrees with the published label".

## Record disagreement

- The tool writes `expert_disagreements.csv` with both labels and both reasons. Neither answer is deleted.
- Settle each case with [Form 3](../expert-validation/REVIEWER_FORMS.md). "Unresolved" is allowed.
- If an expert sees a different crop from the dataset's record, the case appears in `answer_problems.csv`. Check the dataset, not the expert.
- A label that needs a laboratory ends as `awaiting_laboratory`. **These public plants cannot be tested, so such a case stays "suspected" forever.**

## The trial succeeds if

These are project targets.

- [ ] Both experts finish all 20 cases, or say why not
- [ ] No answer was changed by us
- [ ] Every disagreement is recorded with both reasons
- [ ] Unclear instructions are listed and corrected before field photos are reviewed

## Make a new package

If a folder or the key is seen by the wrong person, make a new package with a new random selection:

```powershell
& $py ml\experiments\e6_field_collection\build_public_trial.py --package-dir "D:\trial_02" --key-dir "D:\trial_02_key"
```
