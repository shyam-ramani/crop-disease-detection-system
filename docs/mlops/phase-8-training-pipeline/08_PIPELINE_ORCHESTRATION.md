# Phase 8 — Running the pipeline

For: the AI team. Date: 26 December 2026.

**Key point: one command runs 13 stages in order and stops at "approval pending". A failed stage can never look like a success.**

## Stages

| # | Stage | Result |
| --- | --- | --- |
| 1 | `dataset_registration` | Dataset and its checksum |
| 2 | `dataset_validation` | Status. Stops here if the data is rejected or needs a person |
| 3 | `quality_analysis` | Findings about the photos |
| 4 | `provenance_check` | Origin and licence of each source |
| 5 | `leakage_check` | Groups and frozen split |
| 6 | `preprocessing` | All photos unchanged; preparation and classes fixed |
| 7 | `training` | Best model, history |
| 8 | `evaluation` | Results on the test photos |
| 9 | `calibration` | Temperature, before and after |
| 10 | `error_analysis` | List of errors |
| 11 | `baseline_comparison` | V1, V2 and limits |
| 12 | `artifact_creation` | Model file, configuration, service check |
| 13 | `registry_registration` | Entry in the pipeline list |
| 14 | `human_approval` | **People** |
| 15 | `deployment_handoff` | **People** start it; the program builds the package |

## Commands

Start each with `ml/.venv/Scripts/python -m ml.pipeline`.

| Command | Purpose |
| --- | --- |
| `register`, `validate`, `dataset-status`, `split-preview` | Data |
| `review-dataset` | A person accepts open points |
| `run plan.json --gates gates.json` | Create and start a run |
| `run-status RUN` | Show a run |
| `resume RUN` | Continue after a stop |
| `resume RUN --retry` | Run a failed stage again |
| `models`, `model` | Show the pipeline list |
| `approval-form`, `decide`, `handoff`, `verify-package`, `record-deployment`, `withdraw` | Approval and handoff |

## Rules

- The plan is fixed when the run is created. Other settings need a new run.
- Each attempt has its own folder. Old attempts and their error texts stay.
- A finished stage is not repeated. If one of its files changed, the run stops.
- A failed stage runs again only with `--retry`. Training continues after its last complete epoch.
- Two programs cannot work on the same run.
- **Before and after each start, the program compares the checksums of all V1 and V2 files and the live list.** A difference makes the run `FAILED`.

## Where things are

Everything is below `ml/pipeline/workspace/`. Git ignores this folder. Another place outside the project can be chosen with `--workspace`. Any
other folder inside the project is refused.

| Folder | Content |
| --- | --- |
| `datasets/ID/VERSION/` | Record, file list, checks, splits |
| `runs/RUN/` | Plan, state, log, one folder for each stage and attempt |
| `registry/MODEL/VERSION/` | Entry, history, decision |
| `handoff/MODEL/VERSION/` | Package for Member 2 |

A run with its package needs about 50 MB. Photos are not copied. **Make backups of this folder.** Git does not contain it.

## Code

| File in `ml/pipeline/` | Task |
| --- | --- |
| `datasets.py`, `provenance.py`, `validation.py`, `splits.py` | Data |
| `preprocessing.py`, `training.py` | Training |
| `evaluation.py`, `comparison.py` | Results |
| `registry.py`, `approval.py`, `handoff.py` | List, people, package |
| `orchestrator.py`, `__main__.py` | Run and commands |
| `storage.py`, `common.py` | Files, checksums, protection |

We used one file for each part instead of the suggested subfolders. Older code is reused for the picture fingerprint, blur, similarity, photo
preparation, training of one epoch and focal loss. No older script was changed.
