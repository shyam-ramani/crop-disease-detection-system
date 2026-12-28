"""Check a remote dataset photo by photo. Problem photos go to a quarantine list; nothing is deleted, moved or given another label.

error    the dataset is rejected
review   a named person must decide (ml.pipeline.validation.review)
warning  worth a look, but nothing stops
"""

import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ml.cloud import place
from ml.pipeline import datasets
from ml.pipeline.common import PipelineError, production_classes
from ml.pipeline.provenance import findings as provenance_findings
from ml.pipeline.validation import FEW_IMAGES, inspect_image, near_pairs

MEASURED = ["width", "height", "mode", "format", "dhash", "blur", "flags"]
FIELDS = ["photo_id", "path", "sha256", "label", "crop", "source_id", "group_id", "part", "augmented", "usable", "reason", *MEASURED]


def locked_photos() -> dict:
    """{checksum: (role, picture fingerprint or None)} of the X3 test photos and of the photos that still wait for a decision."""
    from ml.experiments.v3_shared_x3 import manifests
    from ml.v3_candidate import data_sources as ds
    prints = {r["sha256"]: r["dhash"] for part in ("cotton", "groundnut", "new", "other") for r in ds.rows(f"ml/v3_candidate/data/scan_{part}.csv")}
    waiting = [r for r in manifests._rows("left_out_manifest.csv") if r["role"] in ("review_first", "decision_first")]
    return {r["sha256"]: (r["role"], prints.get(r["sha256"]) or None) for r in [*manifests._rows(manifests.TESTS), *waiting]}


def _measure(reader, photo: dict, max_pixels: int, folder: str) -> dict:
    data = reader.read(photo)
    if not data:
        return {"usable": False, "reason": "empty_file"}
    if photo["size"] and int(photo["size"]) != len(data):
        return {"usable": False, "reason": "wrong_size"}
    path = Path(folder) / (photo["photo_id"].replace("/", "_") + Path(photo["path"].split("!")[-1]).suffix)
    path.write_bytes(data)  # the project's image check needs a file
    try:
        out = inspect_image((str(path), photo["sha256"], max_pixels))
    finally:
        path.unlink()
    if not path.suffix:  # names in remote storage have no extension
        out["flags"] = ";".join(f for f in out["flags"].split(";") if f and f != "extension_does_not_match")
    return out


