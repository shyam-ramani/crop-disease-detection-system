"""ml/.venv/Scripts/python.exe -m pytest ml/experiments/v3_shared_x3/test_x3.py -p no:cacheprovider -q"""

import json
import os
import random
import re
from collections import Counter

import numpy as np
import pytest
from PIL import Image

from ml.experiments.v3_shared_x3 import manifests, review, split
from ml.experiments.v3_shared_x3.audit_files import HERE, MANIFEST
from ml.v3_candidate import data_sources as ds

DATA = "ml/experiments/v3_shared_x3/data/"
TRAIN, TEST, OUT = (ds.rows(DATA + n) for n in ("train_val_manifest.csv", "locked_test_manifest.csv", "left_out_manifest.csv"))
ALL = TRAIN + TEST + OUT


def of(role):
    return [r for r in ALL if r["role"] == role]


def test_every_photo_has_one_place_and_the_publisher_label():
    source = {r["image_id"]: r for r in ds.rows(MANIFEST)}
    assert len(ALL) == len(source) == len({r["image_id"] for r in ALL})
    assert all((r["label"], r["crop"], r["sha256"]) == tuple(source[r["image_id"]][k] for k in ("label", "crop", "sha256")) for r in ALL)


def test_manifests_match_their_hashes():
    for name in ("train_val_manifest.csv", "locked_test_manifest.csv", "left_out_manifest.csv"):
        assert manifests._rows(name)


@pytest.mark.parametrize("a,b", [("train", "val"), ("train", "familiar_test"), ("train", "unseen_test"), ("val", "familiar_test"), ("val", "unseen_test"), ("train", "unknown_test"), ("train", "two_condition_test")])
def test_parts_share_no_file_group_or_shooting_unit(a, b):
    for key in (lambda r: r["sha256"], lambda r: r["source_group"], lambda r: (r["source"], r["unit"]) if r["unit"] else None):
        shared = {key(r) for r in of(a)} & {key(r) for r in of(b)} - {None}
        if (a, b) == ("train", "unknown_test"):
            shared = {s for s in shared if s in {key(r) for r in of(b) if r["why"] != "disputed_label_familiar_place"}}
        assert not shared


def test_unseen_collections_are_nowhere_in_training():
    assert not {r["source"] for r in TRAIN} & {r["source"] for r in of("unseen_test")}


def test_sar_days_stay_whole():
    day = {1: 0, 2: 20, 3: 85, 4: 85, 5: 97, 6: 97}
    seen = {role: {day[int(r["unit"][-2:])] for r in of(role) if r["source"] == split.SAR} for role in ("train", "val", "familiar_test")}
    assert seen == {"train": {20, 97}, "val": {0}, "familiar_test": {85}}


def test_ripon_blocks_have_a_gap():
    rows = [{"image_id": str(k), "label": "a", "number_in_name": str(k)} for k in range(1, 201)]
    got = split.blocks_of_ripon(rows)
    order = [got[str(k)] for k in range(1, 201)]
    assert [k for k, prev in zip(order, [None, *order]) if k != prev] == ["train", "gap", "val", "gap", "familiar_test"]
    assert order.count("gap") == 2 * split.BUFFER


def test_doubtful_labels_are_in_no_list():
    used = {(r["crop"], r["label"]) for r in TRAIN}
    assert not used & (set(split.AMBIGUOUS) | split.DISPUTED)
    assert not {r["source_group"] for r in of("review_first")} & {r["source_group"] for r in TRAIN + TEST}


