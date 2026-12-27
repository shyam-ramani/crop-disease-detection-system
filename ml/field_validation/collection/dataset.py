"""One dataset folder. It holds real observations or test rows, never both, and real ones stay outside Git."""

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from ml.experiments.e6_field_collection.field_dataset import TABLES as PHOTO_TABLES, read_table, refuse_git, write_table
from ml.field_validation.common import REAL, SYNTHETIC
from ml.field_validation.schemas import SCHEMA_VERSION, TABLES
from ml.pipeline.common import PipelineError, read_json

MANIFEST = "field_validation.json"
TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def init(folder: Path, origin: str) -> None:
    """Add the empty tables to a dataset folder. Existing files are never replaced."""
    folder = Path(folder)
    if origin not in (REAL, SYNTHETIC):
        raise PipelineError("unknown_origin", f"The origin is '{REAL}' or '{SYNTHETIC}'.")
    if origin == REAL:
        refuse_git(folder)
    taken = [n for n in (MANIFEST, "review_policy.json", *(f"{t}.csv" for t in TABLES)) if (folder / n).exists()]
    if taken:
        raise PipelineError("already_there", f"{folder} already holds {taken}. Nothing was changed.")
    folder.mkdir(parents=True, exist_ok=True)
    for name, columns in TABLES.items():
        write_table(folder / f"{name}.csv", columns, [])
    shutil.copyfile(TEMPLATES / "review_policy.json", folder / "review_policy.json")
    (folder / MANIFEST).write_text(json.dumps({"schema_version": SCHEMA_VERSION, "data_origin": origin, "status": "EMPTY"}, indent=2) + "\n", encoding="utf-8")


class Dataset:
    """Everything in the folder, as text. Reading changes nothing."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        if not (self.folder / MANIFEST).is_file():
            raise PipelineError("no_dataset", f"{self.folder} has no {MANIFEST}. Create the tables with 'init' first.")
        self.origin = read_json(self.folder / MANIFEST).get("data_origin")
        if self.origin not in (REAL, SYNTHETIC):
            raise PipelineError("unknown_origin", f"{MANIFEST}: data_origin must be '{REAL}' or '{SYNTHETIC}'.")
        if self.origin == REAL:
            refuse_git(self.folder)
        self.headers, self.tables = {}, {}
        for name, columns in TABLES.items():
            self.headers[name], rows = read_table(self.folder / f"{name}.csv")
            self.tables[name] = [{**dict.fromkeys(columns, ""), **r} for r in rows]
        self.photos = {name: [{**dict.fromkeys(columns, ""), **r} for r in read_table(self.folder / f"{name}.csv")[1]] for name, columns in PHOTO_TABLES.items()}

    def __getitem__(self, table: str) -> list:
        return self.tables[table]


def draft(dataset: Dataset) -> list:
    """One observation for each plant and visit in the photo table. What the photo tables do not know stays empty, so a person must fill it in."""
    farms, groups = {f["farm_id"]: f for f in dataset.photos["farm_registry"]}, {}
    for r in dataset.photos["image_metadata"]:
        groups.setdefault((r["plant_id"], r["visit_id"]), []).append(r)
    known = {(o["plant_id"], o["visit_id"]) for o in dataset["observations"]}
    numbers = [int(n[-1]) for o in dataset["observations"] if (n := re.findall(r"\d+", o["observation_id"]))]
    number, word, out = max(numbers, default=0), "SYN" if dataset.origin == SYNTHETIC else "GJ", []
    for (plant, visit), rows in sorted(groups.items()):
        if (plant, visit) in known:
            continue
        number += 1
        first, farm = rows[0], farms.get(rows[0]["farm_id"], {})
        same = {c: values.pop() if len(values := {r[c] for r in rows}) == 1 else "" for c in ("crop_type", "suspected_condition", "collection_date", "growth_stage", "camera_type")}
        out.append({**dict.fromkeys(TABLES["observations"], ""), "observation_id": f"OBS_{word}_{number:04d}", "crop": same["crop_type"],
                    "condition_label": same["suspected_condition"], "label_certainty": "suspected", "observed_on": same["collection_date"], "region": "Gujarat",
                    "district": farm.get("district", ""), "farm_id": first["farm_id"], "farm_group_id": farm.get("farm_group_id", ""), "plant_id": plant, "visit_id": visit,
                    "growth_stage": same["growth_stage"], "image_ids": ";".join(sorted(r["image_id"] for r in rows)), "capture_device": same["camera_type"],
                    "expert_verification": "not_reviewed", "data_origin": dataset.origin, "consent_ref": farm.get("consent_record_id", ""), "dataset_version": "unreleased"})
    return out
