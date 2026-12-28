"""Where a job can run and where results can be kept. Five parts are separate: providing a machine, photo storage, training, tracking, model storage.

An adapter only writes a plan for a person: the request or the commands, the limits and a cost estimate. There is no code here that rents,
starts, stops or deletes a machine.
"""

import gzip
import hashlib
import io
import json
import re
import tarfile
from abc import ABC, abstractmethod
from pathlib import Path

from ml.cloud.connectors import check_source, s3_client, s3_problem
from ml.pipeline.common import ROOT, PipelineError, sha256_file

# Everything that a training computer needs. No photos, no models, no .env files, no records.
BUNDLE = ("ml/cloud/*.py", "ml/pipeline/*.py", "ml/training/*.py", "ml/v3_candidate/*.py", "ml/datasets/audit/image_analyzer.py", "ml/experiments/e1/transforms.py",
          "ml/requirements.txt", "ml/requirements-cloud.txt")
IMAGE = "python:3.12-bookworm"  # the packages need Python 3.12; torch brings its own CUDA files, the machine only needs the NVIDIA driver
SECRETS = {"huggingface": ["HF_TOKEN"], "s3": ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"]}


def bundle(target) -> dict:
    """Pack the program. The same files always give the same bundle."""
    target, files = Path(target), sorted({p for pattern in BUNDLE for p in ROOT.glob(pattern)})
    if target.exists():
        raise PipelineError("already_exists", "The bundle file exists.")
    with open(target, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as packed, tarfile.open(fileobj=packed, mode="w") as tar:
            for path in files:
                data = path.read_bytes().replace(b"\r\n", b"\n")
                info = tarfile.TarInfo(path.relative_to(ROOT).as_posix())
                info.size, info.mode = len(data), 0o644
                tar.addfile(info, io.BytesIO(data))
    return {"file": target.name, "sha256": sha256_file(target), "files": len(files)}


def script(job: dict, packed: dict) -> str:
    """Commands for a Linux machine with an NVIDIA card. The outer time limit works even if the program hangs."""
    minutes = int(job["permit"]["max_hours"] * 60)
    return f"""#!/usr/bin/env bash
# Run in the folder that holds {packed['file']} and job/. Run it again to continue a stopped job.
# Set secrets only in the machine's environment, never in this file: {', '.join(SECRETS.get(job['connection']['provider'], [])) or 'none needed'}
set -euo pipefail
python3.12 --version && nvidia-smi --query-gpu=name,memory.total --format=csv
export SMART_CROP_ML_STORAGE="${{SMART_CROP_ML_STORAGE:-$PWD/storage}}"
echo "{packed['sha256']}  {packed['file']}" | sha256sum -c -
mkdir -p code "$SMART_CROP_ML_STORAGE"
[ -d venv ] || python3.12 -m venv venv
source venv/bin/activate
tar -xzf {packed['file']} -C code
python -m pip install --quiet -r code/ml/requirements-cloud.txt
cd code
python -m ml.cloud fetch-weights {job['recipe']['architecture']}
timeout --signal=INT --kill-after=120 {minutes + 15}m python -m ml.cloud run-job ../job
echo "Finished. Copy job/out back, then stop AND delete the machine and its disk, because both cost money."
"""


class Infrastructure(ABC):
    name = ""

    @abstractmethod
    def plan(self, job: dict, packed: dict, **choices) -> dict:
        """What a person would have to order and run. Changes nothing anywhere."""

    def start(self, *_, **__):
        raise PipelineError("not_enabled", "This module does not start machines. A person starts the plan by hand after approving the cost.")


def estimate(job: dict, price_per_hour: float) -> dict:
    """The upper limit, if the machine is deleted when the permitted time is over."""
    if type(price_per_hour) not in (int, float) or price_per_hour <= 0:
        raise PipelineError("invalid_config", "Give today's price per hour from the provider's price page.")
    most = round(price_per_hour * (job["permit"]["max_hours"] + 0.5), 2)  # half an hour for installing and copying
    if most > job["permit"]["max_cost"]:
        raise PipelineError("cost_limit", f"Up to {most} is possible, but the permit allows {job['permit']['max_cost']} {job['permit']['currency']}.")
    return {"price_per_hour": price_per_hour, "at_most": most, "permitted": job["permit"]["max_cost"], "currency": job["permit"]["currency"],
            "not_included": "storage of a stopped machine, network volumes, tax"}


class RemoteVM(Infrastructure):
    """Any Linux machine with an NVIDIA card and SSH access."""
    name = "remote-vm"

    def plan(self, job, packed, price_per_hour=None, **_):
        return {"provider": self.name, "status": "PLAN_ONLY", "cost": estimate(job, price_per_hour), "image": IMAGE,
                "machine": {"graphics_memory_gb": 8, "cores": 8, "memory_gb": 16, "disk_gb": 40 + job["options"]["cache_gb"]},
                "steps": [f"Copy {packed['file']}, run.sh and the folder job/ to the machine.", "Set the secrets in the environment of the machine.", "Run: bash run.sh",
                          "Copy job/out back to the same job folder on this computer.", "Stop and delete the machine and its disk.", "Run: python -m ml.cloud collect"]}


class RunPod(RemoteVM):
    """The request for RunPod's API v2, POST https://api.runpod.io/v2/pods. Written from its public documentation, never sent or tried."""
    name = "runpod"

    def plan(self, job, packed, price_per_hour=None, gpu="NVIDIA RTX A5000", **_):
        base = super().plan(job, packed, price_per_hour)
        request = {"name": "training-job", "image": IMAGE, "cloud": "SECURE", "args": "sleep infinity", "gpu": {"id": gpu, "count": 1, "minRamPerGpu": 16, "minVcpuCountPerGpu": 8}, "disk": 20,
                   "mounts": {"persistent": {"path": "/workspace", "size": base["machine"]["disk_gb"]}}, "ports": ["22/tcp"], "env": {"SMART_CROP_ML_STORAGE": "/workspace/storage"}}
        return {**base, "request": request, "secrets_to_set_by_hand": SECRETS.get(job["connection"]["provider"], []),
                "check_first": ["the price today", "the form of the field args", "how to log in: this image has no SSH server of its own", "the exact name of the card", "a spending limit on the account", "a stop time for the pod (stopAt)"]}


ADAPTERS = {a.name: a for a in (RemoteVM, RunPod)}


def write_plan(job: dict, folder, provider: str, **choices) -> dict:
    """Put the bundle, run.sh and plan.json next to the job folder."""
    if provider not in ADAPTERS:
        raise PipelineError("unknown_provider", f"provider must be one of {sorted(ADAPTERS)}.")
    if job["permit"]["provider"] != provider:
        raise PipelineError("not_permitted", f"The permit is for '{job['permit']['provider']}', not for '{provider}'.")
    if job["connection"]["provider"] in ("local", "project"):
        raise PipelineError("photos_not_reachable", "The photos are on this computer only. A remote machine needs a dataset that is registered with S3 or Hugging Face.")
    folder = Path(folder)
    packed = bundle(folder / "program.tar.gz")
    plan = {**ADAPTERS[provider]().plan(job, packed, **choices), "bundle": packed, "job_sha256": job["job_sha256"]}
    (folder / "run.sh").write_bytes(script(job, packed).encode())
    (folder / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


class ArtifactStore(ABC):
    """Keeps model files outside this computer. Not used by any other part unless a person calls it."""

    @abstractmethod
    def put(self, path, key: str) -> str: ...

    @abstractmethod
    def get(self, key: str, sha256: str, target) -> None: ...


class S3Artifacts(ArtifactStore):
    def __init__(self, source: dict, client=None) -> None:
        check_source(source)
        self.source, self.client, self.provider = source, client or s3_client(source), "s3"

    def _name(self, key: str) -> dict:
        if not re.fullmatch(r"[\w.-]+(/[\w.-]+)*", key) or ".." in key:
            raise PipelineError("unsafe_path", f"'{key}' is not allowed.")
        return {"Bucket": self.source["bucket"], "Key": f"{self.source['prefix'].strip('/')}/{key}" if self.source.get("prefix") else key}

    def _status(self, status, key):
        code = {401: "access_denied", 403: "access_denied", 404: "not_found", 409: "already_exists", 412: "already_exists"}.get(status, "request_refused")
        raise PipelineError(code, f"s3: '{key}' was refused with status {status}.")

    def put(self, path, key):
        """Never replaces a stored file. The store must support the condition If-None-Match."""
        data = Path(path).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        try:
            self.client.put_object(**self._name(key), Body=data, Metadata={"sha256": digest}, IfNoneMatch="*")
        except PipelineError:
            raise
        except Exception as exc:
            s3_problem(self, exc, key)
        return digest

    def get(self, key, sha256, target):
        try:
            data = self.client.get_object(**self._name(key))["Body"].read()
        except PipelineError:
            raise
        except Exception as exc:
            s3_problem(self, exc, key)
        if hashlib.sha256(data).hexdigest() != sha256:
            raise PipelineError("artifact_changed", f"'{key}' does not match its checksum.")
        with open(target, "xb") as f:
            f.write(data)
