"""Create, check, split and freeze a Gujarat field photo dataset.

    python field_dataset.py init   --data-dir D:/private/gujarat_field
    python field_dataset.py check  --data-dir ... --report-dir ... [--reference-dir ml/datasets/processed]
    python field_dataset.py split  --data-dir ... --report-dir ...
    python field_dataset.py freeze --data-dir ... --report-dir ... --version 1.0.0
    python field_dataset.py verify --data-dir ... --version 1.0.0

Original photos are never changed or deleted. Nothing here trains a model: `check` only says whether training would be allowed.
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).parent))
from audit_collection import _compute_dhash_hex, _sha256_file, run_audit  # noqa: E402

HERE = Path(__file__).resolve().parent
KB_INDEX = HERE.parents[1] / "knowledge_base" / "index.json"
SCHEMA = json.loads((HERE / "field_schema.json").read_text(encoding="utf-8"))
TABLES = SCHEMA["tables"]
OPTIONAL_TABLES = {"lab_samples", "unknown_cases", "duplicate_decisions", "expert_disagreements"}
PERMISSION = ["testing_only", "training", "training_and_sharing"]
COMMERCIAL = ["none", "product_development", "commercial_deployment"]
LEARNING = {"train", "validation"}
NEAR_DUPLICATE = 6  # same dHash distance as the audit tool
MIN_FARM_GROUPS = 5
MIN_TEST_GROUPS = 2
SECOND_REVIEW_SHARE = 0.2
PERSONAL = {
    "phone number": re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.\w+"),
    "Aadhaar number": re.compile(r"(?<!\d)\d{4}[\s-]\d{4}[\s-]\d{4}(?!\d)"),
    "coordinates": re.compile(r"(?<!\d)\d{1,2}\.\d{4,}"),
}
_INDEX = json.loads(KB_INDEX.read_text(encoding="utf-8"))
DISEASES = {d: crop for crop, ids in _INDEX["entries"].items() for d in ids}
# Diseases a model class stands for. The disputed rosette class supports nothing until an expert settles it.
MODEL_DISEASES = {d for classes in _INDEX["model_class_map"].values() for m in classes.values()
                  if not m.get("diagnosis_status") for d in m["disease_ids"]}


def read_table(path: Path) -> tuple:
    if not path.is_file():
        return None, []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]


def write_table(path: Path, columns, rows) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def inside(child: Path, parent: Path) -> bool:
    return parent.resolve() in [child.resolve(), *child.resolve().parents]


def refuse_git(path: Path) -> None:
    if any((p / ".git").exists() for p in [path.resolve(), *path.resolve().parents]):
        raise SystemExit(f"{path} is inside a Git repository. Farm data must stay outside Git.")


def init(data_dir: Path) -> None:
    refuse_git(data_dir)
    if data_dir.exists() and any(data_dir.iterdir()):
        raise SystemExit(f"{data_dir} is not empty. Nothing was changed.")
    (data_dir / "raw").mkdir(parents=True)
    (data_dir / "releases").mkdir()
    for name, columns in TABLES.items():
        write_table(data_dir / f"{name}.csv", columns, [])
    (data_dir / "dataset_manifest.json").write_text(json.dumps({
        "dataset_name": "smart_crop_health_gujarat_field", "schema_version": SCHEMA["schema_version"],
        "status": "EMPTY_NO_PHOTOS_COLLECTED", "created": date.today().isoformat()}, indent=2), encoding="utf-8")


def label_error(value: str, crop: str, collector: bool) -> str:
    if value in SCHEMA["special_labels"] or (collector and value in SCHEMA["collector_only_labels"]):
        return ""
    if value not in DISEASES:
        return f"'{value}' is not a known label"
    return "" if DISEASES[value] == crop else f"{value} is not a {crop} label"


def category(row: dict) -> str:
    """The collection a photo belongs to. It follows the expert label, never the collector's guess."""
    label = row["expert_confirmed_label"]
    if row["expert_review_status"] != "confirmed":
        return "awaiting_expert"
    if label in ("healthy", "unusable_photo"):
        return label
    if label not in DISEASES:
        return "unknown_or_uncertain"
    return "supported_disease" if label in MODEL_DISEASES else "other_disease"


