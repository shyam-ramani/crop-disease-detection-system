"""Commands of the cloud training module. See docs/mlops/CLOUD_TRAINING_GUIDE.md.

    ml/.venv/Scripts/python.exe -m ml.cloud <command> --help
"""

import argparse
import json
import sys
from pathlib import Path

from ml.pipeline.common import PipelineError


def fetch_weights(architecture: str) -> dict:
    """Only for a rented machine: the public ImageNet start weights, checked against the checksum in their name."""
    import torch

    from ml.pipeline.training import ARCHITECTURES, imagenet_weights
    torch.hub.load_state_dict_from_url(ARCHITECTURES[architecture][1].url, map_location="cpu", check_hash=True, progress=False)
    path, digest = imagenet_weights(architecture)
    return {"file": path.name, "sha256": digest}


def read_json(path):
    """Also reads UTF-16 and a byte order mark, because Windows PowerShell writes files that way."""
    try:
        return json.loads(Path(path).read_bytes())
    except (OSError, ValueError) as exc:
        raise PipelineError("file_not_readable", f"{path}: {type(exc).__name__}") from None


def show(data: dict, *names) -> dict:
    return {k: data[k] for k in names if k in data}


def run(a):
    if a.command == "fetch-weights":
        return fetch_weights(a.architecture)
    from ml.cloud import jobs
    if a.command == "run-job":
        result = jobs.run(a.folder)
        return show(result, "status", "epochs", "seconds", "dev_test", "model_sha256")
    from ml.cloud import checks, data, place, providers, registry, stream
    from ml.pipeline import datasets, validation
    if a.command == "clean-cache":
        return {"bytes_removed": stream.Cache(place.folder("cache"), 1e6).clean(a.keep_gb)}
    if a.command == "plan-remote":
        job, _ = jobs.load(f"{a.folder}/job")
        return providers.write_plan(job, a.folder, a.provider, price_per_hour=a.price_per_hour)
    s = place.records()
    match a.command:
        case "register":
            return show(data.register(s, read_json(a.declaration), read_json(a.photos)), "dataset_id", "version", "listed_files", "content_sha256")
        case "register-x3":
            return show(data.register_x3(s, a.version, a.fold, a.submitted_by, read_json(a.connection)), "dataset_id", "version", "listed_files", "content_sha256")
        case "validate":
            record, _ = datasets.load(s, a.id, a.version)
            return show(checks.validate(s, a.id, a.version, jobs.reader(record["connection"], a.cache_gb)), "status", "usable_images", "quarantined", "findings")
        case "review-data":
            f = read_json(a.form)
            return validation.review(s, a.id, a.version, f["reviewer_id"], f["accepted"], f["reason"], a.confirm)
        case "create":
            return show(registry.create(s, read_json(a.request)), "model_id", "version", "record_sha256")
        case "confirm-data":
            return registry.confirm_data(s, a.id, a.version)
        case "permit-form":
            return registry.permit_form(s, a.id, a.version)
        case "permit":
            return registry.permit(s, a.id, a.version, read_json(a.form), a.confirm)
        case "prepare-job":
            return show(jobs.prepare(s, a.id, a.version, f"{a.folder}/job", read_json(a.options) if a.options else None, a.continue_from), "candidate", "permit", "job_sha256")
        case "collect":
            return jobs.collect(s, a.id, a.version, a.folder)
        case "failed":
            return jobs.failed(s, a.id, a.version, a.reason)
        case "evaluate":
            return show(jobs.measure(s, a.id, a.version, {"id": a.test_id, "version": a.test_version}, {"cache_gb": a.cache_gb}), "passed", "summary", "gates")
        case "approval-form":
            return registry.approval_form(s, a.id, a.version)
        case "decide":
            return registry.decide(s, read_json(a.form), a.confirm)
        case "reject":
            return registry.reject(s, a.id, a.version, a.person, a.reason)
        case "record-deployment":
            return registry.record_deployment(s, a.id, a.version, a.person, a.reference, a.confirm)
        case "record-rollback":
            return registry.record_rollback(s, a.id, a.version, a.person, a.reason, a.confirm)
        case "list":
            return registry.overview(s)
        case "history":
            return registry.history(s, a.id, a.version)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m ml.cloud", description="Train candidates with photos from remote storage. Nothing here rents a machine or deploys a model.")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, text, *places, **options):
        c = sub.add_parser(name, help=text, description=text)
        for x in places:
            c.add_argument(x)
        for k, v in options.items():
            c.add_argument("--" + k.replace("_", "-"), **v)
    need, gb = {"required": True}, {"type": float, "default": 0, "help": "size of the photo cache; 0 = no cache"}
    who = ("id", "version")
    add("register", "Save the record of a remote dataset", "declaration", "photos")
    add("register-x3", "Save the locked X3 training list (refused until its plan is approved)", "version", fold={"default": "full", "choices": ["full", "D1", "D2"]},
        submitted_by=need, connection={**need, "help": "JSON file with the photo source"})
    add("validate", "Check every photo of a dataset", *who, cache_gb=gb)
    add("review-data", "Accept the open points of a dataset as a data reviewer", *who, form=need, confirm=need)
    add("create", "Create a candidate from a request file", "request")
    add("confirm-data", "Set DATA_VALIDATED", *who)
    add("permit-form", "Show an empty training permit", *who)
    add("permit", "Save a person's permit to train", *who, form=need, confirm=need)
    add("prepare-job", "Write <folder>/job and set TRAINING", *who, folder=need, options={"help": "JSON file with threads, cache_gb, device, mlflow, restarts"},
        continue_from={"help": "folder of a stopped job"})
    add("plan-remote", "Write program.tar.gz, run.sh and plan.json next to <folder>/job", "folder", provider={**need, "choices": ["remote-vm", "runpod"]},
        price_per_hour={**need, "type": float})
    add("fetch-weights", "On the training machine: get the public ImageNet start weights", "architecture")
    add("run-job", "Train on this computer, or continue", "folder")
    add("collect", "Take the result of a finished job into the records", *who, folder={**need, "help": "the job folder"})
    add("failed", "Set TRAINING_FAILED", *who, reason=need)
    add("evaluate", "Measure once against V1", *who, "test_id", "test_version", cache_gb=gb)
    add("approval-form", "Show an empty approval form", *who)
    add("decide", "Save a person's decision", form=need, confirm=need)
    add("reject", "Reject a candidate", *who, person=need, reason=need)
    add("record-deployment", "Write down a deployment that a person made", *who, person=need, reference=need, confirm=need)
    add("record-rollback", "Write down a rollback that a person made", *who, person=need, reason=need, confirm=need)
    add("list", "Show all candidates")
    add("history", "Show the history of a candidate", *who)
    add("clean-cache", "Make the photo cache smaller", keep_gb={"type": float, "default": 0})
    return p


def main(argv=None) -> int:
    try:
        print(json.dumps(run(parser().parse_args(argv)), indent=1, ensure_ascii=False))
        return 0
    except PipelineError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
