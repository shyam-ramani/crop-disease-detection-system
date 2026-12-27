"""Tests for the check and report of collected non-plant and poor photos. All photos are generated noise."""

import csv
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "evaluation")]
import evaluate_photo_set as E  # noqa: E402
from audit_collection import _sha256_file  # noqa: E402
from test_field_dataset import _photo  # noqa: E402

NOTHING_KNOWN = (set(), [])


class PhotoSet:
    def __init__(self, folder, count=4):
        self.folder, self.path = folder, folder / "manifest.csv"
        self.rows = []
        for n in range(count):
            _photo(folder / f"photos/p{n}.jpg", n)
            self.rows.append(dict.fromkeys(E.COLUMNS, "") | {
                "photo_id": f"P{n}", "path": f"photos/p{n}.jpg", "kind": "non_plant", "category": "animals", "asked_crop": "cotton", "origin": "real",
                "source_id": f"S{n % 2}", "place_id": f"PLACE{n}", "device": "phone", "taken_by": "A", "taken_on": "2027-01-01",
                "permission": "testing_only", "part": "development", "label_by_1": "A", "label_by_2": "B", "shows_a_plant": "no"})

    def problems(self, known=NOTHING_KNOWN):
        with open(self.path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, E.COLUMNS)
            w.writeheader()
            w.writerows(self.rows)
        return [p["problem"] for p in E.check(str(self.path), known)[1]]


@pytest.fixture
def photos(tmp_path):
    return PhotoSet(tmp_path)


def test_a_complete_table_has_no_problems(photos):
    assert photos.problems() == []


@pytest.mark.parametrize("change,expected", [
    ({"permission": ""}, "permission=''"), ({"origin": "synthetic"}, "origin='synthetic'"), ({"source_id": ""}, "source_id is empty"),
    ({"label_by_2": "A"}, "two different people"), ({"shows_a_plant": "yes"}, "not a non-plant photo"), ({"category": "flowers"}, "category='flowers'"),
    ({"judged_quality": "poor"}, "needs its problem"), ({"path": "photos/none.jpg"}, "file is missing"), ({"photo_id": "P1"}, "repeated photo_id"),
    ({"path": "photos/p1.jpg"}, "same file as"), ({"part": "locked", "source_id": "S0"}, "more than one part")])
def test_each_problem_is_found(photos, change, expected):
    photos.rows[0].update(change)
    assert any(expected in p for p in photos.problems()), photos.problems()


def test_same_photo_may_be_asked_for_both_crops(photos):
    photos.rows.append({**photos.rows[0], "photo_id": "P0G", "asked_crop": "groundnut"})
    assert photos.problems() == []


def test_photos_known_to_a_model_are_refused(photos, tmp_path):
    first = tmp_path / "photos/p0.jpg"
    assert any("already knows this file" in p for p in photos.problems(({_sha256_file(str(first))}, [])))
    with E.Image.open(first) as im:
        mark = E.dhash(im.convert("RGB"))
    assert [p for p in photos.problems((set(), [mark ^ 0b11])) if "compare them by eye" in p]


def _results(photos, answers):
    return [{"photo_group": r["photo_id"], "status": s, "label": label, "reasons": reasons} for r, (s, label, reasons) in zip(photos.rows, answers)]


def test_report_counts_names_and_keeps_artificial_photos_apart(photos):
    pytest.importorskip("scipy")
    photos.rows[3]["origin"] = "software_made"
    out = E.report(photos.rows, _results(photos, [("ACCEPTED", "healthy", ""), ("LOW_CONFIDENCE", "rust", "LOW_CONFIDENCE"),
                                                  ("REFUSED", "", "INVALID_IMAGE"), ("ACCEPTED", "rust", "")]))["by_origin"]
    real = out["real"]["non_plant"]["all"]
    assert real["photos"] == 3 and out["software_made"]["non_plant"]["all"]["photos"] == 1
    assert [real[k]["k"] for k in ("disease_or_healthy_shown", "healthy_shown", "held_back", "refused")] == [1, 1, 1, 1]
    assert real["conclusion_allowed"] is False and set(out["real"]["non_plant"]["by_source"]) == {"S0", "S1"}


def test_report_measures_the_photo_check_and_wrong_labels(photos):
    pytest.importorskip("scipy")
    for r, q, p, t in zip(photos.rows, ("poor", "poor", "good", "good"), ("blur_whole", "shadow", "", ""), ("rust", "rust", "healthy", "rust")):
        r.update(kind="right_crop", judged_quality=q, problem=p, true_label=t, shows_a_plant="yes")
    out = E.report(photos.rows, _results(photos, [("REVIEW_REQUIRED", "rust", "BLURRY"), ("ACCEPTED", "healthy", ""),
                                                  ("REVIEW_REQUIRED", "healthy", "BLURRY"), ("ACCEPTED", "rust", "")]))["by_origin"]["real"]["right_crop"]["all"]
    check = out["photo_check"]
    assert (check["poor_photos_found"]["k"], check["good_photos_warned"]["k"]) == (1, 1) and check["found_by_problem"]["shadow"]["k"] == 0
    assert (out["wrong_label_shown"]["k"], out["sick_shown_as_healthy"]["k"], out["sick_shown_as_healthy"]["n"]) == (1, 1, 3)


def test_interval_is_exact_for_independent_photos_and_wider_for_photos_of_one_place():
    pytest.importorskip("scipy")
    independent, n = E.interval([True] + [False] * 99, list(range(100)))
    assert independent == [0.0003, 0.0545] and n == 100
    clustered, n = E.interval([True] * 10 + [False] * 90, [i // 10 for i in range(100)])
    assert n == pytest.approx(10, abs=0.2) and clustered[1] > 0.4


def test_run_and_table_must_match(photos):
    with pytest.raises(SystemExit, match="same photos"):
        E.report(photos.rows, _results(photos, [("ACCEPTED", "rust", "")] * 3))