def validate(storage, dataset_id: str, version: str, reader, locked: dict = None, workers: int = 4) -> dict:
    """Run all checks and save a numbered report. Connection problems stop the check; they never count as a result."""
    record, photos = datasets.load(storage, dataset_id, version)
    key, limits = datasets.key(dataset_id, version), datasets.DEFAULT_LIMITS
    if datasets.status(storage, dataset_id, version).get("review"):
        raise PipelineError("already_reviewed", "A person decided on this version. Register a new version to check changed data.")
    locked = locked_photos() if locked is None else locked
    found, rows = defaultdict(list), []

    def note(severity, code, example):
        found[severity, code].append(example)

    def block(row, reason):
        if row["usable"]:
            row.update(usable=False, reason=reason)

    def one(photo):
        try:
            return _measure(reader, photo, limits["max_pixels"], folder)
        except PipelineError as exc:
            if exc.code in ("source_unavailable", "access_denied"):
                raise
            return {"usable": False, "reason": exc.code}
    with tempfile.TemporaryDirectory(dir=place.folder("checks")) as folder, ThreadPoolExecutor(workers) as pool:
        try:
            for photo, m in zip(photos, pool.map(one, photos)):
                row = {**dict.fromkeys(MEASURED, ""), **photo, **m}
                rows.append(row)
                if row["reason"]:
                    note("error" if row["reason"] == "photo_changed" else "review", row["reason"].split(":")[0], row["photo_id"])
                for flag in filter(None, row["flags"].split(";")):
                    note("warning", flag, row["photo_id"])
        except BaseException:
            pool.shutdown(cancel_futures=True)  # do not ask for thousands of photos after the connection is lost
            raise

    # Labels
    for name in record["classes"]:
        crop, disease = name.split("/")
        if disease not in production_classes(crop):
            note("review", "new_class", name)
    for r in rows:
        if r["part"] in ("train", "val", "dev_test", "familiar_test", "unseen_test") and r["label"] not in record["classes"]:
            note("error", "unsupported_label", f"{r['photo_id']}: {r['label']}")
            block(r, "unsupported_label")
        elif r["label"].split("/")[0] != r["crop"] and r["label"] in record["classes"]:
            note("error", "crop_does_not_fit_label", f"{r['photo_id']}: {r['crop']} and {r['label']}")
            block(r, "crop_does_not_fit_label")
        if r["augmented"] == "1" and r["part"] != "train":
            note("error", "augmented_photo_in_test_or_tuning", r["photo_id"])
            block(r, "augmented_photo_in_test_or_tuning")

    # Locked test photos never enter training. An evaluation dataset is made of them, so this check is for training only
    if record["purpose"] == "training":
        for r in rows:
            role = locked.get(r["sha256"], ("",))[0]
            if role:
                waiting = role in ("review_first", "decision_first")
                note("error", "photo_waits_for_a_decision" if waiting else "locked_test_photo", f"{r['photo_id']}: {role}")
                block(r, "photo_waits_for_a_decision" if waiting else "locked_test_photo")
        prints = [(sha, h) for sha, (_, h) in locked.items() if h]
        mine = [r for r in rows if r["usable"]]
        for i, j in near_pairs([r["dhash"] for r in mine] + [h for _, h in prints]):
            if i < len(mine) <= j:
                note("review", "looks_like_locked_test_photo", f"{mine[i]['photo_id']} ~ {prints[j - len(mine)][0][:12]}")
                block(mine[i], "looks_like_locked_test_photo")

    # Copies
    same = defaultdict(list)
    for r in rows:
        same[r["sha256"]].append(r)
    for group in same.values():
        names = " = ".join(f"{r['photo_id']} [{r['label']}, {r['part']}]" for r in group)
        if len({r["label"] for r in group}) > 1:
            note("review", "same_photo_with_different_labels", names)
            for r in group:
                block(r, "same_photo_with_different_labels")
        elif len({r["part"] for r in group}) > 1:
            note("error", "same_photo_in_two_parts", names)
        elif len(group) > 1:
            note("warning", "exact_copy", names)
            for r in group[1:]:
                block(r, "exact_copy")
    usable = [r for r in rows if r["usable"]]
    for i, j in near_pairs([r["dhash"] for r in usable]):
        a, b = usable[i], usable[j]
        names = f"{a['photo_id']} [{a['label']}, {a['part']}] ~ {b['photo_id']} [{b['label']}, {b['part']}]"
        if a["part"] != b["part"]:
            note("review", "near_copy_in_two_parts", names)
            for r in (a, b):
                if r["part"] == "train":
                    block(r, "near_copy_in_two_parts")
        else:
            note("warning", "near_copy" if a["label"] == b["label"] else "near_copy_with_different_label", names)

    # Groups and whole collections
    for name, severity, pairs in (("group_id", "error", None), ("source_id", "error", [{"train", "dev_test"}, {"familiar_test", "unseen_test"}]),
                                  ("source_id", "warning", [{"train", "val"}])):
        parts = defaultdict(set)
        for r in rows:
            parts[r["source_id"], r[name]].add(r["part"])
        for (source, value), p in parts.items():
            if len(p) > 1 and (pairs is None or any(x <= p for x in pairs)):
                code = "group_in_two_parts" if name == "group_id" else "collection_in_training_and_test" if severity == "error" else "tuning_photos_from_training_collection"
                note(severity, code, f"{source}: {value} in {sorted(p)}")

    counts = {part: Counter(r["label"] for r in rows if r["usable"] and r["part"] == part) for part in sorted({r["part"] for r in rows})}
    if record["purpose"] == "training":
        for c in record["classes"]:
            if not counts.get("train", {}).get(c):
                note("review", "class_without_training_photos", c)
            elif counts["train"][c] < FEW_IMAGES:
                note("warning", "few_training_photos", f"{c}: {counts['train'][c]}")
    for severity, code, source, detail in provenance_findings(record):
        note(severity, code, f"{source}: {detail}" if source else detail)

    severities = {s for s, _ in found}
    result = "REJECTED" if "error" in severities else "REQUIRES_REVIEW" if "review" in severities else "VALIDATED"
    out = f"{key}/validation/{1 + len(storage.children(f'{key}/validation')):03d}"
    images = datasets.write_csv(storage, f"{out}/images.csv", FIELDS, ({k: r[k] for k in FIELDS} for r in rows))
    datasets.write_csv(storage, f"{out}/quarantine.csv", ["photo_id", "path", "label", "part", "reason"],
                       ({k: r[k] for k in ("photo_id", "path", "label", "part", "reason")} for r in rows if not r["usable"]))
    report = {"dataset_id": dataset_id, "version": version, "status": result, "listed_files": len(rows), "usable_images": sum(r["usable"] for r in rows),
              "quarantined": dict(sorted(Counter(r["reason"].split(":")[0] for r in rows if not r["usable"]).items())),
              "class_counts": {part: dict(sorted(c.items())) for part, c in counts.items()}, "formats": dict(Counter(r["format"] for r in rows if r["usable"])),
              "findings": [{"severity": s, "code": c, "count": len(v), "examples": sorted(set(v))[:5]} for (s, c), v in sorted(found.items())],
              "locked_photos_compared": len(locked), "licence_status": {s["source_id"]: s["licence_status"] for s in record["sources"]}, "commercial_use": "NOT_APPROVED",
              "not_checked": ["correct_disease_label: only an expert can judge", "photos of the same leaf from another side: the picture fingerprint misses them"],
              "transfer": reader.counts, "images_csv_sha256": images}
    storage.put_json(f"{out}/report.json", report)
    datasets.set_status(storage, dataset_id, version, result, by="pipeline", report=out)
    return report
