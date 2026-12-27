"""Measures with known answers, calibration, error lists, fair comparison and limits. No model quality is shown here."""

import numpy as np
import pytest

from ml.experiments.e7_missing_diseases.evaluate_e7 import ece as earlier_ece
from ml.pipeline import comparison, evaluation
from ml.pipeline.common import class_mapping
from ml.pipeline.tests import support as S
from ml.pipeline.tests.test_datasets import _Stop

CFG = evaluation.config({"bootstrap": 100, "top_k": 2, "few_images": 2})


def logits(pred, classes, strength=4.0):
    return np.eye(classes)[pred] * strength


def test_known_results():
    y, pred = [0, 0, 0, 0, 1, 1], [0, 0, 0, 1, 1, 1]
    r = evaluation.classification(logits(pred, 3), y, ["a", "b", "c"], CFG, groups=[1, 1, 2, 2, 3, 3])
    assert r["accuracy"] == 0.8333 and r["per_class"]["a"] == {"images": 4, "precision": 1.0, "recall": 0.75, "f1": 0.8571, "enough_images": True}
    assert r["per_class"]["b"]["precision"] == 0.6667 and r["balanced_accuracy"] == 0.875 and r["lowest_class_recall"] == 0.75
    assert r["macro_f1"] == pytest.approx((0.8571 + 0.8) / 2, abs=1e-4) and r["weighted_f1"] == pytest.approx((4 * 0.8571 + 2 * 0.8) / 6, abs=1e-4)
    assert r["confusion_matrix"]["counts"] == [[3, 1, 0], [0, 2, 0], [0, 0, 0]] and r["independent_groups"] == 3
    low, high = r["macro_f1_95_percent_interval"]
    assert low <= r["macro_f1"] <= high


def test_class_without_test_photos_is_shown_and_has_no_score():
    r = evaluation.classification(logits([0, 1], 3), [0, 1], ["a", "b", "c"], CFG)
    assert r["per_class"]["c"] == {"images": 0, "result": "NO_TEST_PHOTOS"} and r["classes_without_test_photos"] == ["c"] and r["macro_f1"] == 1.0 and r["classes_measured"] == 2
    with _Stop("no_test_photos"):
        evaluation.classification(np.zeros((0, 3)), [], ["a", "b", "c"], CFG)


def test_confidence_measures():
    y = np.array([0, 0, 1, 1])
    z = np.log(np.array([[0.9, 0.1], [0.4, 0.6], [0.05, 0.95], [0.2, 0.8]]))
    m = evaluation.confidence_measures(z, y, 1.0, CFG)
    assert m["ece"] == pytest.approx(earlier_ece(np.exp(z), y), abs=1e-4)
    assert m["brier"] == pytest.approx(np.mean([0.02, 0.72, 0.005, 0.08]), abs=1e-4)
    assert (m["accepted"], m["accepted_wrong"], m["rejected_correct"], m["false_acceptance_rate"], m["false_rejection_rate"]) == (3, 0, 0, 0.0, 0.0)
    z[1] = np.log([0.1, 0.9])
    m = evaluation.confidence_measures(z, y, 1.0, CFG)
    assert m["accepted_wrong"] == 1 and m["false_acceptance_rate"] == 1.0 and m["error_rate_among_accepted"] == 0.25
    assert evaluation.confidence_measures(z[:1], y[:1], 1.0, CFG)["false_acceptance_rate"] is None, "without a wrong answer there is no such rate"


def test_temperature_recovers_a_known_value_and_changes_no_answer():
    rng = np.random.default_rng(0)
    z = rng.normal(size=(4000, 5)) * 2
    y = np.array([rng.choice(5, p=p) for p in evaluation.softmax(z)])
    t = evaluation.fit_temperature(z * 3, y)
    assert t == pytest.approx(3, rel=0.1)
    before, after = (evaluation.confidence_measures(z * 3, y, k, CFG) for k in (1.0, t))
    assert after["ece"] < before["ece"] and after["nll"] < before["nll"]
    assert (evaluation.softmax(z * 3).argmax(1) == evaluation.softmax(z * 3, t).argmax(1)).all()


def row(i, name, **more):
    return {"source_id": "one", "path": f"SYNTHETIC_{i}.png", "sha256": f"{i:064d}", "class_name": name, "flags": "", "device": "", "background": "", "group_id": str(i), **more}


