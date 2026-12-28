# Training step by step

For the person who runs a training. All commands start in the project folder. `python` means `ml\.venv\Scripts\python.exe`.

Each command has `--help`. A refusal shows a short code and a reason, and changes nothing.

## Once

```powershell
$env:SMART_CROP_ML_STORAGE = "D:\SmartCropHealth_MLOps"
```

The project lead writes `approvers.json` into `D:\SmartCropHealth_MLOps\records`; see [MODEL_REGISTRY_AND_APPROVAL.md](MODEL_REGISTRY_AND_APPROVAL.md).

## 1. Data

```powershell
python -m ml.cloud register dataset.json photos.json
python -m ml.cloud validate my-dataset 1
python -m ml.cloud review-data my-dataset 1 --form review.json --confirm "my-dataset 1"
```

The last line is needed only for `REQUIRES_REVIEW`. `review.json`: `{"reviewer_id": "expert", "accepted": ["code of each open point"], "reason": "…"}`

For X3: `register-x3 1 --fold full --submitted-by "…" --connection source.json`. It is refused until the X3 plan is approved.

## 2. Candidate and permit

```powershell
python -m ml.cloud create candidate.json
python -m ml.cloud confirm-data my-model a1
python -m ml.cloud permit-form my-model a1 > permit.json
python -m ml.cloud permit my-model a1 --form permit.json --confirm "my-model a1"
```

Another person fills in `permit.json`: `decision` is `PERMIT`, and it needs a provider (`local`, `remote-vm` or `runpod`), the most hours, the highest cost and a statement. A permit starts nothing and counts for one job.

## 3a. Train on this computer

```powershell
python -m ml.cloud prepare-job my-model a1 --folder D:\jobs\a1 --options options.json
python -m ml.cloud run-job D:\jobs\a1\job
```

## 3b. Train on a rented machine

Read [CLOUD_PROVIDER_SETUP.md](CLOUD_PROVIDER_SETUP.md) and [SECURITY_AND_COST_CONTROLS.md](SECURITY_AND_COST_CONTROLS.md) first.

```powershell
python -m ml.cloud prepare-job my-model a1 --folder D:\jobs\a1 --options options.json
python -m ml.cloud plan-remote D:\jobs\a1 --provider remote-vm --price-per-hour 0.50
```

This writes `program.tar.gz`, `run.sh` and `plan.json`. A person rents the machine, copies the files, runs `bash run.sh`, copies `job/out` back, and deletes the machine.

## 4. Result

```powershell
python -m ml.cloud collect my-model a1 --folder D:\jobs\a1\job
python -m ml.cloud evaluate my-model a1 my-tests 1
python -m ml.cloud history my-model a1
```

`evaluate` works once per candidate.

## 5. Decision

```powershell
python -m ml.cloud approval-form my-model a1 > decision.json
python -m ml.cloud decide --form decision.json --confirm "my-model a1"
```

## If something stops

| Case | What to do |
|---|---|
| Program or machine stopped | the same `run-job` again. It goes on after the last finished epoch and ends with the same weights as an undisturbed run |
| Connection to the photos lost | up to two automatic restarts, then as above |
| `INCOMPLETE`, the time of the permit is used up | `failed`, a new permit, then `prepare-job` with a new folder and `--continue-from` the old job folder |
| `out_of_memory` | use a card with more memory. Another batch size is another experiment |
| `training_diverged` | the loss is not a number. `failed`, then find the reason |
| `cannot_continue` | settings, photos or library versions changed since the stop |
| `disk_almost_full` | free some space. Nothing is deleted automatically |

## Settings

Recipe: `ml/cloud/templates/recipe.json`. With `"plan": "v3_shared_x3"`, all settings come from the X3 plan, and only its experiments and seeds are allowed. Half precision (`mixed_precision`) stays off without a graphics card and on GTX 16 cards, even if it is requested.

Job options: `ml/cloud/templates/job_options.json`. They do not change the result, except `device`.

## Which numbers to trust

Tests with synthetic pictures show that the program works. They say nothing about diseases. Results on research photos are no proof for fields in Gujarat.
