"""Check a registered dataset. Three severities:

error    the dataset is rejected
review   a person must decide before training
warning  worth a look, but nothing stops
Blur, size and similar measures are rules of thumb. They only ever give warnings.
"""

import re
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from PIL import Image

from ml.datasets.audit.image_analyzer import (
    BLUR_LAPLACIAN_THRESHOLD, EXTREMELY_SMALL_MIN_SIDE, FORMAT_TO_EXTS, UNUSUAL_ASPECT_RATIO, compute_blur_score, compute_dhash,
)
from ml.pipeline import approval, datasets
from ml.pipeline.common import CROPS, PipelineError, class_mapping, production_classes, sha256_file
from ml.pipeline.provenance import findings as provenance_findings

FORMATS = ["JPEG", "PNG", "WEBP", "BMP", "TIFF"]  # Pillow opens MPO camera files as JPEG
NEAR_DUPLICATE_BITS = 5  # the distance the project's earlier audits used
FEW_IMAGES = 20          # engineering default: below this, a class can hardly be measured
IMAGE_FIELDS = ["file_id", "source_id", "path", "label", "class_name", "sha256", "usable", "reason", "width", "height", "mode", "format", "dhash", "blur",
                "flags", *datasets.GROUP_COLUMNS, *datasets.CONTEXT_COLUMNS]
_BAD_PLACE = {"unsafe_path", "link", "not_a_regular_file"}


def _plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


@lru_cache(maxsize=None)
def _known_names(crop: str) -> dict:
    """Folder names that earlier project work already mapped to a project class."""
    from ml.datasets.audit_scripts.prepare_cotton_groundnut import LABEL_MAP
    names = {c: c for c in production_classes(crop)}
    names.update({folder: unified for folder, (unified, _) in LABEL_MAP[crop].items()})
    return names


def resolve_class(crop: str, label: str, class_map: dict) -> tuple:
    """(project class or '', note). The project's class list decides; nothing is added to it here."""
    classes, names = production_classes(crop), _known_names(crop)
    target = class_map.get(label, names.get(label))
    if target in classes:
        return target, "" if label in names else "mapped_by_declaration"
    if target is None:
        similar = {_plain(k): v for k, v in names.items()}
        if _plain(label) in similar:
            return similar[_plain(label)], "inconsistent_name"
    wanted = target or _plain(label)
    other = next(c for c in CROPS if c != crop)
    if wanted not in classes and (wanted in production_classes(other) or label in _known_names(other)):
        return "", "class_of_other_crop"
    return "", "new_class"


def inspect_image(item: tuple) -> dict:
    """Decode one file with a fixed list of image formats and measure it. The file is only read."""
    path, sha, max_pixels = item
    out = {"usable": False, "reason": "", "width": 0, "height": 0, "mode": "", "format": "", "dhash": "", "blur": "", "flags": ""}
    flags = []
    try:
        if sha256_file(path) != sha:
            return {**out, "reason": "changed_after_registration"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path, formats=FORMATS) as im:
                out.update(width=im.size[0], height=im.size[1], mode=im.mode, format=im.format)
                if im.size[0] * im.size[1] > max_pixels:
                    return {**out, "reason": "too_many_pixels"}
                im.load()
                out.update(dhash=str(compute_dhash(im)), blur=round(compute_blur_score(im), 2))
                spread = max(high - low for low, high in im.convert("RGB").getextrema())
                if im.getexif().get(274, 1) not in (0, 1):
                    flags.append("rotated_by_exif")
    except Image.DecompressionBombError:
        return {**out, "reason": "too_many_pixels"}
    except Exception as exc:  # any decoder error means that the file cannot be used
        return {**out, "reason": f"unreadable_image:{type(exc).__name__}"}
    short, long = sorted((out["width"], out["height"]))
    if short < EXTREMELY_SMALL_MIN_SIDE:
        flags.append("very_small")
    if long / max(1, short) > UNUSUAL_ASPECT_RATIO:
        flags.append("unusual_shape")
    if out["mode"] != "RGB":
        flags.append("not_rgb")
    if out["blur"] < BLUR_LAPLACIAN_THRESHOLD:
        flags.append("possible_blur")
    if spread < 8:
        flags.append("almost_one_colour")
    if "." + str(path).rsplit(".", 1)[-1].lower() not in FORMAT_TO_EXTS.get("JPEG" if out["format"] == "MPO" else out["format"], set()):
        flags.append("extension_does_not_match")
    return {**out, "usable": True, "flags": ";".join(flags)}


