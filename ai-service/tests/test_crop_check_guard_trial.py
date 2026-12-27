"""The staging-only experiment "crop check, then V1" (ml/evaluation/crop_check_guard_trial.py).

Untrained bundles are used unless a test needs the trained models, so every decision can be chosen by the test.
"""

import csv
import dataclasses
import os
import re

import pytest
import synthetic
from test_mpo_images import mpo
from test_staging_trial import _hashes, _state

from app.core.config import Settings
from app.main import app
from app.services.reliability_manager import ReliabilityManager

import crop_check_guard_trial as guard  # test_staging_trial puts ml/evaluation on the path
import staging_trial as staging

PHOTO = synthetic.png(synthetic.textured_image())
CLASSES = ["cotton_leaf", "groundnut_leaf", "other_crop_leaf", "non_plant"]


@pytest.fixture
def trial(v1_bundle, v2_bundle):
    return guard.GuardTrial(str(v1_bundle[0]), str(v1_bundle[1]), v2_bundle)


@pytest.fixture
def v1_calls(trial, monkeypatch):
    """Records each time V1 is really asked, below the experiment's own code."""
    calls = []
    for crop, predictor in trial.v1.manager.predictors.items():
        original = predictor.predict
        monkeypatch.setattr(predictor, "predict", lambda *a, _o=original, _c=crop, **k: calls.append(_c) or _o(*a, **k))
    return calls


def see(trial, *names, value=10.0):
    synthetic.set_logits(trial.guard.manager.gate_model, [value if c in names else 0.0 for c in CLASSES])


def photo(kind="genuine", crop="cotton", truth="", true_crop=None, label_status="published"):
    sample = staging.Sample("test", crop, truth=truth, raw=PHOTO)
    return guard.Photo("test", sample, kind, true_crop or crop, label_status)


def judged(trial, item):
    return guard.run(trial, [item], 1)[0]


# 1 and 2
@pytest.mark.parametrize("crop", staging.CROPS)
def test_an_accepted_crop_gets_the_normal_v1_answer(trial, v1_calls, crop):
    see(trial, f"{crop}_leaf")
    result = trial.compare(PHOTO, crop)
    assert result["b"]["guard_status"] == "ACCEPTED" and result["b"]["v1_ran"] is True
    assert v1_calls == [crop, crop]  # once for each pipeline
    alone = trial.v1.predict(PHOTO, crop)
    for key in ("status", "label", "confidence"):
        assert result["a"][key] == result["b"][key] == alone[key]
    assert result["b"]["named"] == alone["shown"]


# 3, 4 and 5
@pytest.mark.parametrize("crop, seen, status", [
    ("cotton", ["other_crop_leaf"], "REJECTED_UNSUPPORTED_CROP"),
    ("cotton", ["groundnut_leaf"], "REJECTED_UNSUPPORTED_CROP"),
    ("groundnut", ["cotton_leaf"], "REJECTED_UNSUPPORTED_CROP"),
    ("groundnut", ["non_plant"], "REJECTED_NON_PLANT"),
    ("cotton", ["cotton_leaf", "groundnut_leaf"], "REJECTED_LOW_GATE_MARGIN"),
])
def test_v1_does_not_run_after_a_rejection(trial, v1_calls, crop, seen, status):
    see(trial, *seen)
    result = trial.compare(PHOTO, crop)
    assert result["b"]["guard_status"] == status and result["b"]["status"] == "REJECTED"
    assert result["b"]["v1_ran"] is False and not {"label", "named", "confidence"} & result["b"].keys()
    assert v1_calls == [crop]  # only the baseline
    assert result["a"]["label"]  # V1 alone does name something
    row = judged(trial, photo("wrong_photo", crop, true_crop="other"))
    assert (row["guard_decision"], row["a_judged"], row["b_judged"]) == ("correctly_rejected", "wrong", "no_label")


# 6
@pytest.mark.parametrize("kind", ["genuine", "unknown_disease"])
def test_a_rejected_real_crop_photo_is_a_false_rejection(trial, kind):
    see(trial, "other_crop_leaf")
    row = judged(trial, photo(kind, truth="alternaria_leaf_spot"))
    assert row["guard_decision"] == "falsely_rejected" and row["b_judged"] == "no_label" and row["v1_ran"] is False


