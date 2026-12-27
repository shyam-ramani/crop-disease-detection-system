# Phase 8 — Handoff to Member 2

For: Member 2 (backend, app and deployment). Date: 26 December 2026.

**Key point: you do not have to change anything today. The AI service, its API and its models are the same as before. This page shows what you will
receive when a model is approved one day.**

We changed none of your files.

## The package

An approved model comes as one folder: `handoff/MODEL/VERSION/`.

| File | Purpose |
| --- | --- |
| `MODEL-VERSION.pt` | Model file |
| `MODEL-VERSION_config.json` | Classes, temperature, limit, photo preparation |
| `proposed_registry_entry.json` | New text for one crop in `ai-service/model_registry.json` |
| `rollback_registry_entry.json` | The entry that was live when the package was made |
| `manifest.json` | Checksums, approver, dataset, run, licence statuses, steps |

**A package exists only after a person approved the model.** `manifest.json` says `deploys_anything: false`.

## Steps to use it

1. Check the files after copying: `ml/.venv/Scripts/python -m ml.pipeline verify-package FOLDER`.
2. Compare `service_registry_sha256_at_handoff` with the live list. If they differ, someone changed the live list. Stop and ask.
3. Test the package in staging.
4. Copy the model file and the configuration to the models folder. Keep the old files. The names differ, so nothing is overwritten.
5. Change `ai-service/model_registry.json` in a reviewed commit, with the project lead's yes.
6. Restart the service. It compares the checksum and five settings, and refuses a file that does not match.
7. Tell the release manager, who writes it down with `record-deployment`.

**To go back:** restore the old entry from `rollback_registry_entry.json` and restart. The old model file must still be there.

## What stays the same

| Item | Rule |
| --- | --- |
| Answer format | No change. `model_version` in the answers shows the new version |
| Classes | Same names in the same order as today. Another list is refused before approval |
| Photo preparation | Comes from the configuration. You do nothing |
| 0.70 limit | Comes from the configuration |
| V2 | Not affected and still off. The package replaces a V1 entry only |

Store `model_version` with each prediction. After a change, old and new results must stay distinguishable.

## Who is responsible

| Subject | Member 1 | Member 2 |
| --- | --- | --- |
| Data checks, training, evaluation, package | Yes | |
| Agreed limits and approval | Prepares | Project lead and experts decide |
| Login and roles for approvers | | Yes, if several people use it |
| Object storage, access rights, backup | Interface (`ml/pipeline/storage.py`) | Yes |
| Staging, deployment, going back | Helps | Yes |
| Farmers' photos for training | Checks them | **Send none without written consent and a project decision** |

## Rules for a later connection

- Give the app **read access only** to the pipeline list. Never build a button that sets `APPROVED` without a login and a role check.
- The AI service needs no access to the pipeline folder.
- Never load a model file whose checksum is not in the live list. Use the safe loader (`weights_only=True`).
- The pipeline folder contains local folder names. Do not publish it.

## Questions for you

1. Where will model files be stored when the service runs in a container? The service has no Dockerfile yet.
2. Do you want the model list in the database later, or as files?
3. Can your login supply the roles `reviewer`, `release_approver` and `release_manager`?
