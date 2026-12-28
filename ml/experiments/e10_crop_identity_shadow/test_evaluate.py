"""The counting rules: no number without enough photos, no guessed truth, and familiar and unseen collections never mixed."""

import json
import os

import pytest

from ml.experiments.e10_crop_identity_shadow import evaluate as ev
from ml.experiments.e10_crop_identity_shadow import service_trial as st
from ml.experiments.e10_crop_identity_shadow.photos import FAMILIAR, NOT_EVALUABLE, TRUTHS, UNSEEN, familiar, plant_kind
from ml.v3_candidate.data_sources import ROOT, WIKI, rows


def match(selected, status):
    if status in ("COTTON", "GROUNDNUT"):
        return "MATCH" if status == selected.upper() else "MISMATCH"
    return "UNSUPPORTED_CROP" if status == "OTHER_CROP" else "NOT_DETERMINED"


def case(truth, answer, status=None, group=FAMILIAR, confidence=0.95, kind="x", source="s", pooled=True):
    status = status or answer
    return {"set": group, "truth": truth, "kind": kind, "source": source, "pooled": pooled, "answer": answer, "confidence": confidence,
            "records": {crop: {"status": status, "match": match(crop, status)} for crop in ev.CROPS}}


def test_a_share_needs_enough_photos_and_always_shows_their_number():
    assert ev.share(29, 29) == {"photos": 29, "not_reported": "fewer than 30 photos"}
    assert ev.share(0, 0)["photos"] == 0
    full = ev.share(30, 30)
    assert full["percent"] == 100.0 and full["from"] == 88.6 and full["to"] == 100.0
    assert ev.share(545, 558) == {"photos": 558, "count": 545, "percent": 97.7, "from": 96.1, "to": 98.6}  # Wilson, checked by hand


def test_identity_counts_uncertain_as_not_right():
    cases = [case("COTTON", "COTTON")] * 40 + [case("COTTON", "UNCERTAIN")] * 10 + [case("GROUNDNUT", "COTTON")] * 10 + [case("GROUNDNUT", "GROUNDNUT")] * 30
    found = ev.identity(cases)
    assert found["accuracy"]["count"] == 70 and found["accuracy"]["photos"] == 90
    assert found["confusion"]["GROUNDNUT"] == {"COTTON": 10, "GROUNDNUT": 30, "OTHER_CROP": 0, "NON_LEAF": 0, "UNCERTAIN": 0}
    assert found["per_class"]["COTTON"]["recall"]["count"] == 40 and found["per_class"]["COTTON"]["precision"]["photos"] == 50
    assert found["per_class"]["COTTON"]["f1"] == 0.8 and found["per_class"]["GROUNDNUT"]["f1"] == round(60 / 70, 4)
    assert found["macro_f1"] == {"classes": ["COTTON", "GROUNDNUT"], "value": round((0.8 + 60 / 70) / 2, 4)}
    assert found["not_reported"] == {"OTHER_CROP": "0 photos", "NON_LEAF": "0 photos"}
    assert found["sure_but_wrong"]["count"] == 10


def test_a_class_with_few_photos_gets_no_result_but_stays_visible():
    found = ev.identity([case("COTTON", "COTTON")] * 50 + [case("NON_LEAF", "COTTON")] * 5)
    assert "NON_LEAF" not in found["per_class"] and found["not_reported"]["NON_LEAF"] == "5 photos"
    assert found["confusion"]["NON_LEAF"]["COTTON"] == 5 and found["macro_f1"]["classes"] == ["COTTON"]
    assert found["per_class"]["COTTON"]["precision"]["count"] == 50 and found["per_class"]["COTTON"]["precision"]["photos"] == 55


@pytest.mark.parametrize("selected, truth, wanted", [
    ("cotton", "COTTON", "MATCH"), ("groundnut", "GROUNDNUT", "MATCH"), ("cotton", "GROUNDNUT", "MISMATCH"), ("groundnut", "COTTON", "MISMATCH"),
    ("cotton", "OTHER_CROP", "UNSUPPORTED_CROP"), ("groundnut", "OTHER_CROP", "UNSUPPORTED_CROP"), ("cotton", "NON_LEAF", "NON_LEAF"), ("cotton", None, None)])
def test_what_a_perfect_check_would_say(selected, truth, wanted):
    assert ev.expected(selected, truth) == wanted
    if truth is None:
        assert ev.judge(selected, None, {"status": "COTTON", "match": "MATCH"}) == "NOT_EVALUABLE"
    else:
        good = {"status": truth, "match": match(selected, truth)}
        assert ev.judge(selected, truth, good) == "AS_EXPECTED"
        assert ev.judge(selected, truth, {"status": "UNCERTAIN", "match": "NOT_DETERMINED"}) == "NOT_AS_EXPECTED"


def test_safety_separates_false_statements_from_no_statement():
    cases = ([case("COTTON", "COTTON")] * 30 + [case("COTTON", "OTHER_CROP")] * 6 + [case("COTTON", "UNCERTAIN")] * 3
             + [case("COTTON", "COTTON", "POOR_IMAGE")] * 1 + [case("GROUNDNUT", "COTTON")] * 40 + [case("NON_LEAF", "COTTON")] * 30)
    found = ev.safety(cases)["cotton selected"]
    assert found["right crop not confirmed (false rejection)"]["count"] == 10
    assert found["of these: something false is said"]["count"] == 6 and found["of these: uncertain or poor photo"]["count"] == 4
    assert found["other supported crop accepted"]["count"] == 40 and found["photo without a leaf accepted"]["count"] == 30
    assert found["unsupported crop accepted"] == {"photos": 0, "not_reported": "fewer than 30 photos"}
    assert found["uncertain"]["COTTON"]["count"] == 3 and found["poor photo"]["COTTON"]["count"] == 1
    assert ev.safety(cases)["groundnut selected"]["other supported crop accepted"]["count"] == 0


