# X3 training: decisions and open points

For the Project Lead and Member 2. Date: 28 December 2026.

**X3 is approved for research under conditions. The conditions are not all met, so training stays closed. Production use is blocked.** Nothing has been trained.

The machine-readable record is [x3.json](../../ml/cloud/governance/x3.json).

## Decisions

| Topic | Decision | Where it is set |
|---|---|---|
| X3 training | Research only, under conditions | `status` in the X3 plan: `CONDITIONALLY_APPROVED_RESEARCH_ONLY` |
| Computer | GTX 1650 in this computer. No cloud, no upload | `ml/cloud/templates/x3_source.json`, `x3_job_options.json` |
| Final permission to train, final model approval | Project Lead | `ml/cloud/templates/approvers.json` |
| Independent technical review, second assessment | Member 2 | the same file |
| Blind photo review | Both, each alone. Disagreements stay `UNRESOLVED` | `ml/experiments/v3_shared_x3/review.py`, unchanged |
| Limits | Proposed, not agreed | `ml/cloud/templates/gates.json` |
| Production | Blocked | the pipeline refuses the approval |

Neither person counts as an external agricultural expert. An agreement between them is called `TEAM_AGREED`, not a confirmed diagnosis.

## Conditions before training

| Condition | State on 28 December 2026 |
|---|---|
| Licence conflicts resolved | **Open.** See below |
| 21 configurations checked | Done. All settings are valid. 14 runs needed a correction in the pipeline, see below |
| Resources | Done, by measurement with synthetic pictures: 2.9 GB peak, 3.3 GB free on the card. Tight, so close other programs that use the card |
| Preparation is equal in training and use | Done. Same numbers for 500 real photos from all four collections |
| Locked photos stay out | Done. 5,284 training and tuning photos compared with 6,294 locked or undecided photos: no equal file, no look-alike, no shared group, no unseen collection |
| Photo files | Done. All 5,284 are readable and unchanged; none is in quarantine |
| Disk space | Done. 17 GB free on C:, 45 GB on D:. The run stops below 6 GB |
| Temporary test storage | Done. Tests write to `D:\SmartCropHealth_TestTemp` |
| Approvers named | **Open.** The Project Lead's name is missing |
| Limits agreed | **Open** |

These checks used a throwaway storage. They must run again in the real storage; steps 1 to 5 below do that.

## Licence conflicts

