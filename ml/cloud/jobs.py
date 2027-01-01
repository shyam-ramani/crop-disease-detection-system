"""The way of a training: prepare a job folder, run it on this or another computer, collect the result, measure it.

The computer that trains needs only the program bundle and the job folder. It gets no approver list, no history and no test photos.
"""

import json
import os
import shutil
from pathlib import Path

from ml.cloud import engine, evaluate, place, registry, stream, tracking
from ml.cloud.connectors import connect
from ml.pipeline import datasets
from ml.pipeline.common import PipelineError, check_keys, now, read_json, sha256_data, sha256_file

PHOTO_FIELDS = ["photo_id", "path", "sha256", "label", "source_id", "part"]
OPTIONS = {"threads": 4, "cache_gb": 0, "device": "auto", "mlflow": False, "restarts": 2, "min_free_gb": place.MIN_FREE_GB}


def reader(connection: dict, cache_gb: float = 0) -> stream.Reader:
    return stream.Reader(connect(connection), stream.Cache(place.folder("cache"), cache_gb) if cache_gb else None)


def prepare(storage, candidate_id: str, version: str, folder, options: dict = None, continue_from=None) -> dict:
    """Write the job folder and set TRAINING. Needs an unused permit. Nothing is started and nothing is sent.

    `continue_from` is the folder of a stopped job of the same candidate; its last saved epoch is copied.
    """
    options = {**OPTIONS, **check_keys(options or {}, set(), set(OPTIONS), "job options")}
    c, folder = registry.candidate(storage, candidate_id, version), Path(folder)
    allowed = registry.last_permit(storage, candidate_id, version)
    _, rows = registry.usable_photos(storage, c["dataset"])
    if folder.exists() and any(folder.iterdir()):
        raise PipelineError("already_exists", "The job folder must be new or empty.")
    if continue_from:
        if load(continue_from)[0]["candidate_sha256"] != c["record_sha256"]:
            raise PipelineError("wrong_job", "The stopped job belongs to another candidate.")
        (folder / "out").mkdir(parents=True)
        shutil.copyfile(Path(continue_from) / "out" / "last.pt", folder / "out" / "last.pt")
    folder.mkdir(parents=True, exist_ok=True)
    photos = [{k: r[k] for k in PHOTO_FIELDS} for r in rows]
    with open(folder / "photos.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(photos, f, ensure_ascii=False, indent=0)
    job = {"job_version": 1, "candidate": f"{candidate_id} {version}", "candidate_sha256": c["record_sha256"], "prepared_at": now(),
           "permit": {k: allowed[k] for k in ("provider", "max_hours", "max_cost", "currency", "record_sha256")},
           "connection": c["dataset"]["connection"], "dataset_sha256": c["dataset"]["content_sha256"], "photos_sha256": sha256_file(folder / "photos.json"),
           "classes": c["classes"], "recipe": c["recipe"], "plan": c["plan"], "git_commit": c["code"]["git_commit"], "options": options}
    job["job_sha256"] = sha256_data(job)
    (folder / "job.json").write_text(json.dumps(job, indent=1), encoding="utf-8")
    registry.move(storage, candidate_id, version, "TRAINING", permit_sha256=allowed["record_sha256"], job_sha256=job["job_sha256"], provider=allowed["provider"])
    return job


def load(folder) -> tuple:
    folder = Path(folder)
    job = read_json(folder / "job.json")
    if sha256_data({k: v for k, v in job.items() if k != "job_sha256"}) != job.get("job_sha256") or sha256_file(folder / "photos.json") != job["photos_sha256"]:
        raise PipelineError("job_changed", "The job folder was changed after it was prepared.")
    return job, json.loads((folder / "photos.json").read_text(encoding="utf-8"))


def run(folder, source: stream.Reader = None) -> dict:
    """Train on this computer. Run it again to continue after a stop. The result is in <job folder>/out."""
    job, photos = load(folder)
    o, out = job["options"], Path(folder) / "out"
    if (out / "result.json").exists():
        raise PipelineError("already_exists", "This job is finished.")
    facts = {k: job[k] for k in ("candidate", "candidate_sha256", "dataset_sha256", "photos_sha256", "job_sha256", "git_commit", "plan", "recipe")}
    tracker = tracking.Tracker(out, job["candidate"], {**facts, "classes": len(job["classes"])}, o["mlflow"])
    try:
        settings = {"device": o["device"], "threads": o["threads"], "restarts": o["restarts"], "min_free_gb": o["min_free_gb"],
                    "max_minutes": job["permit"]["max_hours"] * 60}
        result = engine.train(job["recipe"], settings, source or reader(job["connection"], o["cache_gb"]), photos, job["classes"], out, tracker)
    except BaseException as exc:
        code = getattr(exc, "code", type(exc).__name__)
        tracker.finish("KILLED" if isinstance(exc, KeyboardInterrupt) else "FAILED", {"problem": str(code)})
        raise
    tracker.finish("FINISHED" if result["status"] == "FINISHED" else "KILLED", result)
    if result["status"] == "FINISHED":
        result.update(job_sha256=job["job_sha256"], mlflow_run=tracker.run_id)
        temporary = out / "result.tmp"
        temporary.write_text(json.dumps(result, indent=1), encoding="utf-8")
        os.replace(temporary, out / "result.json")
    return result


def collect(storage, candidate_id: str, version: str, folder) -> dict:
    """Take the model and the result of a finished job into the records. Both must belong to this very job."""
    job, _ = load(folder)
    started = [e for e in registry.history(storage, candidate_id, version) if e["state"] == "TRAINING"]
    if not started or registry.state(storage, candidate_id, version) != "TRAINING" or started[-1]["job_sha256"] != job["job_sha256"]:
        raise PipelineError("wrong_job", "This job is not the one that is running for this candidate.")
    out = Path(folder) / "out"
    if not (out / "result.json").exists():
        raise PipelineError("job_not_finished", "There is no finished result. Continue the job, or mark it as failed.")
    result = read_json(out / "result.json")
    if result["job_sha256"] != job["job_sha256"] or sha256_file(out / "model.pt") != result["model_sha256"]:
        raise PipelineError("artifact_changed", "The model or the result does not belong to this job.")
    place_ = registry.key(candidate_id, version)
    storage.put_file(f"{place_}/model.pt", out / "model.pt")
    storage.put_file(f"{place_}/training.json", out / "result.json")
    storage.put_file(f"{place_}/training_log.jsonl", out / "log.jsonl")
    return registry.move(storage, candidate_id, version, "EVALUATION_PENDING", model_sha256=result["model_sha256"])


def failed(storage, candidate_id: str, version: str, reason: str) -> dict:
    if not str(reason).strip():
        raise PipelineError("reason_missing", "Give the reason.")
    return registry.move(storage, candidate_id, version, "TRAINING_FAILED", reason=reason.strip())


def measure(storage, candidate_id: str, version: str, test_dataset: dict, options: dict = None, read_val=None, read_tests=None) -> dict:
    """Measure once against V1. The result is CANDIDATE_READY or EVALUATION_FAILED, and there is no second try for the same candidate."""
    o = {**OPTIONS, **check_keys(options or {}, set(), set(OPTIONS), "options")}
    c = registry.candidate(storage, candidate_id, version)
    if registry.state(storage, candidate_id, version) != "EVALUATION_PENDING":
        raise PipelineError("invalid_transition", "Only a candidate in the state EVALUATION_PENDING can be measured.")
    record, _ = datasets.load(storage, test_dataset["id"], test_dataset["version"])
    if record["purpose"] != "evaluation":
        raise PipelineError("not_an_evaluation_dataset", "Tests need a dataset with the purpose 'evaluation'.")
    _, learned = registry.usable_photos(storage, c["dataset"])
    _, tests = registry.usable_photos(storage, test_dataset)
    where = registry.key(candidate_id, version)
    sha = read_json(storage.local_path(f"{where}/training.json"))["model_sha256"]
    result = evaluate.run(storage.local_path(f"{where}/model.pt"), sha, c["classes"], learned, read_val or reader(c["dataset"]["connection"], o["cache_gb"]),
                          tests, read_tests or reader(record["connection"], o["cache_gb"]), c["gates"], o["device"], o["threads"])
    result.update(measured_at=now(), model_sha256=sha, test_dataset={**test_dataset, "content_sha256": record["content_sha256"]})
    storage.put_json(f"{where}/evaluation.json", result)
    registry.add_entry(storage, candidate_id, version, {"checkpoint": f"{where}/model.pt", "training": f"{where}/training.json", "evaluation": f"{where}/evaluation.json"})
    registry.move(storage, candidate_id, version, "CANDIDATE_READY" if result["passed"] else "EVALUATION_FAILED",
                  gates={g["id"]: g["status"] for g in result["gates"]})
    return result
