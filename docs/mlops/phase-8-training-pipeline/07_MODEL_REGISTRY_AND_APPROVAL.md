# Phase 8 — Model list and human approval

For: the project lead, reviewers and the AI team. Date: 26 December 2026.

**Key point: the program can take a model as far as "review required". Every later step needs a named person. At the moment nobody is named,
so no model can be approved.**

## Two separate lists

| | Pipeline list | Live list |
| --- | --- | --- |
| Place | `ml/pipeline/workspace/registry/` | `ai-service/model_registry.json` |
| Content | Every new candidate | The V1 models in use |
| Written by | The pipeline | People, in a reviewed commit. **The pipeline only reads it** |

## States

| State | Set by |
| --- | --- |
| `EXPERIMENTAL` | Program |
| `EVALUATED` | Program, when all five reports exist |
| `REVIEW_REQUIRED` | Program |
| `APPROVED` or `REJECTED` | Release approver |
| `DEPLOYMENT_ELIGIBLE` | Release manager, when the package is ready |
| `DEPLOYED` | Release manager, after people deployed it. This only writes it down |
| `WITHDRAWN` | Release approver, possible from every open state |

No state can be skipped. `REJECTED` and `WITHDRAWN` are final. We added these two to the requested list, because a refusal needs its own state.

## What an entry holds

Model ID, version, crop, design, dataset with version and checksum, split, run, model file with checksum, photo preparation, class mapping
version, starting weights, licence statuses, code version, five reports with checksums, and the result of the service check.

- A version is written once. Names such as `v1`, `v2` and `1.0.0` are refused.
- Each line of the history contains the checksum of the line before. A change in the middle is noticed.
- If a model file or report changes, the entry cannot be used any more.

## People

The project lead creates `ml/pipeline/workspace/approvers.json` by hand:

```json
{"approvers": [{"id": "short-name", "name": "Full name", "roles": ["reviewer"]}]}
```

| Role | May do |
| --- | --- |
| `data_reviewer` | Accept open points of a dataset |
| `reviewer` | Sign one of the eight reviews |
| `release_approver` | Give the final approval or refusal |
| `release_manager` | Prepare the package, write down a deployment |

One person may have several roles. **The person who started the run cannot review or approve it.** The person who submitted a dataset cannot
accept it.

## Approval, step by step

1. `python -m ml.pipeline approval-form MODEL VERSION form.json` writes an empty form.
2. Each reviewer answers one question and names the evidence: origin, licence, leakage, evaluation, each disease, calibration, errors, and fit
   with the service.
3. The approver writes `APPROVE` and a statement.
4. `python -m ml.pipeline decide RUN form.json` asks for the model name and version on the keyboard.

Approval is refused if a review is missing, a limit is not `PASS`, the service cannot load the model, the class list changed, or the form belongs
to another file.

## Honest limits

- **A local file cannot prove who is typing.** Someone with access to this computer could write a false name. Real proof needs a login, which
  belongs to Member 2's system.
- The history shows changes in the middle. It cannot show that the last lines were cut off, or that everything was written again. A copy in a
  protected place would solve this.
- The program cannot judge whether a review was done well.
