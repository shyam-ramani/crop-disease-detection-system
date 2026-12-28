"""Read single photos from where a dataset lives. Each photo is requested alone, so nobody needs the complete dataset on their computer.

local        a folder, for development and tests
project      the photos that are already in this project, also those inside a ZIP file
huggingface  files of a dataset repository at one fixed commit. Photos packed in Parquet or archive files must be unpacked into files first
s3           any S3-compatible store (AWS, Cloudflare R2, MinIO, RunPod). Needs the package boto3

Connectors only read. There is no function here that uploads a photo. Keys and tokens come from the environment and are never saved or shown.
"""

import http.client
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from pathlib import Path

from ml.pipeline.common import PipelineError, check_keys, full_path
from ml.pipeline.datasets import _inside

DEFAULTS = {"timeout_seconds": 30, "attempts": 4, "max_file_mb": 50}


class Temporary(Exception):
    """The request failed in a way that may pass, such as a time-out."""

    def __init__(self, message: str, wait: float = 0) -> None:
        super().__init__(message)
        self.wait = wait


class Connector(ABC):
    provider = ""
    needs: set = set()
    allows: set = set()

    def __init__(self, source: dict, **options) -> None:
        self.source, self.sleep = source, time.sleep
        self.options = {**DEFAULTS, **check_keys(options, set(), set(DEFAULTS), "connector options")}

    @abstractmethod
    def _fetch(self, key: str) -> bytes:
        """One attempt. Raises Temporary if another attempt makes sense."""

    def read(self, key: str) -> bytes:
        for attempt in range(1, self.options["attempts"] + 1):
            try:
                return self._fetch(key)
            except Temporary as exc:
                if attempt == self.options["attempts"]:
                    raise PipelineError("source_unavailable", f"{self.provider}: '{key}' failed {attempt} times. Last reason: {exc}") from None
                self.sleep(max(min(exc.wait, 60), min(30, 2 ** (attempt - 1)) * random.uniform(0.5, 1)))

    def _limit(self, size) -> None:
        if size > self.options["max_file_mb"] * 1_000_000:
            raise PipelineError("file_too_large", f"A file is larger than {self.options['max_file_mb']} MB.")

    def _status(self, status: int, key: str, wait: float = 0):
        if status in (408, 425, 429) or status >= 500:
            raise Temporary(f"status {status}", wait)
        code = {401: "access_denied", 403: "access_denied", 404: "not_found"}.get(status, "request_refused")
        raise PipelineError(code, f"{self.provider}: '{key}' was refused with status {status}.")

    def _drain(self, stream) -> bytes:
        """Read at most the allowed size, and give up after the time limit even if data still drips in."""
        parts, size, end = [], 0, time.monotonic() + 4 * self.options["timeout_seconds"]
        while part := stream.read(1 << 18):
            size += len(part)
            self._limit(size)
            parts.append(part)
            if time.monotonic() > end:
                raise Temporary("the download took too long")
        return b"".join(parts)


class Local(Connector):
    provider, needs = "local", {"folder"}

    def _fetch(self, key):
        root = full_path(self.source["folder"])
        if not _inside(root, key):
            raise PipelineError("unsafe_path", f"'{key}' is outside the source folder.")
        path = root / key
        if not path.is_file():
            raise PipelineError("not_found", f"local: '{key}' does not exist.")
        self._limit(path.stat().st_size)
        return path.read_bytes()