# 7
@pytest.mark.parametrize("failure", ["exception", "nan"])
def test_a_failing_crop_check_names_nothing_and_is_recorded(trial, v1_calls, monkeypatch, failure):
    if failure == "nan":
        see(trial, "cotton_leaf", value=float("nan"))
    else:
        def broken(_):
            raise RuntimeError("private detail")
        monkeypatch.setattr(trial.guard.manager, "_gate_probs", broken)
    row = judged(trial, photo(truth="alternaria_leaf_spot"))
    assert row["guard_status"] == row["b_status"] == "GUARD_ERROR" and row["guard_error"] in ("RuntimeError", "ValueError")
    assert row["guard_decision"] == "not_judged" and row["b_judged"] == "no_label" and not row["b_named"]
    assert v1_calls == ["cotton"] and "private detail" not in str(row)


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_a_damaged_crop_check_stops_the_experiment(v1_bundle, v2_bundle, damage):
    path = os.path.join(v2_bundle, "checkpoints", "mobilenet_v3_small_gate_weighted_best.pt")
    if damage == "missing":
        os.remove(path)
    else:
        with open(path, "ab") as f:
            f.write(b"x")
    with pytest.raises(staging.StagingError, match="crop check cannot be evaluated"):
        guard.GuardTrial(str(v1_bundle[0]), str(v1_bundle[1]), v2_bundle)


# 8
def test_a_v1_failure_after_acceptance_is_recorded_and_never_correct(trial, monkeypatch):
    see(trial, "cotton_leaf")

    def broken(*_, **__):
        raise RuntimeError("private detail")
    monkeypatch.setattr(trial.v1.manager.predictors["cotton"], "predict", broken)
    row = judged(trial, photo(truth="alternaria_leaf_spot"))
    assert row["guard_status"] == "ACCEPTED" and row["v1_ran"] is True
    assert row["a_status"] == row["b_status"] == "V1_ERROR" and row["b_judged"] == "no_label" and row["b_label"] is None


# 9
def test_v2_disease_models_are_never_loaded_or_asked(trial, monkeypatch):
    def forbidden(*_, **__):
        raise AssertionError("V2's disease model was used")
    for name in ("load_all", "predict", "_disease_and_ood_forward"):
        monkeypatch.setattr(ReliabilityManager, name, forbidden)
    manager = trial.guard.manager
    assert not (manager.disease_models or manager.disease_cfgs or manager.ood_arrays) and manager.ready is False
    # V1 and V2 bundles both answer class 0, so V1 is given another class to tell them apart.
    predictor = trial.v1.manager.predictors["cotton"]
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 3))
    see(trial, "cotton_leaf")
    result = trial.compare(PHOTO, "cotton")["b"]
    assert result["status"] != "V1_ERROR" and result["label"] == predictor.class_names[3]
    assert not any("cotton_e3a" in p or "groundnut_e4" in p for p in trial.v1.fingerprint)


# 10
def test_the_service_still_answers_with_v1_and_has_no_guard(trial, v1_client, monkeypatch):
    monkeypatch.delenv("ENABLE_V2_RELIABILITY_PIPELINE", raising=False)
    see(trial, "other_crop_leaf")
    assert trial.compare(PHOTO, "cotton")["b"]["status"] == "REJECTED"
    upload = {"file": ("x.png", PHOTO, "image/png")}
    body = v1_client.post("/predict/cotton", files=upload).json()
    assert (body["model_name"], body["model_version"]) == ("cotton_efficientnet_b0", "1.0.0") and body["predicted_class"]
    assert "guard" not in str(body) and v1_client.post("/v2/predict/cotton", files=upload).json()["error_code"] == "V2_DISABLED"
    assert Settings().enable_v2_reliability_pipeline is False and app.state.reliability_manager is None
    for root, _, names in os.walk(os.path.join(staging._AI_SERVICE, "app")):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                assert "crop_check_guard" not in f.read(), name


# 11
def test_nothing_is_changed_by_a_run(trial, v1_bundle, v2_bundle, tmp_path):
    folders = (v1_bundle[0], v2_bundle, os.path.dirname(v1_bundle[1]))
    before = _hashes(*folders)
    weights = _state(trial.v1), _gate_state(trial)
    limits = trial.guard.manager.tau_conf, trial.guard.manager.tau_margin
    rows = guard.run(trial, [photo(crop=c) for c in staging.CROPS], 2)
    target = staging.save(trial.v1, rows, {}, str(tmp_path / "runs"))
    assert {p: h for p, h in _hashes(*folders).items() if not p.startswith(target)} == before
    assert (_state(trial.v1), _gate_state(trial)) == weights
    config = synthetic.read_json(os.path.join(v2_bundle, staging.GATE_CONFIG))
    assert limits == (trial.guard.manager.tau_conf, trial.guard.manager.tau_margin) == (
        config["abstention_threshold"], config["abstention_margin_threshold"]) == (0.0, 0.3)


