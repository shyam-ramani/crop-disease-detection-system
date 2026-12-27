"""Register a dataset: describe it, list every file with its checksum, and never copy, change or open a file as a program.

The originals stay where they are. A record belongs to one ID and version and is never replaced.
"""

import csv
import io
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ml.pipeline.common import (
    CROPS, PipelineError, check_keys, check_name, full_path, is_link, now, sha256_data, sha256_file, show_path,
)
from ml.pipeline.provenance import licence_status

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
GROUP_COLUMNS = ("farm_id", "field_id", "plant_id", "session_id", "original_image_group")
CONTEXT_COLUMNS = ("device", "background")
COLLECTION_FIELDS = ("collected_on", "geography", "devices", "environment", "growth_stage", "label_method", "permitted_use")
STATUSES = ("REGISTERED", "VALIDATING", "VALIDATED", "REJECTED", "REQUIRES_REVIEW")
FILE_FIELDS = ["file_id", "source_id", "path", "label", "size", "sha256", "problem", *GROUP_COLUMNS, *CONTEXT_COLUMNS]

# Engineering defaults: they protect the computer. They say nothing about image quality.
DEFAULT_LIMITS = {"max_files": 100_000, "max_file_mb": 50, "max_pixels": 60_000_000, "max_depth": 8, "workers": 4}


def limits(given: dict = None) -> dict:
    given = check_keys(given or {}, set(), set(DEFAULT_LIMITS), "limits")
    merged = {**DEFAULT_LIMITS, **given}
    if any(isinstance(v, bool) or not isinstance(v, int) or v < (0 if k == "workers" else 1) for k, v in merged.items()):
        raise PipelineError("invalid_config", "Every limit must be a positive whole number (workers may be 0).")
    return merged


def key(dataset_id: str, version: str) -> str:
    return f"datasets/{check_name(dataset_id, 'dataset_id')}/{check_name(version, 'version')}"


def _source(source: dict, base: Path) -> dict:
    check_keys(source, {"source_id", "path"}, {"manifest", "class_map", "origin", "licence_statements", "collection", "synthetic",
                                               "image_references_permitted"}, "source")
    check_name(source["source_id"], "source_id")
    root = Path(source["path"])
    root = Path(os.path.abspath(root if root.is_absolute() else base / root))
    if not root.is_dir() or is_link(root):
        raise PipelineError("source_not_found", f"Source '{source['source_id']}': the folder does not exist or is a link.")
    collection = check_keys(source.get("collection") or {}, set(), set(COLLECTION_FIELDS), "collection")
    origin = check_keys(source.get("origin") or {}, set(), {"title", "authors", "url", "note"}, "origin")
    statements = source.get("licence_statements") or []
    for statement in statements:
        check_keys(statement, {"where", "licence"}, {"url", "read_on"}, "licence statement")
    synthetic = source.get("synthetic", "unknown")
    if synthetic not in (True, False, "unknown"):
        raise PipelineError("invalid_config", "synthetic must be true, false or \"unknown\".")
    return {"source_id": source["source_id"], "storage_reference": show_path(root), "manifest": source.get("manifest"),
            "class_map": source.get("class_map") or {}, "origin": {k: origin.get(k) or "unknown" for k in ("title", "authors", "url", "note")},
            "collection": {k: collection.get(k) or "unknown" for k in COLLECTION_FIELDS}, "licence_statements": statements,
            "licence_status": licence_status(statements, synthetic), "synthetic": synthetic,
            "image_references_permitted": source.get("image_references_permitted") is True}