class Project(Connector):
    provider = "project"

    def _fetch(self, key):
        from ml.v3_candidate.data_sources import ROOT, read_bytes
        if not _inside(Path(ROOT), key.split("!")[0]) or not key.startswith("ml/datasets/"):
            raise PipelineError("unsafe_path", f"'{key}' is not a dataset photo of this project.")
        return read_bytes(key)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _safe_address(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _safe_address(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    if parts.username or parts.password:
        raise PipelineError("invalid_config", "An address may not contain a user name or password.")
    if parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost")):
        raise PipelineError("unsafe_address", "Only https addresses are allowed.")
    return url.rstrip("/")


class HuggingFace(Connector):
    provider, needs, allows = "huggingface", {"repository", "revision"}, {"endpoint"}

    def __init__(self, source, **options):
        super().__init__(source, **options)
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", source["repository"]):
            raise PipelineError("invalid_config", "repository must look like 'owner/name'.")
        if not re.fullmatch(r"[0-9a-f]{40}", source["revision"]):
            raise PipelineError("invalid_config", "revision must be a full commit number. A branch such as 'main' can change.")
        self.base = f"{_safe_address(source.get('endpoint', 'https://huggingface.co'))}/datasets/{source['repository']}/resolve/{source['revision']}/"
        self.opener = urllib.request.build_opener(_SafeRedirect)

    def _fetch(self, key):
        if ".." in key.split("/"):
            raise PipelineError("unsafe_path", f"'{key}' is not allowed.")
        request = urllib.request.Request(self.base + urllib.parse.quote(key), headers={"User-Agent": "python-urllib"})
        if os.environ.get("HF_TOKEN"):  # this kind of header is not sent on to the file server that Hugging Face redirects to
            request.add_unredirected_header("Authorization", f"Bearer {os.environ['HF_TOKEN']}")
        try:
            with self.opener.open(request, timeout=self.options["timeout_seconds"]) as answer:
                data = self._drain(answer)
                expected = answer.headers.get("Content-Length")
                if expected and int(expected) != len(data):
                    raise Temporary("the file arrived incomplete")
                return data
        except urllib.error.HTTPError as exc:
            wait = exc.headers.get("Retry-After", "")
            self._status(exc.code, key, float(wait) if wait.isdigit() else 0)
        except (OSError, http.client.HTTPException) as exc:
            raise Temporary(type(exc).__name__) from None


class S3(Connector):
    provider, needs, allows = "s3", {"bucket"}, {"prefix", "endpoint", "region"}

    def __init__(self, source, client=None, **options):
        super().__init__(source, **options)
        self.client = client or s3_client(source, self.options["timeout_seconds"])

    def _fetch(self, key):
        name = f"{self.source['prefix'].strip('/')}/{key}" if self.source.get("prefix") else key
        try:
            answer = self.client.get_object(Bucket=self.source["bucket"], Key=name)
            self._limit(answer.get("ContentLength") or 0)
            return self._drain(answer["Body"])
        except (PipelineError, Temporary):
            raise
        except Exception as exc:
            s3_problem(self, exc, key)


def s3_client(source: dict, timeout: float = 30):
    """Credentials come from boto3's normal places: environment variables, a profile, or the role of the machine."""
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        raise PipelineError("package_missing", "Install ml/requirements-cloud.txt to use S3 storage.") from None
    endpoint = _safe_address(source["endpoint"]) if source.get("endpoint") else None
    return boto3.client("s3", endpoint_url=endpoint, region_name=source.get("region"),
                        config=Config(connect_timeout=timeout, read_timeout=timeout, retries={"total_max_attempts": 1}))


def s3_problem(connector, exc, key):
    status = getattr(exc, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode")
    if status:
        connector._status(status, key)
    if type(exc).__name__ in ("NoCredentialsError", "PartialCredentialsError"):
        raise PipelineError("access_denied", "s3: no complete credentials were found in the environment.") from None
    raise Temporary(type(exc).__name__) from None


_PROVIDERS = {c.provider: c for c in (Local, Project, HuggingFace, S3)}


def add_provider(kind: type) -> None:
    """For a later provider, after the project has approved it."""
    if kind.provider in _PROVIDERS or not kind.provider:
        raise PipelineError("already_exists", f"The provider '{kind.provider}' exists or has no name.")
    _PROVIDERS[kind.provider] = kind


def check_source(source: dict) -> type:
    """Unknown fields are refused, so a password in a source description is noticed and not saved."""
    kind = _PROVIDERS.get(source.get("provider")) if isinstance(source, dict) else None
    if kind is None:
        raise PipelineError("unknown_provider", f"provider must be one of {sorted(_PROVIDERS)}.")
    check_keys(source, {"provider"} | kind.needs, kind.allows, f"{kind.provider} source")
    if source.get("endpoint"):
        _safe_address(source["endpoint"])
    return kind


def connect(source: dict, **options) -> Connector:
    return check_source(source)(source, **options)
