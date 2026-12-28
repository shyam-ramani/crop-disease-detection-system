"""Describe a remote dataset: every photo with its checksum, label, group and part. Photos are not copied and labels are never changed.

The record uses the same places and file names as ml.pipeline.datasets, so status, history and the human review work the same way.
"""

import re

from ml.cloud.connectors import check_source
from ml.pipeline import datasets
from ml.pipeline.common import CROPS, PipelineError, check_keys, now, sha256_data
from ml.pipeline.provenance import licence_status

FIELDS = ["photo_id", "path", "sha256", "size", "label", "crop", "source_id", "group_id", "part", "augmented"]
PARTS = {"training": {"train", "val", "dev_test"},
         "evaluation": {"familiar_test", "unseen_test", "unknown_test", "other_crop_test", "non_leaf_test"}}


def _source(s: dict) -> dict:
    check_keys(s, {"source_id", "licence_statements", "synthetic"}, {"origin", "collection"}, "photo source")
    for statement in s["licence_statements"]:
        check_keys(statement, {"where", "licence"}, {"url", "read_on"}, "licence statement")
    if s["synthetic"] not in (True, False, "unknown"):
        raise PipelineError("invalid_config", "synthetic must be true, false or \"unknown\".")
    origin = check_keys(s.get("origin") or {}, set(), {"title", "authors", "url", "note"}, "origin")
    collection = check_keys(s.get("collection") or {}, set(), set(datasets.COLLECTION_FIELDS), "collection")
    return {**s, "origin": {k: origin.get(k) or "unknown" for k in ("title", "authors", "url", "note")},
            "collection": {k: collection.get(k) or "unknown" for k in datasets.COLLECTION_FIELDS},
            "licence_status": licence_status(s["licence_statements"], s["synthetic"])}


def register(storage, declaration: dict, photos: list) -> dict:
    """Save the record of one dataset version. It is never replaced; changed data needs a new version."""
    check_keys(declaration, {"dataset_id", "version", "name", "purpose", "submitted_by", "connection", "classes", "sources"},
               {"allow_synthetic_with_real", "locked_plan", "note"}, "dataset declaration")
    d, place = declaration, datasets.key(declaration["dataset_id"], declaration["version"])
    if d["purpose"] not in PARTS or not str(d["submitted_by"]).strip():
        raise PipelineError("invalid_config", f"purpose must be one of {sorted(PARTS)}, and submitted_by must name a person.")
    if len(set(d["classes"])) != len(d["classes"]) or not all(re.fullmatch(rf"({'|'.join(CROPS)})/[a-z0-9_]+", c) for c in d["classes"]) or not d["classes"]:
        raise PipelineError("invalid_config", "classes must be different names such as 'cotton/healthy'.")
    if storage.exists(f"{place}/record.json"):
        raise PipelineError("already_exists", f"{place} is registered. Use a new version for changed data.")
    check_source(d["connection"])
    sources = [_source(s) for s in d["sources"]]
    known, seen = {s["source_id"] for s in sources}, set()
    for p in photos:
        problem = (sorted(set(FIELDS) ^ set(p)) or (not re.fullmatch(r"[0-9a-f]{64}", str(p["sha256"])) and "sha256") or (not p["path"] and "path")
                   or (p["part"] not in PARTS[d["purpose"]] and "part") or (p["source_id"] not in known and "source_id") or (p["photo_id"] in seen and "photo_id")
                   or (not p["group_id"] and "group_id") or (str(p["augmented"]) not in ("0", "1") and "augmented"))
        if problem:
            raise PipelineError("invalid_manifest", f"Photo '{p.get('photo_id')}': wrong or repeated value in {problem}.")
        seen.add(p["photo_id"])
    if not photos:
        raise PipelineError("invalid_manifest", "The photo list is empty.")
    digest = datasets.write_csv(storage, f"{place}/files.csv", FIELDS, photos)
    record = {"record_version": 2, **{k: d[k] for k in ("dataset_id", "version", "name", "purpose", "connection", "classes")}, "submitted_by": d["submitted_by"].strip(),
              "created_at": now(), "note": d.get("note", ""), "locked_plan": d.get("locked_plan"), "allow_synthetic_with_real": d.get("allow_synthetic_with_real") is True,
              "listed_files": len(photos), "files_csv_sha256": digest, "sources": sources, "commercial_use": "NOT_APPROVED",
              "content_sha256": sha256_data(sorted((p["sha256"], p["label"], p["part"], p["source_id"], p["group_id"]) for p in photos))}
    storage.put_json(f"{place}/record.json", record)
    storage.append_event(f"{place}/events.jsonl", {"status": "REGISTERED", "by": record["submitted_by"]})
    return record


def remote_name(sha: str) -> str:
    """Name of a photo in remote storage. It shows no original file name, and a changed photo gets another name."""
    return f"{sha[:2]}/{sha}"


def _statements(text: str) -> list:
    """'CC BY 4.0 (record), CC BY-NC (article)' holds two statements that disagree."""
    return [{"licence": m[1].strip(), "where": m[2] or "dataset page"} for m in re.finditer(r"([^(),]+)(?:\(([^)]*)\))?,?\s*", text) if m[1].strip()]


def register_x3(storage, version: str, fold: str, submitted_by: str, connection: dict) -> dict:
    """The locked X3 training list. Refused until the project lead has approved the X3 plan."""
    from ml.experiments.v3_shared_x3 import manifests
    from ml.pipeline.common import ROOT, read_json
    from ml.v3_candidate import data_sources as ds
    try:
        parts = manifests.training_rows(fold)
    except manifests.Refused as exc:
        raise PipelineError("plan_not_approved", f"X3: {exc}.") from None
    places = {r["image_id"]: r["original_path"] for r in ds.rows("ml/v3_candidate/data/dataset_manifest.csv")}
    here = connection["provider"] == "project"
    photos = [{"photo_id": r["image_id"], "path": places[r["image_id"]] if here else remote_name(r["sha256"]), "sha256": r["sha256"], "size": "",
               "label": f"{r['crop']}/{r['label']}", "crop": r["crop"], "source_id": r["source"], "group_id": r["source_group"], "part": part, "augmented": "0"}
              for part, rows in zip(("train", "val", "dev_test"), parts) for r in rows]
    sources = [{"source_id": s, "synthetic": False, "licence_statements": _statements(ds.SOURCES[s][1]),
                "origin": {"title": s, "url": f"https://doi.org/{ds.SOURCES[s][0]}"}, "collection": {"geography": ds.SOURCES[s][3]}}
               for s in sorted({p["source_id"] for p in photos})]
    classes = [c["class_id"] for c in read_json(ROOT / "ml/experiments/v3_shared_x3/data/class_map.json")["classes"]]
    return register(storage, {"dataset_id": f"x3-{fold.lower()}", "version": version, "name": f"X3 training list, {fold}", "purpose": "training", "submitted_by": submitted_by,
                              "connection": connection, "classes": classes, "sources": sources, "locked_plan": "v3_shared_x3"}, photos)