def near_pairs(hashes: list, other: list = None, limit: int = NEAR_DUPLICATE):
    a = np.array([int(h, 16) for h in hashes], dtype=np.uint64)
    b = a if other is None else np.array([int(h, 16) for h in other], dtype=np.uint64)
    for i, h in enumerate(a):
        start = i + 1 if other is None else 0
        for j in np.flatnonzero(np.bitwise_count(b[start:] ^ h) <= limit):
            yield i, int(j) + start


def _fingerprint(path: Path):
    try:
        with Image.open(path) as im:
            return _sha256_file(str(path)), _compute_dhash_hex(ImageOps.exif_transpose(im).convert("RGB"))
    except OSError:
        return None


class Union:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        while self.parent.setdefault(x, x) != x:
            x = self.parent[x]
        return x

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def check(data_dir: Path, report_dir: Path, reference_dir: Path = None, today: date = None) -> dict:
    """Validate everything and write the report. Problems are listed, never repaired."""
    today = (today or date.today()).isoformat()
    if inside(report_dir, data_dir):
        raise SystemExit("Keep the report folder outside the dataset folder.")
    report_dir.mkdir(parents=True, exist_ok=True)
    errors, warnings = [], []

    def error(code, where, detail):
        errors.append({"code": code, "where": where, "detail": detail})

    def warn(code, where, detail):
        warnings.append({"code": code, "where": where, "detail": detail})

    # ---- each table on its own
    data = {}
    for name, spec in TABLES.items():
        header, rows = read_table(data_dir / f"{name}.csv")
        data[name] = [{**dict.fromkeys(spec, ""), **r} for r in rows]
        if header is None:
            if name not in OPTIONAL_TABLES:
                error("missing_table", name, f"{name}.csv not found")
            continue
        missing, extra = [c for c in spec if c not in header], [c for c in header if c not in spec]
        if missing or extra:
            error("wrong_columns", name, f"missing {missing}, unexpected {extra}")
        key = next(iter(spec))
        if name not in ("duplicate_decisions", "expert_disagreements"):
            for value, n in Counter(r[key] for r in data[name]).items():
                if n > 1:
                    error("duplicate_id", f"{name}:{value}", f"used {n} times")
        for line, row in enumerate(data[name], 2):
            where = f"{name}:{row[key] or f'line {line}'}"
            if "template example" in row.get("notes", "").lower() or any("_SYN_" in v for v in row.values()):
                error("example_row", where, "example or test row in a real dataset")
            for column, rule in spec.items():
                value = row[column]
                if not value:
                    if rule.get("required"):
                        error("missing_value", where, column)
                    continue
                allowed = rule.get("values") or rule.get("by_crop", {}).get(row.get("crop_type"))
                if allowed and value not in allowed:
                    error("invalid_value", where, f"{column}='{value}'")
                if "pattern" in rule and not re.fullmatch(rule["pattern"], value):
                    error("invalid_value", where, f"{column}='{value}'")
                if rule.get("label"):
                    crop = row.get("crop_type") or DISEASES.get(value, "")
                    problem = label_error(value, crop, collector=column == "suspected_condition")
                    if problem:
                        error("unsupported_label", where, f"{column}: {problem}")
                if column.endswith(("_date", "_on")) and value > today:
                    error("future_date", where, f"{column}={value}")
                if column != "original_sha256":
                    for kind, pattern in PERSONAL.items():
                        if pattern.search(value):
                            error("personal_data", where, f"{column} looks like it holds a {kind}")

    farms = {f["farm_id"]: f for f in data["farm_registry"]}
    collectors = {c["collector_id"]: c for c in data["collector_registry"]}
    experts = {x["expert_id"]: x for x in data["expert_registry"]}
    rows = {r["image_id"]: r for r in data["image_metadata"] if r["image_id"]}
    images = list(rows.values())
    group = lambda r: farms.get(r["farm_id"], {}).get("farm_group_id") or r["farm_id"]  # noqa: E731

    # ---- files, read by the existing audit tool
    run_audit(str(data_dir), str(report_dir / "audit"))
    _, inventory = read_table(report_dir / "audit" / "image_inventory.csv")
    files = {i["image_relative_path"]: i for i in inventory}
    registered = Counter(r["image_relative_path"] for r in images)
    for path in files:
        if path not in registered:
            error("photo_without_row", path, "no row in image_metadata.csv")
    for path, n in registered.items():
        if n > 1:
            error("path_used_twice", path, f"{n} rows point to this file")

    unknown_images = {u["image_id"] for u in data["unknown_cases"]}
    for u in data["unknown_cases"]:
        if u["image_id"] not in rows:
            error("unknown_reference", f"unknown_cases:{u['unknown_case_id']}", f"{u['image_id']} is not in image_metadata.csv")
    resolved = {(d["plant_id"], d["visit_id"]): d for d in data["expert_disagreements"] if d["status"] == "resolved"}
    for (plant, visit), d in resolved.items():
        judge = experts.get(d["adjudicator_id"], {})
        if not (d["final_label"] and d["decided_on"] and d["reason"]) or judge.get("credentials_status") != "verified":
            error("incomplete_adjudication", f"expert_disagreements:{plant}", "needs a label, date, reason and a verified adjudicator")

    # ---- laboratory samples: a result counts only with an unbroken record from the plant to a signed report
    lab_results = defaultdict(set)
    for s in data["lab_samples"]:
        where = f"lab_samples:{s['lab_sample_id']}"
        dates = [s[k] for k in ("collected_on", "handed_over_on", "received_on", "reported_on")]
        if (s["plant_id"], s["visit_id"], s["crop_type"]) not in {(r["plant_id"], r["visit_id"], r["crop_type"]) for r in images}:
            error("unknown_reference", where, "no photo has this plant, visit and crop")
        if s["collector_id"] not in collectors:
            error("unknown_reference", where, f"{s['collector_id']} is not in collector_registry.csv")
        if [x for x in dates if x] != sorted(x for x in dates if x):
            error("sample_dates_out_of_order", where, "collected, handed over, received, reported")
        if s["result_label"]:
            if not all(dates) or not all(s[k] for k in ("handed_over_by", "laboratory_code", "test_method", "report_id")) \
                    or s["condition_received"] != "acceptable" or s["controls_passed"] != "yes":
                error("broken_sample_record", where, "a result needs every handover, an accepted sample, passed controls and a report number")
            else:
                lab_results[s["plant_id"], s["visit_id"]].add(s["result_label"])
    for (plant, visit), found in lab_results.items():
        if len(found) > 1:
            error("laboratory_results_differ", f"lab_samples:{plant}", f"{sorted(found)}; an expert must decide")

    # ---- each photo
    for image_id, r in rows.items():
        where = f"image_metadata:{image_id}"
        farm, info = farms.get(r["farm_id"]), files.get(r["image_relative_path"])
        if info is None:
            error("missing_file", where, r["image_relative_path"])
        else:
            flags = set(info["quality_flags"].split(";")) - {""}
            if flags & {"corrupt_unreadable", "unsupported_format"}:
                error("unreadable_photo", where, info["quality_flags"])
            elif "below_min_dimensions" in flags:
                error("photo_too_small", where, f"{info['width']}x{info['height']}")
            elif flags and r["image_quality_status"] not in ("usable", "rejected"):
                warn("quality_needs_a_look", where, info["quality_flags"])
            if r["original_sha256"] and r["original_sha256"] != info["sha256"]:
                error("file_changed", where, "the file no longer matches original_sha256")
            if info["readable"] == "True":
                with Image.open(data_dir / r["image_relative_path"]) as im:
                    exif = im.getexif()
                if exif.get_ifd(0x8825):
                    warn("location_in_photo", where, "the file holds GPS data; never share the original")
                taken = str(exif.get_ifd(0x8769).get(0x9003, ""))[:10].replace(":", "-")
                if not taken:
                    warn("no_camera_date", where, "the camera data is missing; was it sent through a chat app?")
                elif taken != r["collection_date"]:
                    warn("camera_date_differs", where, f"camera says {taken}")
        if not r["image_relative_path"].startswith(f"raw/{r['farm_id']}/") or not r["plant_id"].startswith(f"{r['farm_id']}_P") \
                or not r["visit_id"].startswith(f"{r['farm_id']}_V"):
            error("codes_do_not_match", where, "path, plant_id and visit_id must all start with this photo's farm_id")

        # consent
        if r["consent_status"] == "withdrawn" or (farm and (farm["withdrawal_date"] or farm["collection_consent_status"] == "withdrawn")):
            error("consent_withdrawn", where, "delete the photo and its row")
        elif not farm:
            error("unknown_farm", where, r["farm_id"])
        elif r["consent_status"] != "verified" or farm["collection_consent_status"] != "verified":
            error("no_consent", where, f"photo={r['consent_status'] or 'empty'}, farm={farm['collection_consent_status'] or 'empty'}")
        elif r["collection_date"] < farm["consent_date"]:
            error("photo_before_consent", where, f"{r['collection_date']} is before {farm['consent_date']}")
        elif r["image_permission"] in PERMISSION and farm["image_permission"] in PERMISSION \
                and PERMISSION.index(r["image_permission"]) > PERMISSION.index(farm["image_permission"]):
            error("permission_too_wide", where, f"the farmer allowed only {farm['image_permission']}")
        elif r["commercial_use"] in COMMERCIAL and farm["commercial_use"] in COMMERCIAL \
                and COMMERCIAL.index(r["commercial_use"]) > COMMERCIAL.index(farm["commercial_use"]):
            error("permission_too_wide", where, f"commercial use: the farmer allowed only {farm['commercial_use']}")
        if collectors.get(r["collector_id"], {}).get("agreement_status") != "signed":
            error("no_collector_agreement", where, r["collector_id"])
        if r["image_permission"] == "testing_only" and r["commercial_use"] in COMMERCIAL[1:]:
            error("permissions_do_not_fit", where, "commercial steps need the training permission too")
        if r["dataset_partition"] in LEARNING and r["image_permission"] == "testing_only":
            error("training_not_permitted", where, "testing_only photo placed in a training group")

        # A laboratory result must come from a report on this plant, never from looking at the photo.
        if r["lab_result"] and r["lab_result"] not in lab_results[r["plant_id"], r["visit_id"]]:
            error("no_laboratory_report", where, f"no complete lab_samples row gives {r['lab_result']} for this plant and visit")

        # expert label
        label, status = r["expert_confirmed_label"], r["expert_review_status"]
        expert, second = experts.get(r["expert_id"], {}), experts.get(r["second_expert_id"], {})
        if status == "confirmed":
            if not all(r[k] for k in ("expert_confirmed_label", "expert_id", "expert_label_date", "expert_confidence")):
                error("incomplete_expert_label", where, "a confirmed label needs a label, expert, date and confidence")
            if expert.get("credentials_status") != "verified" or r["crop_type"] not in expert.get("crops", "").split(";"):
                error("expert_not_verified", where, f"{r['expert_id'] or 'no expert'} is not a verified expert for {r['crop_type']}")
            if r["expert_label_date"] and r["expert_label_date"] < r["collection_date"]:
                error("label_before_photo", where, r["expert_label_date"])
            if label in SCHEMA["lab_required"] and r["lab_result"] != label:
                error("laboratory_result_needed", where, f"{label} cannot be confirmed from a photo")
            if (label == "healthy") != (r["disease_known_status"] == "healthy") or (label == "healthy" and r["severity"] != "none"):
                error("healthy_mismatch", where, "label, disease_known_status and severity disagree about a healthy plant")
            if r["second_expert_label"] and r["second_expert_label"] != label or (r["plant_id"], r["visit_id"]) in resolved:
                if resolved.get((r["plant_id"], r["visit_id"]), {}).get("final_label") != label:
                    error("disagreement_not_resolved", where, "the two experts differ and no resolved decision gives this label")
        elif label and status == "pending":
            error("label_without_review", where, "expert_confirmed_label is filled but the status is pending")
        if bool(r["second_expert_id"]) != bool(r["second_expert_label"]) or (r["second_expert_id"] and (
                r["second_expert_id"] == r["expert_id"] or second.get("credentials_status") != "verified")):
            error("invalid_second_review", where, "needs a label from a different, verified expert")
        if r["disease_known_status"] in ("suspected_unknown", "confirmed_unknown") and image_id not in unknown_images:
            error("unknown_case_not_logged", where, "add it to unknown_cases.csv")

    # ---- copies and leakage
    decisions = {frozenset((d["image_id_a"], d["image_id_b"])): d["decision"] for d in data["duplicate_decisions"]}
    links, copies = Union(), set()
    seen = [(i, files[r["image_relative_path"]]) for i, r in rows.items() if files.get(r["image_relative_path"], {}).get("dhash_hex")]
    for a, b in near_pairs([f["dhash_hex"] for _, f in seen]):
        (id_a, fa), (id_b, fb) = seen[a], seen[b]
        ra, rb = rows[id_a], rows[id_b]
        pair, exact = f"{id_a} + {id_b}", fa["sha256"] == fb["sha256"]
        decision = "same_subject" if exact else decisions.get(frozenset((id_a, id_b)))
        if exact:
            error("exact_copy", pair, "the same file is listed twice")
            copies.add(id_b)
        if decision == "different_subject":
            continue
        links.join(group(ra), group(rb)) if decision else None
        if ra["dataset_partition"] != rb["dataset_partition"]:
            error("copy_across_groups", pair, f"{ra['dataset_partition']} and {rb['dataset_partition']}")
        elif not decision and ra["plant_id"] != rb["plant_id"]:
            warn("similar_photos", pair, "different plants; look at both and record the result in duplicate_decisions.csv")
    for what, key in (("plant_id", lambda r: r["plant_id"]), ("farm_id", lambda r: r["farm_id"]), ("farm_group_id", group)):
        parts = defaultdict(set)
        for r in images:
            parts[key(r)].add(r["dataset_partition"])
        for value, found in parts.items():
            if value and len(found) > 1:
                error("split_leakage", value, f"{what} is in {sorted(found)}")
    if reference_dir:
        paths = [p for p in sorted(reference_dir.rglob("*")) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        with ThreadPoolExecutor(8) as pool:
            known = [(p, f) for p, f in zip(paths, pool.map(_fingerprint, paths)) if f]
        for a, b in near_pairs([f["dhash_hex"] for _, f in seen], [f[1] for _, f in known]) if known else ():
            exact = seen[a][1]["sha256"] == known[b][1][0]
            (error if exact else warn)("in_existing_dataset", seen[a][0], f"{'same file as' if exact else 'looks like'} {known[b][0].name}")

    # ---- may this data be used for training?
    bad = {w.split(":", 1)[1] for w in (e["where"] for e in errors) if w.startswith("image_metadata:")}
    status_rows, usable = [], []
    for image_id, r in rows.items():
        why = []
        if image_id in bad or image_id in copies:
            why.append("has errors")
        if r["image_permission"] not in PERMISSION[1:]:
            why.append("training not permitted")
        if category(r) not in ("healthy", "supported_disease", "other_disease"):
            why.append(f"label: {category(r)}")
        if r["expert_confidence"] == "low":
            why.append("low expert confidence")
        if r["image_quality_status"] == "rejected":
            why.append("rejected for quality")
        if r["dataset_partition"] not in LEARNING:
            why.append(f"group: {r['dataset_partition']}")
        status_rows.append({"image_id": image_id, "crop_type": r["crop_type"], "collection": category(r),
                            "expert_confirmed_label": r["expert_confirmed_label"], "dataset_partition": r["dataset_partition"],
                            "usable_for_training": "no" if why else "yes",
                            "commercial_permission": r["commercial_use"], "reasons": "; ".join(why)})
        if not why:
            usable.append(image_id)
    confirmed = [r for r in images if r["expert_review_status"] == "confirmed"]
    plants, second_plants = {r["plant_id"] for r in confirmed}, {r["plant_id"] for r in confirmed if r["second_expert_id"]}
    gates = {
        "collection_permission_confirmed": bool(images) and not any(e["code"] in {
            "no_consent", "consent_withdrawn", "unknown_farm", "photo_before_consent", "permission_too_wide",
            "no_collector_agreement", "training_not_permitted"} for e in errors),
        "labels_reviewed": bool(usable) and len(second_plants) >= SECOND_REVIEW_SHARE * len(plants),
        "quality_checks_pass": bool(images) and not errors,
        "separate_test_farms": len({links.find(group(r)) for r in confirmed if r["dataset_partition"] in ("test", "field_holdout")}) >= MIN_TEST_GROUPS,
    }
    report = {
        "schema_version": SCHEMA["schema_version"], "checked_on": today, "photos": len(images), "farms": len(farms),
        "plants": len({r["plant_id"] for r in images}), "collections": dict(Counter(f"{r['crop_type']}/{category(r)}" for r in images)),
        "error_count": len(errors), "warning_count": len(warnings), "errors_by_code": dict(Counter(e["code"] for e in errors)),
        "warnings_by_code": dict(Counter(w["code"] for w in warnings)), "usable_for_training": len(usable),
        # What farmers permitted, not what the project is approved to do. No commercial step is approved by this tool.
        "usable_with_product_development_permission": sum(s["usable_for_training"] == "yes" and s["commercial_permission"] in COMMERCIAL[1:] for s in status_rows),
        "usable_with_deployment_permission": sum(s["usable_for_training"] == "yes" and s["commercial_permission"] == COMMERCIAL[2] for s in status_rows),
        "gates": gates, "training_allowed": all(gates.values()),
    }
    (report_dir / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_table(report_dir / "errors.csv", ["code", "where", "detail"], errors)
    write_table(report_dir / "warnings.csv", ["code", "where", "detail"], warnings)
    write_table(report_dir / "photo_status.csv", ["image_id", "crop_type", "collection", "expert_confirmed_label", "dataset_partition",
                                                  "usable_for_training", "commercial_permission", "reasons"], status_rows)
    return {**report, "errors": errors, "warnings": warnings, "photo_status": status_rows}


def split(data_dir: Path, report_dir: Path, seed: str = "gujarat-field-1") -> dict:
    """Propose train, validation and test groups by whole farm group. The dataset itself is not changed."""
    _, farm_rows = read_table(data_dir / "farm_registry.csv")
    header, images = read_table(data_dir / "image_metadata.csv")
    farm_group = {f["farm_id"]: f["farm_group_id"] or f["farm_id"] for f in farm_rows}
    if any(r["farm_id"] not in farm_group for r in images):
        raise SystemExit("Some photos have no farm. Run check first.")
    _, decisions = read_table(data_dir / "duplicate_decisions.csv")
    links, by_id = Union(), {r["image_id"]: farm_group[r["farm_id"]] for r in images}
    for d in decisions:
        if d["decision"] == "same_subject" and d["image_id_a"] in by_id and d["image_id_b"] in by_id:
            links.join(by_id[d["image_id_a"]], by_id[d["image_id_b"]])
    members = defaultdict(list)
    for r in images:
        members[links.find(farm_group[r["farm_id"]])].append(r)
    fixed = {}
    for g, rs in members.items():
        parts = {r["dataset_partition"] for r in rs} - {"", "unassigned"}
        if len(parts) > 1:
            raise SystemExit(f"{g} is already in {sorted(parts)}. Fix this by hand; never move a farm out of the test group.")
        if parts:
            fixed[g] = parts.pop()
    if len(members) < MIN_FARM_GROUPS:
        raise SystemExit(f"{len(members)} separate farm groups; at least {MIN_FARM_GROUPS} are needed. Keep all photos for testing only.")
    # A farmer who allowed testing only can still help the test group.
    for g, rs in members.items():
        if g not in fixed and any(r["image_permission"] == "testing_only" for r in rs):
            fixed[g] = "test"
    free = sorted((g for g in members if g not in fixed), key=lambda g: hashlib.sha256(f"{seed}{g}".encode()).hexdigest())
    labels = {g: {r["expert_confirmed_label"] for r in rs if r["expert_review_status"] == "confirmed"} for g, rs in members.items()}
    for part, size in (("test", max(MIN_TEST_GROUPS, round(0.2 * len(members)))), ("validation", max(1, round(0.15 * len(members))))):
        covered = set().union(*(labels[g] for g, p in fixed.items() if p == part), set())
        while sum(p == part for p in fixed.values()) < size and free:
            best = max(free, key=lambda g: len(labels[g] - covered))  # first in the fixed random order wins a tie
            covered |= labels[best]
            fixed[best] = part
            free.remove(best)
    fixed.update(dict.fromkeys(free, "train"))
    if "train" not in fixed.values():
        raise SystemExit("No farm is left for training.")
    out = [{**r, "dataset_partition": fixed[g]} for g, rs in members.items() for r in rs]
    report_dir.mkdir(parents=True, exist_ok=True)
    write_table(report_dir / "image_metadata.proposed_split.csv", header, sorted(out, key=lambda r: r["image_id"]))
    plants = defaultdict(set)
    for r in out:
        if r["expert_review_status"] == "confirmed":
            plants[r["expert_confirmed_label"], r["dataset_partition"]].add(r["plant_id"])
    names = sorted({label for label, _ in plants})
    write_table(report_dir / "split_summary.csv", ["label", "train", "validation", "test", "field_holdout"],
                [{"label": n, **{p: len(plants[n, p]) for p in ("train", "validation", "test", "field_holdout")}} for n in names])
    return {"groups": dict(sorted(fixed.items())), "missing_from_test": [n for n in names if not plants[n, "test"]]}


def freeze(data_dir: Path, report_dir: Path, version: str, reference_dir: Path = None, today: date = None) -> dict:
    """Record an unchangeable version: copies of the tables and a fingerprint of every photo."""
    target = data_dir / "releases" / version
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or target.exists():
        raise SystemExit(f"Version {version} is not in the form 1.0.0, or already exists. Versions are never overwritten.")
    report = check(data_dir, report_dir, reference_dir, today)
    if report["errors"] or not report["photos"]:
        raise SystemExit(f"Not frozen: {report['photos']} photos, {report['error_count']} errors.")
    target.mkdir(parents=True)
    for name in TABLES:
        if (data_dir / f"{name}.csv").is_file():
            shutil.copy2(data_dir / f"{name}.csv", target / f"{name}.csv")
    _, inventory = read_table(report_dir / "audit" / "image_inventory.csv")
    files = {i["image_relative_path"]: i["sha256"] for i in inventory}
    files.update({f"releases/{version}/{p.name}": _sha256_file(str(p)) for p in sorted(target.glob("*.csv"))})
    manifest = {k: v for k, v in report.items() if k not in ("errors", "warnings", "photo_status")}
    manifest.update(dataset_version=version, sha256=files)
    (target / "release_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify(data_dir: Path, version: str) -> list:
    """Files of a frozen version that are now missing or different."""
    manifest = json.loads((data_dir / "releases" / version / "release_manifest.json").read_text(encoding="utf-8"))
    return [p for p, sha in manifest["sha256"].items() if not (data_dir / p).is_file() or _sha256_file(str(data_dir / p)) != sha]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["init", "check", "split", "freeze", "verify"])
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--reference-dir", type=Path, help="existing photo datasets to compare with")
    parser.add_argument("--version")
    a = parser.parse_args()
    if a.command in ("check", "split", "freeze") and not a.report_dir:
        parser.error("--report-dir is needed")
    if a.command in ("freeze", "verify") and not a.version:
        parser.error("--version is needed")
    if a.reference_dir and not a.reference_dir.is_dir():
        parser.error(f"{a.reference_dir} not found")
    if a.command == "init":
        init(a.data_dir)
        print(f"Created an empty dataset in {a.data_dir}")
        return 0
    if a.command == "split":
        print(json.dumps(split(a.data_dir, a.report_dir), indent=2))
        return 0
    if a.command == "verify":
        changed = verify(a.data_dir, a.version)
        print("\n".join(changed) or f"Version {a.version} is unchanged.")
        return int(bool(changed))
    result = check(a.data_dir, a.report_dir, a.reference_dir) if a.command == "check" else freeze(a.data_dir, a.report_dir, a.version, a.reference_dir)
    print(json.dumps({k: v for k, v in result.items() if k not in ("errors", "warnings", "photo_status", "sha256")}, indent=2))
    return int(bool(result["error_count"]))


if __name__ == "__main__":
    sys.exit(main())
