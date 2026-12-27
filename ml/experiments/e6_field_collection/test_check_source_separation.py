"""Tests for the source separation check. The tables are made up."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import check_source_separation as C  # noqa: E402
import field_dataset as F  # noqa: E402

PLAN = {"train": 20, "validation": 10, "test": 5, "field_holdout": 30}


@pytest.fixture
def tables():
    """The smallest proposed study: 65 farm groups with both crops, 10 plants of each on every farm."""
    images, farms, n = [], {}, 0
    for part, count in PLAN.items():
        for i in range(count):
            n += 1
            farm = f"FARM_GJ_{n:03d}"
            farms[farm] = {"farm_id": farm, "farm_group_id": f"FGRP_GJ_{n:03d}", "district": f"{part} {i % 3}"}
            images += [{"image_id": f"{farm}_{crop}_{p}", "farm_id": farm, "crop_type": crop, "collection_date": f"day {n}", "camera_type": f"{part} phone {i % 10}",
                        "collector_id": f"COL_{part}", "dataset_partition": part, "plant_id": f"{farm}_{crop}_P{p}"} for crop in ("cotton", "groundnut") for p in range(10)]
    return images, farms


def test_the_proposed_study_is_separate_and_large_enough(tables):
    out = C.separation(*tables)
    assert out["sources_separate"] and out["large_enough_for_the_proposed_locked_test"] and out["linked_groups"] == 65
    locked = out["crops"]["cotton"]["parts"]["field_holdout"]
    assert (locked["farm_groups"], locked["plants"], locked["districts_not_used_elsewhere"], locked["phones_not_used_elsewhere"]) == (30, 300, 3, 10)
    assert locked["plants_worth_independent"] == pytest.approx(300 / 1.9, abs=0.1)


def _set(rows, **changes):
    for r in rows:
        r.update(changes)


@pytest.mark.parametrize("link", ["session", "farm_group", "copy", "chain"])
def test_linked_photos_may_not_be_in_two_parts(tables, link):
    images, farms = tables
    first, last = images[0]["farm_id"], images[-1]["farm_id"]
    decisions = []
    if link == "session":  # one person, one phone, one day, two farms in different parts
        _set([r for r in images if r["farm_id"] in (first, last)], collection_date="same day", collector_id="COL_1", camera_type="Phone X")
    elif link == "farm_group":
        farms[last]["farm_group_id"] = farms[first]["farm_group_id"]
    elif link == "copy":
        decisions = [{"decision": "same_subject", "image_id_a": images[0]["image_id"], "image_id_b": images[-1]["image_id"]}]
    else:  # first farm - middle farm share an owner, middle - last share a session
        middle = images[40]["farm_id"]
        farms[middle]["farm_group_id"] = farms[first]["farm_group_id"]
        _set([r for r in images if r["farm_id"] in (middle, last)], collection_date="same day", collector_id="COL_1", camera_type="Phone X")
    out = C.separation(images, farms, decisions)
    assert not out["sources_separate"] and [p["code"] for p in out["problems"]] == ["linked_photos_in_several_parts"]


def test_reused_districts_and_phones_do_not_count_as_new(tables):
    images, farms = tables
    for f in farms.values():
        f["district"] = "Same District"
    _set(images, camera_type="Same Phone")
    missing = C.separation(images, farms)["crops"]["groundnut"]["below_the_proposed_plan"]
    assert missing == {"districts_not_used_elsewhere": "0 of 3", "phones_not_used_elsewhere": "0 of 10"}


def test_empty_unassigned_and_small_data_is_never_called_ready(tables, tmp_path):
    empty = C.separation([], {})
    assert not empty["sources_separate"] and not empty["large_enough_for_the_proposed_locked_test"]
    images, farms = tables
    images[0]["dataset_partition"] = "unassigned"
    assert not C.separation(images, farms)["sources_separate"]
    small = C.separation(images[1:40], farms)
    assert small["sources_separate"] and small["crops"]["cotton"]["below_the_proposed_plan"]["farm_groups"] == "0 of 30"
    F.init(tmp_path / "data")
    assert C.main(["--data-dir", str(tmp_path / "data")]) == 1
    with pytest.raises(SystemExit, match="Nothing was checked"):
        C.main(["--data-dir", str(tmp_path / "none")])