def test_the_report_keeps_the_groups_apart_and_counts_no_unknown_photo():
    cases = ([case("COTTON", "COTTON")] * 40 + [case("COTTON", "OTHER_CROP", group=UNSEEN)] * 40 + [case(None, "COTTON")] * 7
             + [case("COTTON", "COTTON", group=UNSEEN, source="unclear", pooled=False)] * 50)
    found = ev.report(cases, [])
    assert found["photos"] == 130 and found["not_evaluable_photos"] == 7
    assert found[FAMILIAR]["identity"]["accuracy"]["percent"] == 100.0 and found[UNSEEN]["identity"]["accuracy"]["percent"] == 0.0
    assert found[UNSEEN]["identity"]["accuracy"]["photos"] == 40, "an unclear collection must not enter the pooled number"
    assert found[UNSEEN]["collections"]["unclear | x"]["right"]["percent"] == 100.0
    assert "accuracy" not in found and found["not_evaluable"] == NOT_EVALUABLE


def test_the_species_comes_from_the_dataset_and_not_from_a_file_name():
    assert plant_kind("plantdoc", r"ml\datasets\raw\plantdoc\train\Potato leaf late blight\tomato_like.jpg") == "other plants"
    assert plant_kind("plantdoc", r"ml\datasets\raw\plantdoc\train\Tomato leaf late blight\0001.jpg") == "tomato"
    assert plant_kind("wheat_mendeley_leaf", "a/b/c.jpg") == "wheat"


@pytest.mark.skipif(not os.path.isdir(os.path.join(ROOT, WIKI)), reason="the local photos are not in this checkout")
def test_familiar_photos_were_never_used_for_training_or_tuning():
    split = {r["image_path"].replace("\\", "/"): r["split"] for r in rows("ml/experiments/e5b2/data/gate_manifest.csv")}
    split |= {f"{WIKI}/{r['image_id']}.jpg": r["split"] for r in rows("ml/experiments/e5b2/data/non_plant_manifest.csv")}
    found = familiar()
    assert len(found) > 1500 and {split[p["path"]] for p in found} == {"test"}
    assert {p["truth"] for p in found} == set(TRUTHS) and len({p["path"] for p in found}) == len(found)


def test_the_stored_result_has_no_single_accuracy_and_no_private_path():
    if not os.path.exists(ev.RESULTS):
        pytest.skip("not measured yet")
    with open(ev.RESULTS, encoding="utf-8") as f:
        text = f.read()
    found = json.loads(text)
    assert "accuracy" not in found and found["errors"] == 0 and found["check"]["limits"] == "unchanged"
    assert "Users" not in text and "Gujarat" in found["not_evaluable"]
    assert set(found[UNSEEN]["identity"]["not_reported"]) == {"NON_LEAF"}


# The trial through the real service

def test_only_the_random_id_and_the_measured_time_are_left_out_of_the_comparison():
    class Answer:
        status_code, headers = 200, {"x-request-id": "1", "content-length": "9", "content-type": "application/json"}

        def __init__(self, **body):
            self.json = lambda: {"prediction_id": "a", "inference_time_ms": 1.0, "prediction_status": "ACCEPTED", "confidence": 0.9, **body}

    same = st.fixed_part(Answer())
    assert st.fixed_part(Answer(prediction_id="b", inference_time_ms=9.0)) == same
    assert st.fixed_part(Answer(confidence=0.8999)) != same and st.fixed_part(Answer(prediction_status="AMBIGUOUS")) != same


def test_the_shadow_is_counted_next_to_accepted_answers_only():
    row = {"group": "cotton, unseen", "truth": "COTTON", "selected": "cotton"}
    rows = [{**row, "v1": "ACCEPTED", "status": "COTTON", "match": "MATCH"}, {**row, "v1": "ACCEPTED", "status": "OTHER_CROP", "match": "UNSUPPORTED_CROP"},
            {**row, "v1": "ACCEPTED", "status": "NON_LEAF", "match": "NOT_DETERMINED"}, {**row, "v1": "ACCEPTED", "status": "UNCERTAIN", "match": "NOT_DETERMINED"},
            {**row, "v1": "AMBIGUOUS", "status": "COTTON", "match": "MATCH"}]
    [found] = st.verdicts(rows).values()
    assert found == {"right_crop_selected": True, "photos": 5, "v1_shows_a_disease_name_or_healthy": 4,
                     "shadow_for_these": {"same crop": 1, "other content": 2, "no statement": 1}}


def test_the_stored_trial_shows_no_changed_answer():
    if not os.path.exists(st.RESULTS):
        pytest.skip("not measured yet")
    with open(st.RESULTS, encoding="utf-8") as f:
        text = f.read()
    found = json.loads(text)
    assert found["pairs_of_requests"] == found["v1_answer_identical"] >= 600 and found["shadow_errors"]["count"] == 0
    assert "Users" not in text and set(found["cost"]["memory"]) == {"shadow off", "shadow on"}