def test_error_list():
    names, y, pred = ["a", "b"], [0, 0, 0, 1, 1], [0, 1, 1, 1, 0]
    rows = [row(i, names[t]) for i, t in enumerate(y)]
    rows[1].update(source_id="two", flags="possible_blur;not_rgb")
    rows[2]["device"] = "phone-1"
    e = evaluation.errors(rows, logits(pred, 2), y, names, 1.0, CFG, references_permitted={"one"})
    assert e["errors"] == 3 and e["confused_pairs"][0] == {"true": "a", "predicted": "b", "count": 2}
    assert e["missed_by_class"] == {"a": 2, "b": 1} and e["wrongly_named_as_class"] == {"b": 2, "a": 1}
    assert e["by_source"]["two"] == {"images": 1, "accuracy": 0.0, "enough_images": False} and e["by_photo_quality"]["poor_photo_warning"]["images"] == 1
    assert e["by_background"] == "NOT_RECORDED" and set(e["by_device"]) == {"not_recorded", "phone-1"} and e["classes_from_one_source_only"] == ["b"]
    shown = {x["photo"] for x in e["confident_errors"]["examples"]}
    assert e["confident_errors"]["count"] == 3 and shown == {"checksum 000000000000", "one/SYNTHETIC_2.png", "one/SYNTHETIC_4.png"}, "photos of source 'two' may not be named"


# ---- fair comparison

def test_a_baseline_may_not_be_judged_on_its_own_training_photos():
    rows = [row(i, c) for i, c in enumerate(["a", "a", "b", "b"])]
    sha = [r["sha256"] for r in rows]
    free = comparison.compatibility(["a", "b"], rows, ["a", "b"], set())
    some = comparison.compatibility(["a", "b"], rows, ["a", "b"], {sha[0], sha[2]})
    assert free["status"] == "COMPATIBLE" and free["clean"] == [0, 1, 2, 3]
    assert some["status"] == "SUBSET_ONLY" and some["clean"] == [1, 3] and "learned from 2 of 4" in some["reason"]
    assert comparison.compatibility(["a", "b"], rows, ["a", "b"], {sha[0], sha[1]})["status"] == "INCOMPATIBLE"
    for other in (["b", "a"], ["a", "b", "c"], ["a"]):
        assert comparison.compatibility(["a", "b"], rows, other, set())["status"] == "INCOMPATIBLE"


def test_baseline_without_a_training_list(tmp_path):
    with _Stop("baseline_history_missing"):
        comparison.learned_checksums(tmp_path / "none.csv")
    with _Stop("unknown_baseline"):
        comparison.baseline("V3", "cotton")


@pytest.mark.skipif(not S.HAVE_MODELS, reason="BLOCKED: the V1 and V2 files are not on this computer")
@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_v1_and_v2_records(crop):
    v1, v2 = comparison.baseline("V1", crop), comparison.baseline("V2", crop)
    assert v1["class_names"] == v2["class_names"] == class_mapping(crop)["class_names"]
    assert v1["preprocessing"]["method"] == "squash" and v2["preprocessing"] == {"method": "center_crop", "resize_short_side": 256, "crop_size": 224}
    assert v1["checkpoint_sha256"] != v2["checkpoint_sha256"]


# ---- limits

def test_a_limit_without_agreement_is_never_passed():
    results = {"test": {"macro_f1": 0.9}, "baselines": {"V1": {"comparison": "SUBSET_ONLY", "macro_f1_difference": 0.5}, "V2": {"comparison": "COMPATIBLE", "macro_f1_difference": 0.1}}}

    def status(**changes):
        return comparison.evaluate_gates(comparison.check_gates(S.gates(**{"threshold": 0.8, **changes})), results)[0]["status"]
    assert status() == "PASS" and status(threshold=0.95) == "FAIL" and status(rule="at_most") == "FAIL" and status(threshold=0.9) == "PASS"
    assert status(threshold=None) == status(agreed_by=None) == status(agreed_on="") == "NOT_CONFIGURED"
    assert status(metric="test.unknown") == status(metric="test") == status(metric="a.b.c") == "NOT_MEASURED"
    assert status(metric="baselines.V1.macro_f1_difference", threshold=0) == "NOT_MEASURED", "a part of the photos is not enough for a limit"
    assert status(metric="baselines.V2.macro_f1_difference", threshold=0) == "PASS"


def test_shipped_limits_are_all_open():
    from ml.pipeline.common import read_json
    from ml.pipeline.orchestrator import DEFAULT_GATES
    gates = comparison.check_gates(read_json(DEFAULT_GATES))
    assert len(gates) == 9 and all(g["threshold"] is g["agreed_by"] is g["agreed_on"] is None for g in gates)
    assert {g["status"] for g in comparison.evaluate_gates(gates, {"test": {"macro_f1": 1.0}})} == {"NOT_CONFIGURED"}
    for bad in ({"gates": []}, {"gates": gates + gates[:1]}, S.gates("0.9"), S.gates(rule="above"), S.gates(True)):
        with _Stop("invalid_config"):
            comparison.check_gates(bad)


@pytest.mark.parametrize("bad", [{"confidence_threshold": 1}, {"top_k": 0}, {"ece_bins": 1}, {"extra_sets": [{"name": "x", "kind": "weeds", "folder": "."}]}, {"treshold": 0.5}])
def test_wrong_evaluation_settings(bad):
    with _Stop("invalid_config"):
        evaluation.config(bad)
