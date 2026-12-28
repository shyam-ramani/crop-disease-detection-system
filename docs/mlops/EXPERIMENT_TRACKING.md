# Records of a training

For people who train or compare models. Code: `ml/cloud/tracking.py`, `engine.py`.

## Always: a log file

Each job writes `out/log.jsonl`, also without MLflow. After a finished run there is also `out/result.json`. Together with the candidate record they hold:

| What | Where |
|---|---|
| network, settings, seed, plan and its checksum | candidate record, start of the log |
| dataset version, checksum of data and photo list | candidate record, start of the log |
| Git commit, unsaved changes in `ml/`, checksum of `ml/pipeline` | candidate record |
| start, end, duration, graphics card, library versions | result |
| loss, accuracy, macro F1 and average recall | each epoch |
| photos per second, waiting time for photos, graphics memory, free disk space | each epoch |
| checksum of the model file and of its weights | result, history |
| restarts, connection problems, reason for a stop | log |

The checksum of the code covers `ml/pipeline`, not `ml/cloud`. For `ml/cloud`, the Git commit counts, so commit the code before a real training.

## If wanted: MLflow

Set `"mlflow": true` in the job options. Install `ml/requirements-cloud.txt` first.

| Setting | Effect |
|---|---|
| nothing | a local database, `mlflow/mlflow.db` in the storage folder |
| `MLFLOW_TRACKING_URI` | a server of your choice |

To look at local runs: `mlflow ui --backend-store-uri sqlite:///D:/SmartCropHealth_MLOps/mlflow/mlflow.db`

- MLflow gets settings, checksums and results. It gets no photos, photo names, names of people or model files.
- The reports that MLflow sends to its makers are switched off.
- If MLflow cannot be reached at the start, the job stops with a clear message. If it fails later, the training goes on and the log notes it.
- A continued job stays the same MLflow run.
- On a rented machine the local database stays there and is lost with it. Use a server, or rely on `log.jsonl`, which is copied back with `job/out`.

A remote server gets everything listed above. Decide who may read it first.

Tested with MLflow 3.19.0 and a local database, including a stopped and continued run. A remote server was not tested. The tests used the smaller package set `mlflow-skinny`, so the complete `ml/requirements-cloud.txt` has not been installed yet, and neither has the `mlflow ui` command been tried.

## Known limits

- The log has no processor load and no use of main memory.
- Results of the evaluation are in the candidate's records, not in MLflow.
