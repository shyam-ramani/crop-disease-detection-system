"""Scoring collected photos (ml/evaluation/evaluate_photo_set.py) uses V1's own answers and never opens a locked photo."""

import csv
import json
import os

import numpy as np
import pytest
import synthetic
import test_staging_trial  # noqa: F401  puts ml/evaluation on the path
from PIL import Image

import evaluate_photo_set as photo_set
import staging_trial as staging


@pytest.fixture
def manifest(tmp_path, v1_bundle, monkeypatch):
    original = staging.StagingEvaluator
    monkeypatch.setattr(staging, "StagingEvaluator", lambda version: original(version, models_dir=str(v1_bundle[0]), registry_path=str(v1_bundle[1])))
    monkeypatch.setattr(photo_set, "known_photos", lambda: (set(), []))
    (tmp_path / "photos").mkdir()
    noise = Image.fromarray(np.random.default_rng(1).integers(0, 255, (12, 12, 3), dtype=np.uint8))
    rows = []
    for n, crop in enumerate(("cotton", "groundnut")):
        (tmp_path / "photos" / f"{n}.png").write_bytes(synthetic.png(noise.resize((300, 300)) if n else synthetic.textured_image()))
        rows.append(dict.fromkeys(photo_set.COLUMNS, "x") | {
            "photo_id": f"P{n}", "path": f"photos/{n}.png", "kind": "non_plant", "category": "animals", "asked_crop": crop, "origin": "real", "place_id": str(n),
            "permission": "testing_only", "part": "development", "label_by_1": "A", "label_by_2": "B", "shows_a_plant": "no", "judged_quality": "", "problem": ""})

    def write(**changes):
        with open(tmp_path / "manifest.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, photo_set.COLUMNS)
            w.writeheader()
            w.writerows({**r, **changes} for r in rows)
        return str(tmp_path / "manifest.csv")

    return write


def test_answers_are_v1_answers_in_a_new_folder(manifest, tmp_path):
    target = photo_set.score(manifest(), str(tmp_path / "runs"))
    results = photo_set.read(os.path.join(target, "predictions.csv"))
    assert os.path.basename(target).startswith("photoset-") and {r["photo_group"] for r in results} == {"P0", "P1"}
    evaluator = staging.StagingEvaluator("v1")
    for r in results:
        with open(tmp_path / "photos" / f"{r['photo_group'][1]}.png", "rb") as f:
            direct = evaluator.predict(f.read(), r["photo_crop"])
        assert (r["label"], r["status"], float(r["confidence"])) == (direct["label"], direct["status"], direct["confidence"])
    with open(os.path.join(target, "run.json"), encoding="utf-8") as f:
        info = json.load(f)
    assert info["version"] == "v1" and info["manifest_sha256"]


def test_locked_or_incomplete_photos_are_not_scored(manifest, tmp_path):
    with pytest.raises(SystemExit, match="locked photos"):
        photo_set.score(manifest(part="locked"), str(tmp_path / "runs"))
    with pytest.raises(SystemExit, match="problems"):
        photo_set.score(manifest(permission=""), str(tmp_path / "runs"))
    assert not (tmp_path / "runs").exists()
