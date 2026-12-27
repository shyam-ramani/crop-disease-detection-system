# Expert validation workflow

For the project lead, the data keeper and the experts. It covers two separate jobs:

| Job | What the expert decides | Where it is recorded |
| --- | --- | --- |
| **A. Knowledge review** | Whether our disease information is right for Gujarat | [Question tracker](EXPERT_QUESTION_TRACKER.csv) and [entry tracker](KB_ENTRY_REVIEW_TRACKER.csv) |
| **B. Photo labelling** | What each field photo shows | The dataset tables |

**No expert has been named or contacted, and nothing has been approved.** Every row in both trackers is open.

## Research verification is not expert approval

| | Research verified | Expert approved |
| --- | --- | --- |
| Means | Independent sources agree | A named expert accepted it for a stated area |
| Decided by | The checking tool, from the sources | A person, with a signed record |
| Now | 8 of 38 entries | 0 of 38 entries |

The trackers keep them in different columns. An automatic test fails if an entry is marked approved without a reviewer, date and signed record.

## Who is needed

This is our suggestion. The experts may redirect a question.

| Crop | Disease | Questions | Who should answer |
| --- | --- | --- | --- |
| Cotton | Anthracnose | 15 | Plant pathologist (fungal naming) |
| Cotton | Cercospora leaf spot | 11 | Plant pathologist |
| Cotton | Grey mildew, Alternaria leaf spot | 24 | Plant pathologist (fungal naming) |
| Cotton | Cotton leaf curl disease, Verticillium wilt | 14 | Plant virologist (leaf curl) and plant pathologist (wilt) |
| Cotton | Leaf reddening | 16 | Soil scientist or plant nutritionist |
| Cotton | Leaf variegation | 12 | Plant pathologist with a diagnostic laboratory |
| Cotton | Root rot | 10 | Plant pathologist (soil-borne diseases) |
| Cotton | Tobacco streak virus disease | 13 | Plant virologist |
| Groundnut | Peanut bud necrosis disease | 5, 6 | Groundnut agronomist; Plant virologist or plant pathologist with survey data |
| Groundnut | Dry root rot | 9 | Plant pathologist (soil-borne diseases) |
| Groundnut | Late leaf spot | 8 | Plant pathologist |
| Groundnut | Pepper spot and leaf scorch | 17 | Plant pathologist |
| Groundnut | Peanut clump disease | 21 | Plant virologist and groundnut agronomist |
| Groundnut | Peanut mottle | 18 | Plant virologist |
| Groundnut | Root-knot nematode | 19, 20 | Nematologist |
| Groundnut | Groundnut rosette | 1, 2, 3, 4 | Plant virologist; Plant virologist with a diagnostic laboratory; Plant pathologist with extension experience |
| Groundnut | Peanut stem necrosis disease, Web blotch | 23 | Plant virologist (stem necrosis) and plant pathologist (web blotch) |
| Groundnut | Stem rot, Peanut clump disease | 7 | Plant pathologist and groundnut agronomist |
| Groundnut | Stem rot | 22 | Plant pathologist (soil-borne diseases) |
| Cotton | Root rot | 27 | Plant pathologist (soil-borne diseases) |
| Cotton | Grey mildew, leafhopper injury, leaf reddening, both boll rots, Myrothecium leaf spot, rust | 28 | Cotton pathologist and entomologist with Gujarat field data |
| Cotton | Herbicide injury | 30 | Agronomist or weed scientist |
| Groundnut | Peanut clump and four other diseases | 25 | Plant pathologist and groundnut agronomist |
| Both | Root rot, stem rot, dry root rot | 26 | Plant pathologist (soil-borne diseases) |
| Both | Cotton rust, aflatoxin risk | 29 | Plant pathologist |

Numbers refer to the [question list](../KNOWLEDGE_BASE_EXPERT_REVIEW_QUEUE.md).

One plant pathologist can answer most cotton questions. **A plant virologist is essential for groundnut**, because the first priority, bud necrosis, needs a laboratory test. The [institution list](../../ai-audit/e6-field-validation/field-execution/02_AGRICULTURAL_INSTITUTION_DIRECTORY.md) shows where to ask.

For labelling, two experts must work separately. A third is needed only when they differ.

## Before an expert starts

1. The expert fills in the [reviewer form](REVIEWER_FORMS.md) and declares any conflict of interest.
2. The project lead checks the credentials with the institution.
3. The data keeper gives the expert a code, such as `EXP_REV_01`, and sets `credentials_status` to `verified`. The name stays in an offline file.

## A. Knowledge review