def near_pairs(hashes, limit: int = NEAR_DUPLICATE_BITS):
    """Index pairs whose 64-bit picture fingerprints differ in at most `limit` bits. Compares every pair, block by block."""
    values = np.array([int(h) for h in hashes], dtype=np.uint64)
    for start in range(0, len(values), 256):
        block = values[start:start + 256]
        rows, cols = np.nonzero(np.bitwise_count(block[:, None] ^ values[None, start:]) <= limit)
        for i, j in zip(rows.tolist(), cols.tolist()):
            if j > i:
                yield start + i, start + j


def validate(storage, dataset_id: str, version: str) -> dict:
    """Run every check, save a new numbered report, and set the dataset's status."""
    record, files = datasets.load(storage, dataset_id, version)
    place, crop, limit = datasets.key(dataset_id, version), record["crop"], record["limits"]
    before = datasets.status(storage, dataset_id, version)
    if before.get("review"):
        raise PipelineError("already_reviewed", "A person decided on this version. Register a new version to check changed data.")
    datasets.set_status(storage, dataset_id, version, "VALIDATING", by="pipeline")
    found = defaultdict(list)  # (severity, code) -> examples

    def note(severity, code, example):
        found[severity, code].append(example)

    roots = datasets.source_roots(record)
    maps = {s["source_id"]: s["class_map"] for s in record["sources"]}
    for s in record["sources"]:
        for folder, target in s["class_map"].items():
            if target not in production_classes(crop):
                note("review", "new_class_in_class_map", f"{s['source_id']}: {folder} -> {target}")

    # Files
    images = []
    for f in files:
        name = f"{f['source_id']}/{f['path']}"
        if f["problem"] in _BAD_PLACE:
            note("error", f["problem"], name)
        elif f["problem"] == "empty_folder":
            note("warning", "empty_class_folder", name)
        elif f["problem"] in ("unsupported_file_type", "too_deep"):
            note("warning", f["problem"], name)
        elif f["problem"]:
            note("review", f["problem"], name)
        else:
            images.append(f)
            if f["path"].count("/") > 1 and not next(s for s in record["sources"] if s["source_id"] == f["source_id"])["manifest"]:
                note("warning", "nested_folder", name)
    work = [(str(roots[f["source_id"]] / f["path"]), f["sha256"], limit["max_pixels"]) for f in images]
    if limit["workers"] and len(work) > 200:
        with ProcessPoolExecutor(limit["workers"]) as pool:
            measured = list(pool.map(inspect_image, work, chunksize=16))
    else:
        measured = [inspect_image(w) for w in work]

    # Classes
    rows, names = [], defaultdict(set)
    for f, m in zip(images, measured):
        name = f"{f['source_id']}/{f['path']}"
        class_name, remark = resolve_class(crop, f["label"], maps[f["source_id"]]) if f["label"] else ("", "no_label")
        if m["reason"]:
            note("error" if m["reason"] == "changed_after_registration" else "review", m["reason"].split(":")[0], name)
        elif not class_name:
            note("error" if remark == "class_of_other_crop" else "review", remark, f"{f['source_id']}: '{f['label']}'")
        else:
            names[f["source_id"], class_name].add(f["label"])
            if remark:
                note("warning", remark, f"{f['source_id']}: '{f['label']}' -> {class_name}")
        for flag in filter(None, m["flags"].split(";")):
            note("warning", flag, name)
        rows.append({**f, **m, "class_name": class_name, "usable": m["usable"] and bool(class_name), "reason": m["reason"] or ("" if class_name else remark)})
    for (source, class_name), labels in names.items():
        if len(labels) > 1:
            note("warning", "several_names_for_one_class", f"{source}: {sorted(labels)} -> {class_name}")

    # Copies. The same photo with two labels proves that at least one label is wrong.
    same = defaultdict(list)
    for r in rows:
        if r["usable"]:
            same[r["sha256"]].append(r)
    for group in same.values():
        if len({r["class_name"] for r in group}) > 1:
            note("review", "same_photo_with_different_labels", " = ".join(f"{r['path']} [{r['class_name']}]" for r in group))
            for r in group:
                r.update(usable=False, reason="same_photo_with_different_labels")
        for r in group[1:]:
            if r["usable"]:
                note("warning", "exact_copy", f"{r['path']} = {group[0]['path']}")
                r.update(usable=False, reason="exact_copy")
    usable = [r for r in rows if r["usable"]]
    for i, j in near_pairs([r["dhash"] for r in usable]):
        a, b = usable[i], usable[j]
        note("warning", "near_copy" if a["class_name"] == b["class_name"] else "near_copy_with_different_label", f"{a['path']} ~ {b['path']}")

    counts = Counter(r["class_name"] for r in usable)
    expected = record["expected_classes"] or production_classes(crop)
    for c in expected:
        if not counts[c]:
            note("review", "missing_class", c)
        elif counts[c] < FEW_IMAGES:
            note("warning", "few_images_in_class", f"{c}: {counts[c]}")
    if not usable:
        note("error", "no_usable_image", "")
    for severity, code, source, detail in provenance_findings(record):
        note(severity, code, f"{source}: {detail}" if source else detail)

    severities = {s for s, _ in found}
    result = "REJECTED" if "error" in severities else "REQUIRES_REVIEW" if "review" in severities else "VALIDATED"
    number = 1 + len(storage.children(f"{place}/validation"))
    folder = f"{place}/validation/{number:03d}"
    images_sha = datasets.write_csv(storage, f"{folder}/images.csv", IMAGE_FIELDS, ({k: r.get(k, "") for k in IMAGE_FIELDS} for r in rows))
    report = {"dataset_id": dataset_id, "version": version, "status": result, "listed_files": len(files), "readable_images": sum(not m["reason"] for m in measured),
              "usable_images": len(usable), "excluded_images": dict(sorted(Counter(r["reason"].split(":")[0] for r in rows if not r["usable"]).items())),
              "class_counts": dict(sorted(counts.items())), "class_mapping": class_mapping(crop),
              "source_counts": dict(sorted(Counter(r["source_id"] for r in usable).items())),
              "sizes": dict(Counter(f"{r['width']}x{r['height']}" for r in usable).most_common(10)), "formats": dict(Counter(r["format"] for r in usable)),
              "findings": [{"severity": s, "code": c, "count": len(v), "examples": sorted(set(v))[:5]} for (s, c), v in sorted(found.items())],
              "not_checked": ["non_leaf_photos: no method is reliable enough", "correct_disease_label: only an expert can judge",
                              "people_or_private_details: only a person can judge"],
              "licence_status": {s["source_id"]: s["licence_status"] for s in record["sources"]}, "commercial_use": "NOT_APPROVED",
              "images_csv_sha256": images_sha}
    storage.put_json(f"{folder}/report.json", report)
    datasets.set_status(storage, dataset_id, version, result, by="pipeline", report=folder)
    return report


