# Cloud training: architecture

For the project team. Written on 27 December 2026, together with the module `ml/cloud`.

## In short

`ml/cloud` can train a model on another computer while the photos arrive in batches from remote storage. Nobody needs the complete dataset on their own computer. It checks the data, records every step, compares a candidate with V1, and stops where a person must decide.

It has been tested with synthetic pictures only, on this computer. No real model was trained, no cloud account was used, and no machine was rented.

## What existed before, and what is reused

| Part | Existing code | Use in `ml/cloud` |
|---|---|---|
| Records that cannot be changed, history with checksums | `ml/pipeline/storage.py`, `common.py` | used as it is |
| Dataset status, human review, licences | `ml/pipeline/datasets.py`, `validation.py`, `provenance.py` | used as it is; the new records have the same form |
| Image check, picture fingerprints | `ml/pipeline/validation.py` | used as it is |
| People and approval forms | `ml/pipeline/approval.py` | used as it is |
| Networks, start weights, repeatable settings | `ml/pipeline/training.py`, `ml/training/train_baseline.py` | used as it is |
| V3 photo preparation and picture changes | `ml/v3_candidate/prepare_tests.py`, `train.py` | used as it is |
| Formulas for limits, rejection and wrong names | `ml/v3_candidate/evaluate.py` | used as it is |
| V1 as the frozen baseline, gates | `ml/pipeline/comparison.py` | used as it is |
| Locked X3 lists and plan | `ml/experiments/v3_shared_x3/manifests.py`, `configs/plan.json` | read only |

Why a new training loop? The existing ones need all photos in local folders, and they keep the best epoch. The X3 plan demands the last epoch, a shared model for two crops, and other sampling. The Phase 8 pipeline (`ml/pipeline`) stays the way for models of one crop with local photos.

## The parts

```text
photo storage          connectors.py   local, project, Hugging Face, S3
      |                stream.py       batches, checksum of every photo, optional cache
dataset record         data.py         list with checksum, label, group, part
data checks            checks.py       report and quarantine list
candidate and states   registry.py     permits, decisions, history
job folder             jobs.py         prepare -> run -> collect -> measure
training               engine.py       checkpoints, continue, limits
X3 recipe              x3.py           plan -> settings, photo preparation
run log                tracking.py     log file, MLflow if wanted
evaluation             evaluate.py     candidate and V1 on the same photos
machines, model store  providers.py    plans for a person, S3 model store
```

The training computer gets only a program bundle and a job folder. It gets no approver list, no history and no test photos.

## The way of a candidate

```text
CREATED -> DATA_VALIDATED -> [permit by a person] -> TRAINING -> EVALUATION_PENDING -> CANDIDATE_READY -> [person] APPROVED -> [person] DEPLOYED -> [person] ROLLED_BACK
                                                     |                |                       |
                                              TRAINING_FAILED   EVALUATION_FAILED          REJECTED
```

## Status of each part

| Part | Status |
|---|---|
| Local and project photos, cache, batches | works, tested |
| Hugging Face files | works against a test server; never used with the real service |
| S3 | reading works with the real boto3 against a test server; never used with a real storage |
| Data checks, candidate states, permits, approval | works, tested |
| Training on the processor and on the GTX 1650 | works with synthetic pictures; two runs gave the same weights |
| Half precision | written; never run on a suitable card |
| Evaluation against V1 | works with the real V1 files and synthetic pictures |
| RunPod and remote machine | writes plans only. The program bundle was tested on this computer, not on a rented one |
| X3 training | closed: approved for research under conditions that are still open, see [X3_TRAINING_GOVERNANCE.md](X3_TRAINING_GOVERNANCE.md) |
| Upload of photos to remote storage | does not exist, on purpose |

## Risks

- **X3 cannot go into the present service.** The service expects one model per crop and another photo preparation. The pipeline therefore refuses to approve an X3 model. Changing the service needs its own decision.
- **Library versions change the preparation.** Another version of Pillow or NumPy can change the numbers. The model stores a fingerprint of the preparation, and a computer with another one refuses to measure it.
- **Different graphics cards give slightly different results.** Repeatable means: same card, same versions, same settings.
- **A local file cannot prove who is typing.** `approvers.json` names people, but there is no login.

## Next steps, each with its own decision

1. Resolve the licence conflicts of two X3 collections.
2. Name the Project Lead in `approvers.json`, and agree on the limits.
3. Decided on 28 December 2026: X3 uses the GTX 1650, not the cloud. The locked list is only 1.11 GB.
4. Only for the cloud: check the licences, then choose a private storage and approve the upload.
