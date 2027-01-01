# V3 research candidate

**Research only. The service does not load this model.** Results and limits: [final report](../../docs/model-v3/FINAL_V3_TRAINING_REPORT.md).

Run from the project root with `ml/.venv/Scripts/python.exe -m ml.v3_candidate.<name>`:

| Order | Name | What it does |
| ---: | --- | --- |
| 1 | `fetch_non_leaf` | Fetches the listed Wikimedia photos again, slowly |
| 2 | `scan cotton`, `scan groundnut`, `scan new`, `scan other` | Decodes and measures every photo, makes one small copy |
| 3 | `build_manifest` | Finds duplicates, makes the splits, the manifest and the review queue |
| 4 | `train X1 X2 X0` | Trains. A finished checkpoint is never overwritten |
| 5 | `prepare_tests`, then `evaluate` | Compares V1 and V3 on the same photos |
| 6 | `register` | Writes `candidate_registry.json`, always `REVIEW_REQUIRED` |

Tests: `ml/.venv/Scripts/python.exe -m pytest ml/v3_candidate/tests`

- `configs/plan.json` was written before the first result. Write a new plan and use a new outside test for the next experiment.
- Photos must go through `prepare_tests.v3_input`. Another way of resizing makes the model clearly worse.
- `data/cache/` and `checkpoints/` are not in Git. The raw photos are in `ml/datasets/raw/`, also not in Git.
- `remote_zip.py` reads single files from a ZIP on a website, without downloading all of it.
