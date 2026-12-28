# v3_shared_x3

Research only. One disease model for cotton and groundnut. **Conditionally approved, conditions open, not trained** ([decisions](../../../docs/mlops/X3_TRAINING_GOVERNANCE.md)). V1, V2 and X0 to X2 are not touched.

| File | Purpose |
|---|---|
| `audit_files.py` | Reads every photo again, picture features, mirrored and turned copies |
| `split.py` | Class map, training list, locked test list, checks. Runs once and never overwrites |
| `review.py` | Blinded label review by two members. Its folders must be outside Git |
| `manifests.py` | The only door to the photo lists. Refuses without approval |
| `configs/plan.json` | The proposed experiments and the rules for the choice |
| `data/` | Lists without file names, class map, figures, hashes |

```
ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files files
ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files features
ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files turned
ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.split
ml/.venv/Scripts/python.exe -m pytest ml/experiments/v3_shared_x3/test_x3.py -p no:cacheprovider -q
```

After both members have put their `answers.csv` into their folders:

```
ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.review results <package folder> <key folder> <report folder>
```

Reports: [docs/ai-audit/model-improvement/v3-shared](../../../docs/ai-audit/model-improvement/v3-shared/).