def _gate_state(trial):
    return [t.numpy().tobytes() for t in trial.guard.manager.gate_model.state_dict().values()]


def test_a_crop_check_file_that_changes_during_a_run_makes_it_invalid(trial, v2_bundle, tmp_path):
    with open(os.path.join(v2_bundle, staging.GATE_CONFIG), "a") as f:
        f.write(" ")
    with pytest.raises(staging.StagingError, match="changed during the run"):
        staging.save(trial.v1, [], {}, str(tmp_path / "runs"))


# 12
def test_both_pipelines_get_the_same_decoded_photo(trial, monkeypatch):
    seen = {"a": [], "b": []}
    monkeypatch.setattr(trial, "ask_v1", lambda rgb, crop: seen["a"].append(rgb) or {"status": "ACCEPTED", "label": "x"})
    monkeypatch.setattr(trial, "guarded", lambda rgb, crop: seen["b"].append(rgb) or {"guard_status": "REJECTED_NON_PLANT", "v1_ran": False, "status": "REJECTED"})
    photos = [photo(crop=c) for c in staging.CROPS]
    rows = guard.run(trial, photos, 1)
    assert len(rows) == len(seen["a"]) == len(seen["b"]) == 2 and all(a is b for a, b in zip(seen["a"], seen["b"]))


def test_a_refused_photo_is_refused_in_both_pipelines(trial, v1_calls):
    result = trial.compare(b"not a photo", "cotton")
    assert result["a"]["status"] == result["b"]["status"] == "REFUSED" and result["b"]["v1_ran"] is False and not v1_calls


def test_camera_files_go_through_both_pipelines(trial):
    see(trial, "cotton_leaf")
    result = trial.compare(mpo(synthetic.textured_image(), synthetic.textured_image((64, 64))), "cotton")
    assert result["format"] == "MPO" and result["a"]["label"] == result["b"]["label"]


# 13
def test_a_repeated_run_gives_the_same_rows(trial, tmp_path):
    photos = [photo(crop=c) for c in staging.CROPS] * 3
    rows = guard.run(trial, photos, 1)
    assert guard.run(trial, photos, 4) == rows
    target = staging.save(trial.v1, rows, {}, str(tmp_path / "runs"))
    with open(os.path.join(target, "predictions.csv"), encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 6
    with pytest.raises(FileExistsError):
        staging.save(trial.v1, rows, {}, str(tmp_path / "runs"))


# 14
def test_missing_uncertain_and_unknown_labels_are_not_counted_as_correct(trial):
    see(trial, "cotton_leaf")
    label = trial.compare(PHOTO, "cotton")["a"]["label"]
    assert judged(trial, photo(truth=label))["a_judged"] == "agrees"
    assert judged(trial, photo(truth=""))["a_judged"] == "differs"
    uncertain = judged(trial, photo(truth=label, label_status="uncertain"))
    assert uncertain["label_status"] == "uncertain"  # the summary keeps these apart
    for kind in ("unknown_disease", "wrong_photo"):
        assert judged(trial, photo(kind, truth=label))["a_judged"] == "wrong"


def test_rows_hold_no_file_name_or_folder(trial):
    item = photo()
    item.sample = dataclasses.replace(item.sample, path="ml\\private\\someone.jpg")
    assert not re.search(r"private|someone", str(judged(trial, item)))


@pytest.mark.trained_weights
def test_the_guard_decides_like_v2_and_v1_answers_like_the_service(trained_client, leaf_bytes):
    trial = guard.GuardTrial()
    for name, raw in leaf_bytes.items():
        for crop in staging.CROPS:
            files = {"file": ("x.jpg", raw, "image/jpeg")}
            v1, v2 = (trained_client.post(f"{prefix}/predict/{crop}", files=files).json() for prefix in ("", "/v2"))
            mine = trial.compare(raw, crop)
            assert (mine["a"]["label"], mine["a"]["confidence"], mine["a"]["status"]) == (
                v1["predicted_class"], v1["confidence"], v1["prediction_status"])
            if v2["gate_status"] not in ("REJECTED_QUALITY", "REJECTED_OOD"):
                assert mine["b"]["guard_status"] == v2["gate_status"], (name, crop)
            assert mine["b"]["v1_ran"] == (name == crop), (name, crop)
            if mine["b"]["v1_ran"]:
                assert mine["b"]["label"] == mine["a"]["label"]
