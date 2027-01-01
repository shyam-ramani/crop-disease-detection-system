# Candidates, evaluation and approval

For the project lead, reviewers and release managers. Code: `ml/cloud/registry.py`, `evaluate.py`.

**No program step can approve or deploy a model.** The program can go no further than `CANDIDATE_READY`. This list is separate from the service's `ai-service/model_registry.json`, which the module reads but never writes.

## States

| State | Set by | Condition |
|---|---|---|
| `CREATED` | program | data, recipe and agreed gates are fixed |
| `DATA_VALIDATED` | program | the dataset is `VALIDATED`, and every class has training photos (a locked plan may leave classes out) |
| `TRAINING` | program | an unused permit of a person |
| `TRAINING_FAILED` | person who runs the job | a reason. Going on needs a new permit |
| `EVALUATION_PENDING` | program | model and result belong to this very job |
| `EVALUATION_FAILED` | program | at least one gate is missed or not measured |
| `CANDIDATE_READY` | program | all gates are met |
| `APPROVED` | release approver | complete form, eight accepted reviews, the service can use the model |
| `REJECTED` | release approver | a reason or a form |
| `DEPLOYED` | release manager | approved, and the service's list really names this model |
| `ROLLED_BACK` | release manager | the service's list names the earlier models again |

`DEPLOYED` and `ROLLED_BACK` only write down what people did. The rollback itself is done by a person in the service. The approval saves which models were in the service at that time.

Each version is written once. Every change of state is a line in a history in which each line holds the checksum of the line before.

## People

The project lead writes `approvers.json` into the folder `records` of the storage folder. Without it, nobody can permit or approve anything.

Start from `ml/cloud/templates/approvers.json`. As long as a name is empty, the pipeline refuses the whole file.

```json
{"approvers": [{"id": "lead", "name": "…", "roles": ["release_approver"]},
               {"id": "expert", "name": "…", "roles": ["reviewer", "data_reviewer"]}]}
```

The person who started a candidate can neither permit nor approve it.

## Gates

The gates are fixed when the candidate is created, before anyone sees a result. `ml/cloud/templates/gates.json` names nine that are always needed. They belong to the [seven gates of X3](X3_TRAINING_GOVERNANCE.md). Its limits are empty on purpose, and the pipeline refuses it until the team has agreed on them.

| Gate | Target in the X3 plan (not agreed yet) |
|---|---|
| macro F1 on new collections, weaker crop | 0.85 |
| lowest recall of a class on new collections | none |
| unknown diseases that get a name | at most 0.05 |
| photos of the wrong crop that get a name | at most 0.02 |
| very sure names that are right | 0.95 |
| macro F1 compared with V1 | none |
| more wrong names than V1 (upper end of the interval) | none |
| calibration error on new collections | none |
| lowest difference in recall to V1, over all classes | none |

Accuracy is reported, but it is not one of the needed gates.

## Evaluation

- Every candidate is measured once. There is no second try with the same tests.
- Temperature and rejection limits come from the tuning photos only.
- V1 is compared on the same photos, and only on those it never learned from. None of the 1,309 X3 test photos from new collections were used to train V1.
- Exact copies and artificially changed photos are refused as evidence. Photos that look like training photos are left out and counted.
- The report shows, for each crop: accuracy, macro F1, precision and recall of each class, confusion table, calibration, familiar and new collections, unknown diseases, wrong crop, other plants, photos without a leaf.
- Differences to V1 have a 95 percent interval. Whole groups are drawn for it, because photos in a group are not independent.

## Known limits

- **An X3 model cannot be approved at present**, even with a complete form. The service cannot use a shared model or its photo preparation.
- A model needs all cotton classes, then all groundnut classes, for this evaluation.
- The X3 test photos with two diseases and those without an exact name (526 photos) are not part of it.
- There is no command yet that turns the locked X3 tests into an evaluation dataset. The X3 rules open them only after the final choice is written down.
- Names in `approvers.json` are not protected by a login.