def test_class_map_is_unique_and_fits_the_lists():
    with open(os.path.join(HERE, "data", "class_map.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    assert [c["output"] for c in classes] == list(range(16)) and len({c["class_id"] for c in classes}) == 16
    assert Counter(c["crop"] for c in classes) == {"cotton": 10, "groundnut": 6}
    assert [c["class_id"] for c in classes if c["category"] == "healthy"] == ["cotton/healthy", "groundnut/healthy"]
    index = {c["class_id"]: str(c["output"]) for c in classes}
    assert all(r["output"] == index[f"{r['crop']}/{r['label']}"] for r in TRAIN)


def test_folds_leave_whole_collections_out():
    for fold, away in (("D1", {split.SAR, split.G2}), ("D2", {split.RIPON, split.G1})):
        assert {r["source"] for r in TRAIN if r[fold] == "dev_test"} == away
        assert not {r["source"] for r in TRAIN if r[fold] in ("train", "val")} & away


def test_likeness_limit_holds_between_parts():
    path = os.path.join(HERE, "cache", "features.npy")
    if not os.path.exists(path):
        pytest.skip("picture features are not on this computer")
    x = np.load(path).astype(np.float32)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    place = {r["image_id"]: k for k, r in enumerate(ds.rows(MANIFEST))}
    at = {role: x[[place[r["image_id"]] for r in of(role)]] for role in ("train", "val", "familiar_test", "unseen_test")}
    for a, b in (("train", "val"), ("train", "familiar_test"), ("train", "unseen_test"), ("val", "familiar_test"), ("val", "unseen_test")):
        assert float((at[a] @ at[b].T).max()) < split.LINK


def test_training_is_refused_without_approval_and_tests_without_a_choice(tmp_path):
    assert manifests.plan()["status"] == "CONDITIONALLY_APPROVED_RESEARCH_ONLY"  # the conditions are open, so training stays closed
    with pytest.raises(manifests.Refused):
        manifests.training_rows()
    train, val, dev = manifests.training_rows("D1", {"status": "APPROVED"})
    assert train and val and dev
    choice = tmp_path / "choice.json"
    with pytest.raises(manifests.Refused):
        manifests.locked_rows(choice)
    choice.write_text('{"experiment": "X3-A"}')
    with pytest.raises(manifests.Refused):
        manifests.locked_rows(choice)


def test_a_changed_manifest_is_refused(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    for n in ("manifest_hashes.json", "train_val_manifest.csv"):
        with open(os.path.join(HERE, "data", n), "rb") as f:
            (tmp_path / "data" / n).write_bytes(f.read() + (b"x" if n.endswith("csv") else b""))
    monkeypatch.setattr(manifests, "HERE", str(tmp_path))
    with pytest.raises(manifests.Refused):
        manifests._rows("train_val_manifest.csv")


def test_split_never_overwrites():
    with pytest.raises(SystemExit):
        split.main()


def test_each_experiment_changes_one_thing():
    p = manifests.plan()
    assert all(len(e["changes"]) == (name != "X3-A") and set(e["changes"]) <= set(p["shared"]) for name, e in p["experiments"].items())


def test_committed_files_name_no_photo_file():
    names = {r["original_filename"] for r in ds.rows(MANIFEST) if not r["original_filename"].split(".")[0].isdigit()}
    for f in os.listdir(os.path.join(HERE, "data")):
        with open(os.path.join(HERE, "data", f), encoding="utf-8") as g:
            assert not names & set(re.split(r'[,"\n]', g.read())), f


GOOD = {"crop": "cotton", "status": "diseased_or_damaged", "disease": "rust", "confidence": "low", "photo_quality": "good_enough", "note": ""}


@pytest.mark.parametrize("change,want", [({}, "TEAM_AGREED"), ({"confidence": "high"}, "TEAM_AGREED"), ({"disease": "web_blotch"}, "UNRESOLVED"), ({"crop": "groundnut"}, "UNRESOLVED"),
                                         ({"disease": "cannot_determine"}, "CANNOT_DETERMINE"), ({"photo_quality": "not_good_enough"}, "CANNOT_DETERMINE"), ({"disease": ""}, "NOT_FINISHED")])
def test_outcomes(change, want):
    assert review.outcome(GOOD, {**GOOD, **change}) == review.outcome({**GOOD, **change}, GOOD) == want


def test_answers_that_contradict_themselves_are_reported():
    assert not review.problem(GOOD)
    assert review.problem({**GOOD, "status": "healthy"}) and review.problem({**GOOD, "disease": "none_healthy"}) and review.problem({**GOOD, "crop": "banana"})


def test_package_is_blind_and_results_change_no_label(tmp_path, monkeypatch):
    rows = [r for r in ds.rows(MANIFEST) if r["source"] == split.SAR][:4]
    monkeypatch.setattr(review, "choose", lambda rng: [(r, "random_comparison") for r in rows])
    package, key = tmp_path / "package", tmp_path / "key"
    review.build(package, key, random.Random(1))
    for member in review.MEMBERS:
        text = (package / member / "START_HERE.html").read_text(encoding="utf-8")
        assert not any(w in text for w in ("random_comparison", "v3_0", "mendeley", rows[0]["original_filename"]))
        for p in (package / member / "photos").iterdir():
            with Image.open(p) as im:
                assert not im.getexif() and max(im.size) <= review.SIDE and re.fullmatch(r"[AB]\d{3}\.jpg", p.name)
    with pytest.raises(SystemExit):
        review.build(package, key)
    with pytest.raises(SystemExit, match="not finished"):
        review.results(package, key, tmp_path / "report")
    for member in review.MEMBERS:
        codes = [k["case_id"] for k in review.table(key / "case_key.csv") if k["member"] == member]
        review.table(package / member / "answers.csv", [{"case_id": c, **GOOD} for c in codes], review.FIELDS)
    got = review.results(package, key, tmp_path / "report")
    assert got["outcomes"] == {"TEAM_AGREED": 4} and got["labels_changed"] == 0
    assert {(r["expert_verified"], r["approved_for_training"]) for r in review.table(tmp_path / "report" / "team_review.csv")} == {("no", "no")}


def test_package_inside_git_is_refused():
    with pytest.raises(SystemExit):
        review.build(os.path.join(HERE, "package"), os.path.join(HERE, "key"))
    assert not os.path.exists(os.path.join(HERE, "package"))
