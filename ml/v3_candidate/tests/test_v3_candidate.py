"""Checks of the V3 research experiment: clean splits, repeatable picture changes, and a decision that can hold back."""

import csv
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from PIL import Image

from ml.v3_candidate import data_sources as ds
from ml.v3_candidate import evaluate, train

TESTS = {"test_seen_source", "holdout_new_source", "external_test", "unknown_test", "two_condition_test", "other_crop_test", "non_leaf_test"}


@pytest.fixture(scope="module")
def manifest():
    with open(os.path.join(ds.HERE, "data", "dataset_manifest.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_no_photo_and_no_group_is_in_two_splits(manifest):
    for column in ("sha256", "source_group", "near_duplicate_group"):
        seen = defaultdict(set)
        for r in manifest:
            if r["split"] in TESTS | {"train", "val"} and r[column]:
                seen[r[column]].add("test" if r["split"] in TESTS else r["split"])
        assert all(len(v) == 1 for v in seen.values()), column


def test_diseases_kept_as_unknown_are_never_trained(manifest):
    learned = {(r["crop"], r["label"]) for r in manifest if r["split"] in ("train", "val")}
    assert not {label for _, label in learned} & {"web_blotch", "rosette_virus", "cercospora_leaf_spot", "grey_mildew", "leaf_enation", "two_conditions"}
    assert {train.class_name(r) for r in manifest if r["split"] in ("train", "val")} == set(train.CLASSES)


def test_test_only_sources_and_photos_without_licence_note(manifest):
    learned = {r["source"] for r in manifest if r["split"] in ("train", "val")}
    assert not learned & {"cotton_zenodo_17011709", "cotton_agml_6hm6pc3y43", "wikimedia_commons"} and not any("wheat" in s for s in learned)
    assert all(r["licence"] and r["licence_state"] and r["sha256"] and r["verification_status"].startswith("PUBLISHER_LABEL") for r in manifest)
    assert not any(r["in_x0_x1"] == "1" for r in manifest if r["source"] in ("cotton_cosev", "groundnut_zenodo_17053222"))


def test_split_of_v1_is_kept(manifest):
    for r in manifest:
        if r["old_split"] == "test":
            assert r["split"] not in ("train", "val")
        if r["split"] == "test_seen_source":
            assert r["old_split"] == "test"


def test_picture_changes_are_repeatable_and_leave_the_size():
    im = Image.fromarray(np.random.default_rng(0).integers(0, 255, (300, 256, 3), dtype=np.uint8))
    for kind in ("none", "light", "strong"):
        a, b = (np.asarray(train.change(im, kind, np.random.default_rng(5))) for _ in range(2))
        assert a.shape == (224, 224, 3) and (a == b).all()
    assert train.tensor(im.resize((224, 224))).flags["C_CONTIGUOUS"]


def test_batches_keep_the_order(tmp_path, monkeypatch):
    rows = []
    for i in range(11):
        Image.new("RGB", (8, 8), (i * 20, 0, 0)).save(tmp_path / f"{i}.png")
        rows.append({"file": str(tmp_path / f"{i}.png")})
    monkeypatch.setattr(train, "cached", lambda r: r["file"])
    with ThreadPoolExecutor(3) as pool:
        got = [(x, ids) for x, ids in train.batches(rows, list(range(10, -1, -1)), 2, "none", 0, pool)]
    assert [i for _, ids in got for i in ids] == list(range(10, -1, -1))
    red = np.concatenate([x[:, 0, 0, 0].numpy() for x, _ in got])
    assert (np.diff(red) < 0).all()


def test_v3_holds_back_when_the_picture_belongs_to_the_other_crop():
    system = evaluate.V3()
    system.limits = {c: {"confidence": 0.7, "crop_share": 0.5, "energy": 0.0} for c in evaluate.CROPS}
    z = np.full((3, 18), -5.0)
    z[0, 2], z[1, 12], z[2, 17] = 9, 9, 9  # cotton curl virus, healthy groundnut, other crop
    cotton, groundnut = (system.scores({"joint": z}, c) for c in evaluate.CROPS)
    assert system.accept(cotton, "cotton").tolist() == [True, False, False]
    assert system.accept(groundnut, "groundnut").tolist() == [False, True, False]
    assert train.COTTON[cotton["pred"][0]] == "curl_virus" and train.GROUNDNUT[groundnut["pred"][1]] == "healthy"


def test_limit_search_never_goes_below_the_fixed_floor_and_reacts_to_errors():
    c, w = np.array([0.55, 0.65, 0.95, 0.96]), np.ones(4)
    assert evaluate.lowest_safe_limit(c, np.array([True] * 4), w) == 0.5
    assert evaluate.lowest_safe_limit(c, np.array([False, False, True, True]), w) == pytest.approx(0.66)


def test_counting_of_wrong_accepted_names():
    names = ["healthy", "rust"]
    s = {"pred": np.array([0, 1, 1, 0]), "confidence": np.array([0.9, 0.9, 0.4, 0.8])}
    rows = [{"source": "a", "blur": "500"}] * 4
    r = evaluate.known_result(names, s, np.array([True, True, False, True]), np.array([0, 0, 1, 1]), rows)
    assert (r["accepted_right"], r["accepted_wrong"], r["right_but_held_back"]) == (1, 2, 1)
    assert r["healthy_named_as_disease_accepted"] == 0.5 and r["disease_named_as_healthy_accepted"] == 0.5


def test_v3_input_step_is_the_one_of_the_training_copies(manifest):
    from ml.v3_candidate import prepare_tests
    some = [r for r in manifest if r["split"] in ("holdout_new_source", "external_test")][::200]
    for r in some:
        if not os.path.exists(train.cached(r)):
            pytest.skip("photo copies are not on this computer")
        assert (np.asarray(prepare_tests.v3_input(ds.open_photo(r["original_path"]))) == np.asarray(prepare_tests.v3_photo(r))).all()


def test_candidate_is_registered_for_review_only():
    path = os.path.join(ds.HERE, "candidate_registry.json")
    if not os.path.exists(path):
        pytest.skip("not registered yet")
    with open(path, encoding="utf-8") as f:
        entry = json.load(f)["candidates"][0]
    assert entry["status"] == "REVIEW_REQUIRED" and entry["used_by_the_service"] is False
    with open(os.path.join(ds.ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        assert "v3" not in f.read().lower()


def test_review_queue_has_no_decision_yet_and_every_photo_is_listed(manifest):
    with open(os.path.join(ds.HERE, "data", "review_queue.csv"), encoding="utf-8") as f:
        queue = list(csv.DictReader(f))
    assert len(queue) == Counter(r["split"] for r in manifest)["review"] and not any(r["decision"] or r["reviewer"] for r in queue)