def walk(root: Path, limit: dict):
    """Every file below root as (relative path, problem). Links are reported and never followed."""
    waiting, seen = [(root, 0)], 0
    while waiting:
        folder, depth = waiting.pop()
        with os.scandir(folder) as entries:
            entries = sorted(entries, key=lambda e: e.name)
        if not entries:
            yield folder.relative_to(root).as_posix() + "/", "empty_folder"
        for entry in entries:
            relative = Path(entry.path).relative_to(root).as_posix()
            seen += 1
            if seen > limit["max_files"]:
                raise PipelineError("too_many_files", f"More than {limit['max_files']} files and folders.")
            if is_link(entry.path):
                yield relative, "link"
            elif entry.is_dir(follow_symlinks=False):
                if depth + 1 > limit["max_depth"]:
                    yield relative + "/", "too_deep"
                else:
                    waiting.append((Path(entry.path), depth + 1))
            elif not entry.is_file(follow_symlinks=False):
                yield relative, "not_a_regular_file"
            elif os.path.splitext(entry.name)[1].lower() not in IMAGE_EXTENSIONS:
                yield relative, "unsupported_file_type"
            else:
                yield relative, ""


def _inside(root: Path, relative: str) -> bool:
    """A path from a list may not leave the source folder, also not through a link on the way."""
    path = Path(relative)
    if not relative or path.is_absolute() or path.drive or ".." in path.parts or ":" in relative or "\0" in relative:
        return False
    steps = [root.joinpath(*path.parts[:i]) for i in range(1, len(path.parts) + 1)]
    return not any(is_link(s) for s in steps) and Path(os.path.realpath(root / path)).is_relative_to(os.path.realpath(root))


def _rows(source: dict, limit: dict):
    root = full_path(source["storage_reference"])
    if source["manifest"] is None:  # one folder for each class
        for relative, problem in walk(root, limit):
            yield {"path": relative, "label": relative.split("/")[0] if "/" in relative else "", "problem": problem}
        return
    if not _inside(root, source["manifest"]):
        raise PipelineError("unsafe_path", "The image list must lie inside its source folder.")
    with open(root / source["manifest"], encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"path", "label"} <= set(reader.fieldnames or []):
            raise PipelineError("invalid_manifest", "The image list needs the columns 'path' and 'label'.")
        for number, row in enumerate(reader, 1):
            if number > limit["max_files"]:
                raise PipelineError("too_many_files", f"More than {limit['max_files']} rows.")
            relative = (row["path"] or "").strip().replace("\\", "/")
            problem = ""
            if not _inside(root, relative):
                problem = "unsafe_path"
            elif not (root / relative).is_file():
                problem = "missing_file"
            elif os.path.splitext(relative)[1].lower() not in IMAGE_EXTENSIONS:
                problem = "unsupported_file_type"
            yield {"path": relative, "label": (row["label"] or "").strip(), "problem": problem,
                   **{c: (row.get(c) or "").strip() for c in (*GROUP_COLUMNS, *CONTEXT_COLUMNS)}}


def _measure(item: tuple) -> dict:
    root, row, max_bytes = item
    if not row["problem"]:
        path = root / row["path"]
        try:
            row["size"] = os.path.getsize(path)
            if row["size"] == 0:
                row["problem"] = "empty_file"
            elif row["size"] > max_bytes:
                row["problem"] = "file_too_large"
            else:
                row["sha256"] = sha256_file(path)
        except OSError:
            row["problem"] = "unreadable_file"
    return row


def write_csv(storage, name: str, fields: list, rows) -> str:
    text = io.StringIO()
    writer = csv.DictWriter(text, fields, lineterminator="\n", restval="")
    writer.writeheader()
    writer.writerows(rows)
    return storage.put_text(name, text.getvalue())


