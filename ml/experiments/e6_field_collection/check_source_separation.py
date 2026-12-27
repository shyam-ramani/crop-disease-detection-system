"""Are the parts of a field dataset really separate, and are they large enough for the planned test? Read-only.

    python check_source_separation.py --data-dir D:/private/gujarat_field

`field_dataset.py check` already refuses one farm, farm group or copy in two parts. This tool adds what the crop check plan
asks for (docs/ai-reliability/generalizable-crop-check/04 and 05): photos that share a farm group, a near copy, or the same
person, phone and day belong together, and new places, phones and people are counted for each crop.
Parts: train, validation, test (development test) and field_holdout (locked test). It never opens a photo, reads no label and no
model result, and changes nothing, so it can be used while the locked test is closed. The targets are proposals of that plan.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from field_dataset import Union, read_table  # noqa: E402

LOCKED = "field_holdout"
PARTS = ("train", "validation", "test", LOCKED)
TARGETS = {"farm_groups": 30, "plants": 300, "districts_not_used_elsewhere": 3, "phones_not_used_elsewhere": 10}  # locked test, for each crop
OTHER_FARM_GROUPS = {"train": 20, "validation": 10, "test": 5}
LIKENESS = 0.1  # assumed likeness of plants on one farm, as in the plan; replace it after the first 10 farms


def separation(images: list, farms: dict, decisions: list = ()) -> dict:
    """images and farms are table rows; decisions are rows of duplicate_decisions.csv."""
    links, by_id = Union(), {}
    farm_group = {i: f.get("farm_group_id") or i for i, f in farms.items()}
    problems = []
    for r in images:
        if r["farm_id"] not in farms:
            problems.append({"code": "unknown_farm", "where": r["image_id"]})
        farm = ("farm", farm_group.get(r["farm_id"], r["farm_id"]))
        by_id[r["image_id"]] = farm
        links.join(farm, ("session", r["collector_id"], r["camera_type"].lower(), r["collection_date"]))
    for d in decisions:
        if d["decision"] == "same_subject" and d["image_id_a"] in by_id and d["image_id_b"] in by_id:
            links.join(by_id[d["image_id_a"]], by_id[d["image_id_b"]])
    groups = defaultdict(list)
    for r in images:
        groups[links.find(by_id[r["image_id"]])].append(r)
    for rows in groups.values():
        parts = sorted({r["dataset_partition"] for r in rows})
        if len(parts) > 1:
            problems.append({"code": "linked_photos_in_several_parts", "where": ", ".join(sorted({r["farm_id"] for r in rows})), "parts": parts})

    def values(part, crop, get):
        return {get(r) for r in images if r["dataset_partition"] == part and (crop is None or r["crop_type"] == crop)} - {""}

    getters = {"districts": lambda r: farms.get(r["farm_id"], {}).get("district", "").lower(), "phones": lambda r: r["camera_type"].lower(),
               "collectors": lambda r: r["collector_id"]}
    out = {"photos": len(images), "linked_groups": len(groups), "problems": problems, "crops": {}}
    for crop in ("cotton", "groundnut"):
        table = {}
        for part in PARTS:
            rows = [r for r in images if r["dataset_partition"] == part and r["crop_type"] == crop]
            plants = defaultdict(set)
            for r in rows:
                plants[links.find(by_id[r["image_id"]])].add(r["plant_id"])
            sizes = [len(p) for p in plants.values()]
            total = sum(sizes)
            alike = 1 + (sum(s * s for s in sizes) / total - 1) * LIKENESS if total else 1
            entry = {"photos": len(rows), "plants": total, "farm_groups": len(sizes), "plants_worth_independent": round(total / alike, 1),
                     "largest_group_share": round(max(sizes) / total, 3) if total else None}
            for name, get in getters.items():
                mine = values(part, crop, get)
                others = set().union(*(values(p, None, get) for p in PARTS if p != part))
                entry[name], entry[f"{name}_not_used_elsewhere"] = len(mine), len(mine - others)
            table[part] = entry
        missing = {k: f"{table[LOCKED][k]} of {n}" for k, n in TARGETS.items() if table[LOCKED][k] < n}
        missing.update({f"{p}_farm_groups": f"{table[p]['farm_groups']} of {n}" for p, n in OTHER_FARM_GROUPS.items() if table[p]["farm_groups"] < n})
        out["crops"][crop] = {"parts": table, "below_the_proposed_plan": missing}
    out["unassigned_photos"] = Counter(r["dataset_partition"] for r in images)["unassigned"]
    out["sources_separate"] = bool(images) and not problems and not out["unassigned_photos"]
    out["large_enough_for_the_proposed_locked_test"] = bool(images) and not any(c["below_the_proposed_plan"] for c in out["crops"].values())
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, required=True)
    a = parser.parse_args(argv)
    header, farms = read_table(a.data_dir / "farm_registry.csv")
    header_2, images = read_table(a.data_dir / "image_metadata.csv")
    if header is None or header_2 is None:
        raise SystemExit("farm_registry.csv and image_metadata.csv are needed. Nothing was checked.")
    result = separation(images, {f["farm_id"]: f for f in farms}, read_table(a.data_dir / "duplicate_decisions.csv")[1])
    print(json.dumps(result, indent=2))
    return int(not result["sources_separate"])


if __name__ == "__main__":
    sys.exit(main())
