"""The offline rules must be the rules of the service, otherwise the comparison says nothing about the real app."""

import json
import os
import sys

import numpy as np
import pytest

from ml.experiments.e8_advanced_analysis.photos import ROOT
from ml.experiments.e9_prediction_quality.analyse import Part, answers, interval

sys.path.insert(0, os.path.join(ROOT, "ai-service"))
from app.core.decision import decide  # noqa: E402
from app.core.label_safety import safety_fields  # noqa: E402

QUALITY = {"blur_min_by_crop": {"cotton": 76.0, "groundnut": 58.0}, "luma_min": 35.0, "luma_max": 225.0}
WHY = {"named": ["ACCEPTED"], "two classes share": ["AMBIGUOUS"], "nothing clear": ["LOW_CONFIDENCE"], "photo quality": ["REVIEW_REQUIRED"],
       "unverified class": ["REVIEW_REQUIRED"]}


@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_offline_rules_give_the_status_of_the_service(crop):
    with open(os.path.join(ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        entry = json.load(f)["models"][crop]
    rng = np.random.default_rng(1)
    part = Part.__new__(Part)
    part.info = {"classes": {crop: entry["class_names"]}, "temperature": {crop: entry["temperature"]}}
    part.data = {f"logits_{crop}": rng.normal(0, 3, (400, 3, len(entry["class_names"]))), "quality": np.column_stack([rng.uniform(0, 900, 400), rng.uniform(10, 250, 400)])}
    names, conf, why = answers(part, crop, QUALITY)
    seen = set()
    for i in range(400):
        p = np.round(part.scores(crop)[i], 4)
        order = np.argsort(-p)
        top = [{"class": entry["class_names"][j], "confidence": float(p[j])} for j in order[:3]]
        sharp, light = part.data["quality"][i]
        warnings = (["BLURRY"] if sharp < QUALITY["blur_min_by_crop"][crop] else []) + (["TOO_DARK"] if light < 35 else ["OVEREXPOSED"] if light > 225 else [])
        status = decide(top, top[0]["confidence"] < entry["low_confidence_threshold"], warnings, bool(safety_fields(crop, top[0]["class"])))["prediction_status"]
        assert status in WHY[why[i]] and names[i] == top[0]["class"]
        seen.add(why[i])
    assert len(seen) == (5 if crop == "groundnut" else 4)


def test_saved_results_add_up_and_never_call_a_name_right_for_the_wrong_crop():
    with open(os.path.join(os.path.dirname(__file__), "results.json"), encoding="utf-8") as f:
        result = json.load(f)
    for row in result["preprocessing"]:
        live = row["live"]
        assert live["named_right"] + live["named_wrong"] + live["held_back"] == row["photos"]
        if live["right_class"] is None:
            assert live["named_right"] == 0


def test_interval_holds_the_share():
    low, high = interval(94, 123)
    assert low < 100 * 94 / 123 < high and interval(0, 0) is None