| Collection | Dataset page | Article of the authors | Photos in training and tuning | Used by |
|---|---|---|---|---|
| Ripon, cotton ([10.17632/t9hgvk2h9p.1](https://doi.org/10.17632/t9hgvk2h9p.1)) | CC BY 4.0 | CC BY-NC 4.0 | 590 | D1 and full: training. D2: development test |
| 1720 / Sasmal, groundnut ([10.17632/x6x5jkk873.1](https://doi.org/10.17632/x6x5jkk873.1)) | CC BY 4.0 | CC BY-NC-ND 4.0 | 888 | D2 and full: training. D1: development test |

**Every one of the 21 runs uses at least one of these collections for training.** So no run is free of the problem.

The open question is whether the article's licence also covers the photos. For 1720 it is also open whether resized photos or a trained model count as changed versions. This page is not legal advice.

Ways to resolve it:

1. **Ask the authors in writing**, naming the exact dataset version. Nobody has contacted them yet.
2. Get a legal or university decision that covers research use, and record it.
3. Leave both collections out. That changes the locked lists and the folds, and needs a new X3 plan.

Also open, but not a conflict: SAR-CLD and 10361 state CC BY 4.0 everywhere, without a legal review. The ImageNet start weights are unresolved for commercial use.

The data review can technically accept a licence conflict. For X3 it must not do so before one of the three ways is done.

## The 21 trainings

| Experiment | Change | Seeds | Lists | Trainings |
|---|---|---|---|---|
| X3-A | none | 42 | D1, D2, full | 3 |
| X3-F | seed | 43, 44 | D1, D2, full | 6 |
| X3-B | balanced sampling | 42 | D1, D2, full | 3 |
| X3-C | strong picture changes | 42 | D1, D2, full | 3 |
| X3-D | slower fine-tuning | 42 | D1, D2, full | 3 |
| X3-E | only the last three blocks learn | 42 | D1, D2, full | 3 |

| List | Training | Tuning | Development test | Classes with training photos |
|---|---|---|---|---|
| D1 | 2,345 | 488 | 882 | 10 of 16 |
| D2 | 1,969 | 476 | 944 | 10 of 16 |
| full | 4,320 | 964 | – | 16 of 16 |

- **Technically ready: yes. Allowed to start: no.**
- The folds leave out whole collections on purpose, so six classes have no training photos there. The pipeline refused this. It now accepts it for the locked plan only, and the data reviewer still sees the six classes.
- D1 has only 11 training photos of healthy cotton. D2 has no groundnut tuning photos.
- Fold results only help to choose between experiments. Only a model from the full list can go to the evaluation.
- If an experiment other than X3-A wins, the plan adds trainings with two more seeds. They are not part of the 21.
- Time: about 4 to 7 hours for all 21 (estimate). Models need less than 1 GB.

## The seven gates

| Gate | Checked by | State |
|---|---|---|
| 1. Origin and licence | data check and review | **Pending:** two conflicts |
| 2. No leakage | data check, and again before the evaluation | Clean in the trial check. Pending until it runs in the real storage |
| 3. Overall result against V1 | limits below | Pending |
| 4. Each class | limits below | Pending |
| 5. Unseen sources | all limits below use photos of new collections | Pending |
| 6. Calibration and unknown photos | limits below | Pending |
| 7. Fits the service | compatibility check | **Blocked** |

### Proposed limits, pending the Project Lead's approval

The V1 values come from saved predictions ([predictions.csv](../ai-audit/model-improvement/metrics/predictions.csv)) for 846 cotton and 456 groundnut photos of the four new collections. The locked X3 tests were not opened. For each value the weaker crop counts.

| Gate | Measure | V1 measured | Proposed limit | Target in the X3 plan |
|---|---|---|---|---|
| 3 | Macro F1 minus V1, same photos | – | at least 0.03 | – |
| 3 | Macro F1 on new collections | 0.2731 | at least 0.2731 | 0.85 |
| 3 | More wrong names than V1, upper end of the 95 percent interval | – | at most 0 | – |
| 4 | Lowest difference in recall to V1, over all classes | – | at least 0 | – |
| 4 | Lowest recall of a class | 0.0000 | **no proposal** | – |
| 6 | Calibration error (ECE) | 0.2081 | at most 0.2081 | – |
| 6 | Names with confidence 0.90 or more that are right | 0.7627 | at least 0.7627 | 0.95 |
| 6 | Unknown diseases that get a name | 0.8308 | at most 0.8308 | 0.05 |
| 6 | Wrong crop that gets a name | 0.5920 | at most 0.5920 | 0.02 |

**These limits mean "not worse than V1". They do not mean "good enough for farmers".** V1 is weak on new collections: it names 83 percent of the unknown cotton diseases. For any use beyond research, the targets of the plan are the better starting point.

- The value 0.03 is not new. The X3 plan already uses it as the smallest difference that counts.
- The lowest recall has no proposal, because V1 found none of 18 alternaria and none of 22 blight photos. The Project Lead must choose this limit, since the pipeline demands one.
- Some classes have only 18 to 22 photos. One photo changes their recall by about 5 points.
- V1's wrong-crop and unknown values come from similar, but not the same photos as the X3 tests. The final comparison measures both models on the same photos.
- No expert has confirmed the labels.

To agree on a limit, fill in `threshold`, `agreed_by` and `agreed_on` in `gates.json`. This must happen before the candidate is created.

## Why production stays blocked

1. The inference service loads **one model per crop**. X3 is **one shared model for cotton and groundnut** with 16 outputs.
2. The service prepares photos in V1's way. X3 needs another preparation.
3. X3's groundnut classes differ from the service's list: the combined leaf spot and rosette are missing.
4. X3 has no proven way to reject a wrong crop or an unknown disease.
5. The licences exclude or leave open commercial use.
6. There are no photos from fields in Gujarat and no check by an external expert.

A change of the backend or the service needs Member 2's explicit approval. Nothing was changed there. Nobody has the role `release_manager`, so no deployment can be recorded either.

## Roles: one point needs a decision

The pipeline has two rules: the person who starts a candidate can neither permit it nor review it.

| Who starts | Permission to train by the Project Lead | Final approval later |
|---|---|---|
| Project Lead | refused | refused |
| Member 2 | possible | refused, because Member 2 is also the reviewer |
| A third person | possible | possible |

So with two people, training is possible, but a final model approval is not. If Member 1 and the Project Lead are different people, Member 1 can start. Otherwise a third person or a changed rule is needed. The rule was not changed.

Member 2 also has the role `data_reviewer`, because somebody other than the submitter must review the data. The names in `approvers.json` are not protected by a login.

## First training: X3-A on fold D1

Run everything in the project folder, in one PowerShell window. **Steps 1 to 6 must succeed before step 7. Today step 1 is refused.**

Before step 1:

- Resolve the licence conflicts and record how.
- Put the Project Lead's name into `approvers.json` and copy it to `D:\SmartCropHealth_MLOps\records\approvers.json`.
- Fill in the limits. Copy `candidate.json` to `D:\SmartCropHealth_MLOps\x3-a-d1-42.json`, and put the limits and the name of the starter into it.
- The Project Lead changes `status` in `ml/experiments/v3_shared_x3/configs/plan.json` to `APPROVED`. The tests that expect the closed state will then fail and must be adapted.

```powershell
$env:SMART_CROP_ML_STORAGE = "D:\SmartCropHealth_MLOps"
$py = "ml\.venv\Scripts\python.exe"

# 1 and 2: list and check
& $py -m ml.cloud register-x3 1 --fold D1 --submitted-by "NAME" --connection ml\cloud\templates\x3_source.json
& $py -m ml.cloud validate x3-d1 1
# 3: Member 2 accepts the open points by name
& $py -m ml.cloud review-data x3-d1 1 --form D:\SmartCropHealth_MLOps\review-d1.json --confirm "x3-d1 1"
# 4: candidate
& $py -m ml.cloud create D:\SmartCropHealth_MLOps\x3-a-d1-42.json
& $py -m ml.cloud confirm-data v3-shared-x3 x3-a-d1-42
# 5: the Project Lead fills in the permit
& $py -m ml.cloud permit-form v3-shared-x3 x3-a-d1-42 > D:\SmartCropHealth_MLOps\permit.json
& $py -m ml.cloud permit v3-shared-x3 x3-a-d1-42 --form D:\SmartCropHealth_MLOps\permit.json --confirm "v3-shared-x3 x3-a-d1-42"
# 6: job folder
& $py -m ml.cloud prepare-job v3-shared-x3 x3-a-d1-42 --folder D:\SmartCropHealth_MLOps\jobs\x3-a-d1-42 --options ml\cloud\templates\x3_job_options.json
# 7: THIS STARTS THE TRAINING
& $py -m ml.cloud run-job D:\SmartCropHealth_MLOps\jobs\x3-a-d1-42\job
```

Suggested permit for this run: provider `local`, 2 hours, cost 0. More about each step: [CLOUD_TRAINING_GUIDE.md](CLOUD_TRAINING_GUIDE.md).

Steps 1 to 6 were tried on 28 December 2026 with the real D1 list, in a throwaway storage with invented approvers and limits. The lock was lifted only inside that trial program. Step 7 was not run.
