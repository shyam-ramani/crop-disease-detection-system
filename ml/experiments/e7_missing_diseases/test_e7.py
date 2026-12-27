"""E7: data integrity, separation from V1/V2, safe loading and status rules."""

import copy
import hashlib
import json
import os
from collections import defaultdict

import numpy as np
import pytest
from PIL import Image

from ml.experiments.e7_missing_diseases import common as C
from ml.experiments.e7_missing_diseases import predict_e7 as P
from ml.experiments.e7_missing_diseases import prepare_e7 as D
from ml.experiments.e7_missing_diseases.evaluate_e7 import read

ENTRY = P.load_registry()["models"][0]
CLASSES = [ENTRY["class_map"][str(i)] for i in range(len(ENTRY["class_map"]))]
needs_weights = pytest.mark.skipif(not os.path.isfile(os.path.join(C.REPO_ROOT, ENTRY["checkpoint"])),
                                   reason="BLOCKED: experimental checkpoint is not on this machine")


def summary():
    with open(os.path.join(C.DATA_DIR, "e7_dataset_summary.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(params=sorted(C.DATASETS))
def dataset(request):
    return request.param, read(C.manifest_path(request.param))


def test_manifest_matches_the_recorded_hash(dataset):
    name, _ = dataset
    # Hash with LF endings, so a Windows checkout that converts line endings still matches.
    with open(C.manifest_path(name), "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == summary()["datasets"][name]["manifest_sha256"]


def test_no_leaf_group_or_file_crosses_a_split(dataset):
    places = defaultdict(set)
    hashes = defaultdict(int)
    for r in (r for r in dataset[1] if r["status"] == "ok"):
        assert r["split"] in ("dev", "holdout")
        places[r["group_id"]].add((r["split"], r["fold"]))
        hashes[r["sha256"]] += 1
    assert all(len(p) == 1 for p in places.values())
    assert max(hashes.values()) == 1


def test_unusable_rows_are_outside_every_split(dataset):
    assert all(not r["split"] and r["fold"] == "" for r in dataset[1] if r["status"] != "ok")


def test_folder_names_map_to_known_classes(dataset):
    name, rows = dataset
    assert all(C.DATASETS[name]["classes"][r["original_class"]] == r["unified_class"] for r in rows)


def test_recorded_decisions_follow_the_gate(dataset):
    name, rows = dataset
    assert D.class_gate(rows, C.DATASETS[name]["new_classes"]) == summary()["datasets"][name]["classes"]


def test_blocked_classes_are_not_in_the_trained_model():
    decisions = summary()["datasets"][ENTRY["dataset"]]["classes"]
    assert set(CLASSES) == {c for c, v in decisions.items() if v["decision"] == "TRAINABLE_EXPERIMENTAL"}


def test_duplicates_and_label_conflicts_are_removed():
    def row(path, sha, cls):
        return {"path": path, "sha256": sha, "unified_class": cls, "status": "ok"}
    rows = [row("a", "1", "x"), row("b", "1", "x"), row("c", "2", "x"), row("d", "2", "y")]
    D.quarantine_and_dedupe(rows)
    assert [r["status"] for r in rows] == ["ok", "excluded_exact_duplicate"] + ["quarantined_label_conflict"] * 2


def test_damaged_and_tiny_images_are_excluded(tmp_path):
    bad, small = tmp_path / "bad.jpg", tmp_path / "small.jpg"
    bad.write_bytes(b"not an image")
    Image.new("RGB", (100, 300)).save(small)
    assert D.inspect(str(bad))["status"].startswith("excluded_corrupt")
    assert D.inspect(str(small))["status"] == "excluded_low_resolution"


def test_registry_is_separate_and_unapproved():
    registry = P.load_registry()
    assert registry["auto_promotion"] is False
    assert all(m["approval"]["state"] == "not_approved" and m["approval"]["approved_by"] is None for m in registry["models"])
    assert all(m["checkpoint"].startswith("ml/models/experimental/") for m in registry["models"])
    for folder, _, names in os.walk(os.path.join(C.REPO_ROOT, "ai-service", "app")):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                assert "e7_missing_diseases" not in f.read()
    with open(os.path.join(C.REPO_ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        assert "e7" not in f.read()


def test_model_is_labelled_kenyan_and_cannot_be_promoted_by_accident():
    assert ENTRY["geographic_domain"] == "Kenya" and ENTRY["not_approved_reasons"]
    assert ENTRY["approved_for_india"] is False and ENTRY["production_selectable"] is False
    hashes = {h for m in P.load_registry()["models"] for h in (m["checkpoint_sha256"], m["novelty"]["reference_sha256"])}
    service_files = [os.path.join(C.REPO_ROOT, "ai-service", "model_registry.json")]
    for folder, _, names in os.walk(os.path.join(C.REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")):
        service_files += [os.path.join(folder, n) for n in names if n.endswith(".json")]
    assert len(service_files) > 1
    for path in service_files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        assert "web_blotch" not in text and not any(h in text for h in hashes), path


@pytest.mark.parametrize("probs,distance,status", [
    ([.9, .02, .03, .03, .02], .1, "RECOGNISED_DISEASE"),
    ([.02, .9, .03, .03, .02], .1, "HEALTHY"),
    ([.6, .1, .1, .1, .1], .1, "LOW_CONFIDENCE"),
    ([.9, .02, .03, .03, .02], .5, "UNKNOWN_CONDITION"),
])
def test_status_rules(probs, distance, status):
    out = P.decide(np.array(probs), CLASSES, distance, .2)
    assert out["status"] == status and status in P.STATUSES
    assert (out["predicted_class"] is None) == (status in ("LOW_CONFIDENCE", "UNKNOWN_CONDITION"))


@pytest.mark.parametrize("result,status", [
    ({"status": "REJECTED_QUALITY"}, "QUALITY_FAILURE"),
    ({"status": "REJECTED_NON_PLANT"}, "NON_PLANT"),
    ({"status": "INTERNAL_ERROR"}, "MODEL_UNAVAILABLE"),
    ({"status": "ACCEPTED", "detected_crop": "cotton_leaf"}, "WRONG_OR_UNCLEAR_CROP"),
    ({"status": "ACCEPTED", "detected_crop": None}, "WRONG_OR_UNCLEAR_CROP"),
    ({"status": "ACCEPTED", "detected_crop": "groundnut_leaf"}, None),
])
def test_existing_checks_run_first(result, status):
    assert P.gate_status(result) == status


def test_missing_checkpoint_fails_closed():
    with pytest.raises(P.ModelUnavailable):
        P.load_model({**ENTRY, "checkpoint": "ml/models/experimental/none.pt"})


@needs_weights
def test_experimental_model_loads_with_its_class_order():
    assert P.load_model(ENTRY)[1] == CLASSES


@needs_weights
@pytest.mark.parametrize("field,value", [("checkpoint_sha256", "0" * 64), ("class_map", {"0": "web_blotch", "1": "healthy"})])
def test_mismatched_checkpoint_is_refused(field, value):
    entry = copy.deepcopy(ENTRY)
    entry[field] = value
    with pytest.raises(P.ModelUnavailable):
        P.load_model(entry)