def latest(storage, dataset_id: str, version: str) -> tuple:
    """The newest report and its image rows, only if they are unchanged."""
    status = datasets.status(storage, dataset_id, version)
    folder = status.get("report")
    if not folder:
        raise PipelineError("not_validated", "Validate this dataset first.")
    report = storage.get_json(f"{folder}/report.json")
    if sha256_file(storage.local_path(f"{folder}/images.csv")) != report["images_csv_sha256"]:
        raise PipelineError("damaged_record", f"{folder}/images.csv was changed.")
    return report, datasets.read_csv(storage, f"{folder}/images.csv")


def review(storage, dataset_id: str, version: str, reviewer_id: str, accepted: list, reason: str, confirmation: str) -> dict:
    """A person accepts every open review point of a dataset, for research training only. Licence statuses stay as they are."""
    current = datasets.status(storage, dataset_id, version)
    if current["status"] != "REQUIRES_REVIEW":
        raise PipelineError("no_review_needed", f"The status is {current['status']}. A rejected dataset cannot be accepted by hand.")
    record, _ = datasets.load(storage, dataset_id, version)
    person = approval.authorised(storage, reviewer_id, "data_reviewer", not_the_same_as=record["submitted_by"])
    if confirmation != f"{dataset_id} {version}":
        raise PipelineError("not_confirmed", f"Type '{dataset_id} {version}' to confirm.")
    report, _ = latest(storage, dataset_id, version)
    open_points = {f["code"] for f in report["findings"] if f["severity"] == "review"}
    if set(accepted) != open_points or not str(reason).strip():
        raise PipelineError("review_incomplete", f"Accept each open point by name and give a reason: {sorted(open_points)}")
    return datasets.set_status(storage, dataset_id, version, "VALIDATED", by=person["id"], report=current["report"],
                               review={"accepted": sorted(open_points), "reason": reason.strip(), "scope": "research_training_only"})
