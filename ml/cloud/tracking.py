"""Write down what a run did. A plain log file is always written. MLflow is added if wanted: a local database first, a server later.

MLflow gets settings, checksums and results. It gets no photos, no photo names, no people and no model file, only the checksum of the model.
"""

import json
import logging
import os
from pathlib import Path

from ml.cloud import place
from ml.pipeline.common import PipelineError, now, read_json

log = logging.getLogger(__name__)


def _flat(data: dict, before: str = "") -> dict:
    out = {}
    for k, v in data.items():
        out.update(_flat(v, f"{before}{k}.") if isinstance(v, dict) else {f"{before}{k}": v})
    return out


def _numbers(data: dict) -> dict:
    return {k: float(v) for k, v in _flat(data).items() if type(v) in (int, float)}


class Tracker:
    def __init__(self, folder, run_name: str, facts: dict, mlflow: bool = False, experiment: str = "smart-crop-health") -> None:
        self.folder, self.client, self.run_id = Path(folder), None, None
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "log.jsonl"
        if mlflow:
            self._start(run_name, facts, experiment)
        self.event("started", run=run_name, facts=facts, mlflow_run=self.run_id)

    def _start(self, run_name, facts, experiment):
        os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")  # nothing is reported to the makers of MLflow
        try:
            from mlflow.tracking import MlflowClient
        except ImportError:
            raise PipelineError("package_missing", "Install ml/requirements-cloud.txt to use MLflow.") from None
        address = os.environ.get("MLFLOW_TRACKING_URI") or f"sqlite:///{(place.folder('mlflow') / 'mlflow.db').as_posix()}"
        try:
            self.client, known = MlflowClient(tracking_uri=address), self.folder / "mlflow.json"
            if known.exists():  # a continued run stays one run
                self.run_id = read_json(known)["run_id"]
                self.client.update_run(self.run_id, status="RUNNING")
                return
            found = self.client.get_experiment_by_name(experiment)
            number = found.experiment_id if found else self.client.create_experiment(experiment, artifact_location=None)
            self.run_id = self.client.create_run(number, run_name=run_name).info.run_id
            for k, v in _flat(facts).items():
                self.client.log_param(self.run_id, k, str(v)[:500])
            known.write_text(json.dumps({"run_id": self.run_id}), encoding="utf-8")
        except PipelineError:
            raise
        except Exception as exc:  # the address may hold a password, so neither it nor the message is shown
            raise PipelineError("tracking_unavailable", f"MLflow cannot be used ({type(exc).__name__}). Check MLFLOW_TRACKING_URI.") from None

    def _send(self, work) -> None:
        """A tracking problem during a run is noted, but does not stop the training."""
        if self.client:
            try:
                work(self.client)
            except Exception as exc:
                self.event("mlflow_problem", kind=type(exc).__name__)

    def event(self, name: str, **details) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"time": now(), "event": name, **details}, ensure_ascii=False) + "\n")

    def epoch(self, values: dict) -> None:
        self.event("epoch", **values)
        self._send(lambda c: [c.log_metric(self.run_id, k, v, step=values["epoch"]) for k, v in _numbers(values).items() if k != "epoch"])

    def finish(self, status: str, result: dict) -> None:
        """status: FINISHED, FAILED or KILLED (stopped, can go on)."""
        self.event("ended", status=status, result={k: v for k, v in result.items() if k != "history"})

        def work(c):
            for k, v in _flat({k: v for k, v in result.items() if k != "history"}).items():
                if type(v) in (int, float):
                    c.log_metric(self.run_id, f"final.{k}", float(v))
                else:
                    c.set_tag(self.run_id, k, str(v)[:500])
            c.set_terminated(self.run_id, status)
        self._send(work)