def read_csv(storage, name: str) -> list:
    with open(storage.local_path(name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def register(storage, declaration: dict, base=".", limit: dict = None) -> dict:
    """Create the record of one dataset version from its declaration."""
    check_keys(declaration, {"dataset_id", "version", "name", "crop", "submitted_by", "sources"},
               {"expected_classes", "allow_synthetic_with_real", "note"}, "dataset declaration")
    limit = limits(limit)
    place = key(declaration["dataset_id"], declaration["version"])
    if declaration["crop"] not in CROPS:
        raise PipelineError("unknown_crop", f"crop must be one of {list(CROPS)}.")
    if not isinstance(declaration["submitted_by"], str) or not declaration["submitted_by"].strip():
        raise PipelineError("invalid_config", "submitted_by must name the person who submits the dataset.")
    if not isinstance(declaration["sources"], list) or not declaration["sources"]:
        raise PipelineError("invalid_config", "At least one source is needed.")
    if storage.exists(f"{place}/record.json"):
        raise PipelineError("already_exists", f"{place} is registered. Use a new version for changed data.")
    sources = [_source(s, Path(base)) for s in declaration["sources"]]
    if len({s["source_id"] for s in sources}) != len(sources):
        raise PipelineError("invalid_config", "Every source_id must be different.")

    files = []
    for source in sources:
        root = full_path(source["storage_reference"])
        rows = [(root, row, limit["max_file_mb"] * 1_000_000) for row in _rows(source, limit)]
        with ThreadPoolExecutor(max(1, limit["workers"])) as pool:
            files += [{**row, "source_id": source["source_id"]} for row in pool.map(_measure, rows)]
    if len(files) > limit["max_files"]:
        raise PipelineError("too_many_files", f"More than {limit['max_files']} files.")
    for number, row in enumerate(files, 1):
        row["file_id"] = f"f{number:06d}"

    files_sha = write_csv(storage, f"{place}/files.csv", FILE_FIELDS, files)
    record = {"record_version": 1, "dataset_id": declaration["dataset_id"], "version": declaration["version"], "name": declaration["name"],
              "crop": declaration["crop"], "submitted_by": declaration["submitted_by"].strip(), "created_at": now(),
              "note": declaration.get("note", ""), "expected_classes": declaration.get("expected_classes"),
              "allow_synthetic_with_real": declaration.get("allow_synthetic_with_real") is True, "class_labels": sorted({f["label"] for f in files if f["label"]}),
              "image_count": sum(bool(f.get("sha256")) for f in files), "listed_files": len(files), "files_csv_sha256": files_sha,
              "content_sha256": sha256_data(sorted((f["source_id"], f["path"], f["label"], f.get("sha256", "")) for f in files)),
              "limits": limit, "sources": sources, "commercial_use": "NOT_APPROVED"}
    storage.put_json(f"{place}/record.json", record)
    storage.append_event(f"{place}/events.jsonl", {"status": "REGISTERED", "by": record["submitted_by"]})
    return record


def load(storage, dataset_id: str, version: str) -> tuple:
    """The record and its file list. A list that no longer matches the record is refused."""
    place = key(dataset_id, version)
    record = storage.get_json(f"{place}/record.json")
    if sha256_file(storage.local_path(f"{place}/files.csv")) != record["files_csv_sha256"]:
        raise PipelineError("damaged_record", f"{place}/files.csv was changed after registration.")
    return record, read_csv(storage, f"{place}/files.csv")


def status(storage, dataset_id: str, version: str) -> dict:
    events = storage.events(f"{key(dataset_id, version)}/events.jsonl")
    if not events:
        raise PipelineError("not_found", "This dataset version is not registered.")
    return events[-1]


def set_status(storage, dataset_id: str, version: str, value: str, **details) -> dict:
    assert value in STATUSES
    return storage.append_event(f"{key(dataset_id, version)}/events.jsonl", {"status": value, **details})


def source_roots(record: dict) -> dict:
    return {s["source_id"]: full_path(s["storage_reference"]) for s in record["sources"]}


def verify_files(storage, dataset_id: str, version: str, wanted: set = None) -> list:
    """Paths whose content changed since registration. `wanted` limits the check to some file IDs."""
    record, files = load(storage, dataset_id, version)
    roots = source_roots(record)

    def changed(row):
        path = roots[row["source_id"]] / row["path"]
        try:
            return is_link(path) or sha256_file(path) != row["sha256"]
        except OSError:
            return True
    rows = [r for r in files if r["sha256"] and (wanted is None or r["file_id"] in wanted)]
    with ThreadPoolExecutor(max(1, record["limits"]["workers"])) as pool:
        return [f"{r['source_id']}/{r['path']}" for r, bad in zip(rows, pool.map(changed, rows)) if bad]
