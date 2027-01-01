# 06. Design of a commercial training pipeline

For the AI team, Member 2 and the project lead. Draft 1.0, 26 December 2026.

> **Design only.** Nothing here was built, switched on or run. V1 and V2 do not change, and no backend, app or deployment file was edited.

## The path

```text
1 Dataset submission
2 Licence and permission check ----> rejected or quarantined: stop
3 Image check
4 Preprocessing
5 Dataset version (frozen)
        project lead approves the training run
6 Training
7 Evaluation ----------------------> any required test fails: stop
8 Model list (candidate only)
9 Human approval ------------------> no signature: stop
10 Deployment (started by a person)
```

There is no way around a step. A stopped item goes back to step 1 as a new submission, and its old record stays.

## Each step

| Step | Comes in | Must be true to continue | Written record | Responsible |
| --- | --- | --- | --- | --- |
| **1. Submission** | Files, source and [dataset record](04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md#the-record-that-every-dataset-needs) | Record complete; files stored in a closed waiting area | Who, when, file hashes | Person who submits |
| **2. Licence and permission check** | Record and evidence | Machine rules pass, and people approve this version for this use | Status, reasons, signatures | Data keeper, lawyer, project lead |
| **3. Image check** | Approved files | Files open; no people or private details; no restricted or near-identical photos; labels meet the expert rules | List of removed photos, with reasons | AI team, expert |
| **4. Preprocessing** | Checked photos | Only listed changes; each result points to its original | Code version, settings, old and new hashes | AI team |
| **5. Dataset version** | Prepared photos | Frozen. All photos from one farm stay in one part: training, tuning or test | Hash of the full list, permissions and credit file | Data keeper |
| **6. Training** | Frozen version, approved weights or none | See "Before training starts" | Full training record | AI team |
| **7. Evaluation** | Model and locked test set | Every required test passes | Report for each test, including failures | Someone who did not train it |
| **8. Model list** | Model that passed | Hashes and history complete | Entry with the status "candidate" | AI team |
| **9. Human approval** | Candidate and all reports | Every required signature | Signed decision for one version, use and region | Institution, lawyer, expert, project lead |
| **10. Deployment** | Approved model | A named person starts it; the way back was tested | Date, person, version, earlier version | Member 2, after project lead's yes |

## Before training starts

The program should stop if any answer is no:

1. Is there a written approval for this training run, with its use (`product_development` or `commercial_deployment`)?
2. Is every photo in a frozen version that is "Approved" for that use, or a wider one?
3. Does every file match its hash?
4. Is every photo absent from the block list of research photos, including near-identical ones?
5. Are the starting weights "none", or on the approved list with the same hash?
6. Are internet downloads switched off, so that weights cannot arrive unnoticed?
7. Do all labels come from approved people or sources, not from a research model?
8. Have any permissions been withdrawn since the version was frozen?

**If a check cannot run, the answer is no.** There is no "skip" setting.

The block list would hold the hashes of all research photos. A dataset could be taken off it only by an approval in step 2, recorded by name.

## The training record

| Group | What is saved |
| --- | --- |
| Data | Version and hash of each dataset; photo count for each source, class and permission |
| Weights | "None", or name, hash and approval number |
| Code | Exact code version. Training stops if there are unsaved changes |
| Settings | All settings, random seed, class list |
| Computer | Software versions, operating system, graphics card |
| Result | Model hash, dates, and the person who started it |
| Other parts | The same history for the crop check, unknown-photo check, confidence settings and limits |

From one model hash, a reader must be able to reach every photo, permission and licence. From one farm code, the data keeper must be able to find **every model** that learned from it.

## Evaluation that can stop a model

The limits must be written **before** the test. We propose no numbers here, because experts and the institution must agree on them.

| Test | Stops the model if |
| --- | --- |
| Independent Gujarat farms, never used in training or tuning | No such test exists, or a limit is missed |
| Each disease class alone | A class falls below its limit, or has too few photos to judge |
| Photos of other crops, poor photos and unknown diseases | It answers too often when it should refuse |
| Confidence | It is confident but wrong more often than agreed |
| Different phones, districts and growth stages | One group is much worse than the rest |
| Safety wording | It gives a pesticide recommendation without the needed approvals |
| Repeat test by a second person | The result cannot be repeated |

A failed model can never be moved forward by hand. It may be studied, and a new version may be submitted.

## Model statuses

| Status | Set by | Next step |
| --- | --- | --- |
| Research only | Default for V1, V2 and all experiments | **None.** It cannot become commercial |
| Candidate | Program, after step 7 | Human approval |
| Approved for a trial | People | Trial that is not sold |
| Approved for release | People, with separate approval to sell | A person starts deployment |
| Released | Member 2 | Watch, or withdraw |
| Blocked or withdrawn | Anyone may ask; project lead decides | None |

A program must never set "approved" or "released". The service should refuse a commercial model without a valid approval, in the same way as it refuses a changed V1 file today.

## If a permission is withdrawn

1. Mark the farm's photos as rejected on the same day.
2. Find every dataset version and model that used them.
3. Stop new training with those versions.
4. Tell the project lead. A lawyer decides what happens to finished models. We cannot remove what a model has learned.
5. Record the action without the farmer's name.

## What would have to be built

Not started. Each item needs approval first.

| Item | Owner | Can it reuse existing work? |
| --- | --- | --- |
| Dataset record checker | Member 1 | Ideas from the [field data checker](../../../ml/experiments/e6_field_collection/field_dataset.py) |
| Block list of research photos | Member 1 | Hashes already exist in the training lists |
| Training start check and record | Member 1 | New |
| Separate commercial model list | Member 1, then Member 2 | Same idea as the V1 list |
| Approval check before loading a model | Member 2, by agreement | Same idea as the V1 hash check |
| Storage with separate access rights | Data keeper, Member 2 | New |
| Tests that try to break each rule | Member 1 | New: one test for each rule G1 to G19 |