1. Send the questions for that expert's field, with the [claim register](../phase-2-knowledge-base-completion/CLAIM_REGISTER.csv).
2. The expert answers with a reason or source, and says which area the answer covers. "Not known" is a valid answer.
3. Record it in the question tracker:

| `status` | When |
| --- | --- |
| `open` | No answer yet |
| `answered` | One expert answered |
| `disagreement` | Two experts differ. Keep both answers |
| `resolved` | Settled, with a reason in `final_answer` |
| `not_known` | The expert says current knowledge cannot answer it |

4. The expert then decides on each entry: `approve`, `approve_with_changes` or `reject`. Set `expert_review_status` to match:

| `expert_review_status` | When |
| --- | --- |
| `pending` | No decision |
| `approved` | Approved, and any requested change has been made |
| `changes_requested` | `approve_with_changes`, until the change is made and confirmed |
| `rejected` | Must not be shown |

5. A developer copies an approval into the entry file and raises the knowledge base version. An approval belongs to the version the expert read. If the text changes later, it needs a new approval.
6. Approving an entry does not approve its products. The expert must also fill in `products_checked`, and the developer records the date of the label check in `label_checked_on`.

## B. Photo labelling

### 1. Prepare a blinded package

```powershell
$py = "ml\.venv\Scripts\python.exe"
& $py ml\experiments\e6_field_collection\expert_review.py blind --data-dir "D:\private\gujarat_field" --package-dir "D:\private\package_01" --key-dir "D:\private\key_01"
```

This makes one folder for each expert. The second expert gets at least 1 plant in 5 of each crop, chosen at random.

| The expert sees | The expert does not see |
| --- | --- |
| Random case code, photos, crop, date, stage, days after sowing, variety, recent sprays | Collector's guess, model result, farm, original file name, notes, the other expert's answer |

Photos with errors, or without consent, are left out. **Send only the `reviewer_1` or `reviewer_2` folder. Never send the key folder.**

### 2. The expert labels

Each expert fills in `review_sheet.csv` with the [labelling guide](../field-collection/EXPERT_LABELLING_GUIDE.md). Every case needs `expert_id`, `crop_seen`, `label`, `confidence`, `reasoning` and `reviewed_on`.

### 3. Compare the answers

Put the returned sheets back in the same folders, then run:

```powershell
& $py ml\experiments\e6_field_collection\expert_review.py compare --package-dir "D:\private\package_01" --key-dir "D:\private\key_01" --report-dir "D:\private\results_01" --predictions "D:\private\model_predictions.csv"
```

`--predictions` is optional. Make that file from the [template](../field-collection/templates/MODEL_PREDICTIONS_TEMPLATE.csv), with one row per photo from the V1 or V2 result. A prediction stays hidden until the expert review of that case is finished.

| Result file | Use |
| --- | --- |
| `review_status.csv` | Where each case stands |
| `expert_disagreements.csv` | Cases where the experts differ, ready for a decision |
| `proposed_labels.csv` | Labels to copy into the photo table, after you check them |
| `model_comparison.csv` | Model result beside the expert label |
| `answer_problems.csv` | Missing or invalid answers to send back |
| `review_summary.json` | Counts and agreement |

| Case status | Next step |
| --- | --- |
| `awaiting_first_review`, `awaiting_second_review` | Wait for the expert |
| `needs_second_opinion` | The first expert had low confidence. Ask a second |
| `disagreement` | Start step 4 |
| `awaiting_laboratory` | Suspected only. Keep the photo `pending` until a laboratory reports on a sample from the same plant |
| `ready_to_confirm` | Copy the label into the photo table |

### 4. Settle disagreements

1. Copy the row into the dataset's `expert_disagreements.csv` with status `open`.
2. The two experts discuss it, or a third expert decides. They still do not see the model's result.
3. Fill in `final_label`, `adjudicator_id`, `decided_on` and `reason`, and set `resolved`. Both first answers stay in the row.
4. If nobody can decide, set `unresolved` and label the photo `unknown_unresolved`. That is a useful result.

### 5. Report agreement honestly

- Give the number of cases labelled twice, the share that agreed, and Cohen's kappa, which corrects for lucky agreement.
- With few cases, these figures are rough. Report the count beside them.
- `model_agrees` compares one photo with one label. It is not an accuracy figure until the test farms are separate and the labels are confirmed.

## The 20 public-photo cases

Use the [new practice package](../phase-3-approvals/BLINDED_EXPERT_TRIAL_PACKAGE.md). It holds 20 public photos whose licences allow sharing, and both experts see all of them.

**Do not send the [older list](../../ai-audit/e6-field-validation/blinded_expert_review_cases.csv), or a package made from it.** One column holds the published answer, the file paths name the disease, and the licences of 5 photos are unclear.
