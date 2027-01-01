"""Checks of the evaluation itself. Run after run_models.py and analyse.py:

    ml/.venv/Scripts/python.exe -m pytest docs/ai-audit/model-improvement/scripts/test_scripts.py -p no:cacheprovider -q
"""

import csv
import glob
import json
import os
import re
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyse  # noqa: E402
import run_models  # noqa: E402

METRICS = analyse.METRICS


@pytest.fixture(scope="module")
def raw():
    return dict(np.load(os.path.join(METRICS, "raw_base.npz")))


@pytest.fixture(scope="module")
def metrics():
    with open(os.path.join(METRICS, "metrics.json"), encoding="utf-8") as f:
        return json.load(f)


def table(name):
    with open(os.path.join(METRICS, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("crop", analyse.CROPS)
def test_v1_scores_and_status_are_those_of_the_real_service(raw, crop):
    from app.core.decision import decide
    from app.services.quality import quality_warnings
    from ml.inference import load_cotton_predictor, load_groundnut_predictor
    predictor = (load_cotton_predictor if crop == "cotton" else load_groundnut_predictor)("cpu")
    rows, rng = analyse.manifest(), np.random.default_rng(5)
    for i in rng.choice(len(raw["ids"]), 25, replace=False):
        photo = run_models.ds.open_photo(rows[raw["ids"][i]]["original_path"])
        real = predictor.predict(photo)
        names, p, status = analyse.v1_answers(raw[f"v1_{crop}"][[i]], crop, raw["quality"][[i]])
        assert names[p[0].argmax()] == real["predicted_class"]
        assert abs(p[0].max() - real["confidence"]) < 0.003  # graphics card against processor
        unverified = crop == "groundnut" and real["predicted_class"] == "rosette_virus"
        answer = decide(real["top_3"], real["low_confidence"], quality_warnings(photo, crop, analyse.QUALITY), unverified)
        assert answer["prediction_status"] == status[0]


def test_results_match_the_earlier_reports(metrics):
    r = metrics["results"]
    v1 = {c: r[c]["known sources, complete V1 test set"]["V1"] for c in analyse.CROPS}
    assert (v1["cotton"]["accepted_right"], v1["cotton"]["accepted_wrong"], v1["cotton"]["photos"]) == (462, 7, 492)
    assert (v1["groundnut"]["accepted_right"], v1["groundnut"]["accepted_wrong"], v1["groundnut"]["photos"]) == (601, 39, 712)
    with open(os.path.join(analyse.ROOT, "ml", "v3_candidate", "results", "evaluation.json"), encoding="utf-8") as f:
        old = json.load(f)["systems"]["V3 X2"]
    for crop in analyse.CROPS:
        a, b = old[f"familiar sources | asked as {crop}"], r[crop]["known sources"]["V3 X2"]
        assert (a["photos"], a["accepted_right"], a["accepted_wrong"]) == (b["photos"], b["accepted_right"], b["accepted_wrong"])


def test_the_counts_of_every_result_add_up(metrics):
    for crop in metrics["results"].values():
        for group in crop.values():
            for r in group.values():
                if "right" in r:
                    assert r["right"] + r["wrong"] == r["photos"] == r["accepted"] + sum(r["held_by_status"].values())
                    assert r["accepted_right"] + r["right_but_held"] == r["right"] and r["accepted_right"] + r["accepted_wrong"] == r["accepted"]
                    assert sum(map(sum, r["confusion"]["rows_are_labels"])) == r["photos"]
                    assert sum(b["photos"] for b in r["calibration"]["buckets"].values()) == r["photos"]


def test_no_model_is_tested_on_photos_it_learned():
    rows = analyse.manifest()
    for r in table("predictions.csv"):
        assert not analyse.seen_by(r["model"], rows[r["sample_id"]])


def test_result_files_hold_no_file_names_or_camera_data():
    names = {os.path.splitext(r["original_filename"])[0] for r in analyse.manifest().values() if len(r["original_filename"]) > 9}
    for path in glob.glob(os.path.join(METRICS, "*.csv")) + glob.glob(os.path.join(METRICS, "*.json")):
        if os.path.basename(path) == "models.csv":
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        assert not re.search(r"\.(jpe?g|png|webp)\b", text, re.I) and not re.search(r"\b20[12]\d:[01]\d:", text), path
        assert not names & set(re.split(r'[,"\s]+', text)), path


def test_software_damage_does_what_its_name_says():
    from PIL import Image
    a = Image.fromarray(np.random.default_rng(0).integers(0, 255, (200, 300, 3), np.uint8))
    white = np.asarray(run_models.cover(Image.new("RGB", (200, 200), "white"), 0.25))[..., 0]
    assert abs((white == 116).mean() - 0.25) < 0.01
    outer = np.asarray(run_models.cover(Image.new("RGB", (200, 200), "white"), 0.64))[..., 0]
    assert abs((outer == 255).mean() - 0.36) < 0.01
    inner = np.asarray(run_models.cover(Image.new("RGB", (200, 200), "white"), 0.64, False))[..., 0]
    assert abs((inner == 255).mean() - 0.36) < 0.01
    assert run_models.middle(a, 0.8).size == (240, 160) and run_models.letterbox(a).size == (300, 300) and min(run_models.shrink(a, 100).size) == 100
    assert abs(np.asarray(run_models.light(a, 0.5), float).mean() / np.asarray(a, float).mean() - 0.5) < 0.01
