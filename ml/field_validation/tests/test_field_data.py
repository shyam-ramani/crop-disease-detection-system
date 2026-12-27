"""Observations: every kind of missing, wrong, doubled or made-up row is found. All rows are SYNTHETIC."""

import json

import pytest

from ml.experiments.e6_field_collection.field_dataset import TABLES as PHOTO_TABLES
from ml.field_validation.collection import dataset as D
from ml.field_validation.common import REAL, SYNTHETIC
from ml.field_validation.schemas import DISTRICTS, TABLES
from ml.field_validation.tests.support import NOW, World, as_real
from ml.field_validation.validation.observations import case_type
from ml.pipeline.common import PipelineError


@pytest.fixture
def world(tmp_path):
    return World(tmp_path / "data")


def test_a_complete_table_has_no_problems(world):
    assert world.inspect().problems == []


def test_confirmed_labels_with_signed_reviews_have_no_problems(world):
    i = world.confirm_all().inspect()
    assert i.problems == [] and all(s["state"] == "APPROVED" for s in i.states.values())


@pytest.mark.parametrize("change,expected", [
    ({"growth_stage": ""}, "missing_metadata"), ({"observer_role": ""}, "missing_metadata"), ({"provenance_ref": ""}, "missing_metadata"), ({"field_id": ""}, "missing_metadata"),
    ({"farm_group_id": ""}, "missing_metadata"), ({"capture_device": ""}, "missing_metadata"), ({"label_certainty": ""}, "missing_metadata"),
    ({"crop": "maize"}, "invalid_crop"), ({"crop": "Cotton"}, "invalid_crop"),
    ({"condition_label": "COTTON_BLACK_LEAF"}, "unknown_disease"), ({"condition_label": "GROUNDNUT_RUST"}, "label_not_for_crop"),
    ({"consent_ref": ""}, "missing_consent"), ({"consent_ref": "yes"}, "missing_consent"), ({"consent_ref": "CONSENT_SYN_002"}, "missing_consent"),
    ({"observed_on": "2027-02-30"}, "invalid_timestamp"), ({"observed_on": "10.08.2027"}, "invalid_timestamp"), ({"observed_on": "2030-01-01"}, "invalid_timestamp"),
    ({"observed_time": "25:00"}, "invalid_value"), ({"observed_on": "2027-05-01"}, "missing_consent"),
    ({"district": ""}, "unknown_geographic_scope"), ({"district": "Pune"}, "unknown_geographic_scope"), ({"region": "Maharashtra"}, "unknown_geographic_scope"), ({"region": ""}, "unknown_geographic_scope"),
    ({"district": "Surat"}, "differs_from_farm_table"), ({"data_origin": "internet_image"}, "not_field_data"), ({"data_origin": "public_dataset"}, "not_field_data"),
    ({"label_certainty": "expert_confirmed"}, "label_not_verified"), ({"expert_verification": "verified"}, "verification_differs"),
    ({"label_certainty": "laboratory_confirmed"}, "label_not_verified"), ({"growth_stage": "pegging"}, "invalid_value"),
    ({"growth_stage": "seedling"}, "differs_from_photo_table"), ({"image_ids": "IMG_SYN_9999"}, "unknown_photo"), ({"image_ids": "IMG_SYN_0001;IMG_SYN_0002"}, "duplicate_observation"),
    ({"plant_id": "FARM_SYN_002_P001"}, "codes_do_not_match"), ({"environment_series_id": "ENV_SYN_001"}, "sensor_state_differs"),
    ({"notes": "call 98765 43210"}, "personal_data"), ({"notes": "at 22.30391, 70.80216"}, "personal_data"), ({"notes": "name@example.org"}, "personal_data")])
def test_each_problem_is_found(world, change, expected):
    world.rows["observations"][0].update(change)
    problems = world.inspect().problems
    assert any(p["code"] == expected and "OBS_SYN_0001" in p["where"] or p["code"] == expected == "duplicate_observation" for p in problems), problems


def test_an_unproven_label_is_reported_with_the_reason(world):
    world.rows["observations"][0]["label_certainty"] = "expert_confirmed"
    assert [p["detail"] for p in world.inspect().problems if p["code"] == "label_not_verified"] == ["no valid expert approval: NOT_REVIEWED"]


def test_the_same_plant_and_visit_twice_is_a_duplicate(world):
    world.rows["observations"].append({**world.rows["observations"][0], "observation_id": "OBS_SYN_0099", "image_ids": ""})
    assert "duplicate_observation" in world.codes()


def test_the_same_number_twice_is_found(world):
    world.rows["observations"][1]["observation_id"] = "OBS_SYN_0001"
    assert "duplicate_id" in world.codes()


def test_a_second_visit_is_not_a_duplicate(world):
    first = world.rows["observations"][0]
    world.rows["observations"].append({**first, "observation_id": "OBS_SYN_0099", "visit_id": "FARM_SYN_001_V2", "observed_on": "2027-09-10", "image_ids": ""})
    assert world.codes() == set()


def test_a_plant_cannot_change_its_crop(world):
    first = world.rows["observations"][0]
    world.rows["observations"].append({**first, "observation_id": "OBS_SYN_0099", "visit_id": "FARM_SYN_001_V2", "crop": "groundnut", "condition_label": "GROUNDNUT_RUST", "image_ids": ""})
    assert "plant_changed" in world.codes()


@pytest.mark.parametrize("change,expected", [({"withdrawal_date": "2027-10-01"}, "consent_withdrawn"), ({"collection_consent_status": "withdrawn"}, "consent_withdrawn"),
                                             ({"collection_consent_status": "pending"}, "missing_consent"), ({"consent_date": ""}, "missing_consent")])
def test_the_farm_table_decides_about_consent(world, change, expected):
    world.rows["farm_registry"][0].update(change)
    assert {p["where"] for p in world.inspect().problems if p["code"] == expected} == {"observations:OBS_SYN_0001", "observations:OBS_SYN_0002"}


def test_without_a_farm_table_no_consent_can_be_shown(world):
    world.rows["farm_registry"].clear()
    assert "missing_consent" in world.codes()


def test_test_rows_are_refused_in_a_real_dataset(world):
    real = as_real(world)
    assert "synthetic_in_real_data" not in real.codes()
    real.rows["observations"][0]["data_origin"] = SYNTHETIC
    real.rows["observations"][1]["observation_id"] = "OBS_SYN_0002"
    real.rows["observations"][2]["notes"] = "TEMPLATE EXAMPLE"
    found = [p["where"] for p in real.inspect().problems if p["code"] == "synthetic_in_real_data"]
    assert len(found) == 3


def test_real_codes_are_refused_among_test_rows(world):
    world.rows["observations"][0]["observation_id"] = "OBS_GJ_0001"
    assert "real_code_in_test_data" in world.codes()


def test_real_data_stay_outside_git(tmp_path):
    (tmp_path / ".git").mkdir()
    with pytest.raises(SystemExit, match="outside Git"):
        D.init(tmp_path / "data", REAL)
    D.init(tmp_path / "test", SYNTHETIC)
    (tmp_path / "test" / D.MANIFEST).write_text(json.dumps({"data_origin": REAL}), encoding="utf-8")
    with pytest.raises(SystemExit, match="outside Git"):
        D.Dataset(tmp_path / "test")


def test_an_unknown_origin_is_refused(world):
    with pytest.raises(PipelineError, match="origin"):
        D.init(world.folder.parent / "other", "internet_image")
    (world.folder / D.MANIFEST).write_text("{}", encoding="utf-8")
    with pytest.raises(PipelineError, match="data_origin"):
        D.Dataset(world.folder)


def test_init_never_replaces_a_table(world):
    world.save()
    before = (world.folder / "observations.csv").read_bytes()
    with pytest.raises(PipelineError, match="Nothing was changed"):
        D.init(world.folder, SYNTHETIC)
    assert (world.folder / "observations.csv").read_bytes() == before


def test_a_missing_column_stops_the_comparison(world):
    world.save()
    path = world.folder / "observations.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("consent_ref", "consent"), encoding="utf-8")
    problems = D.Dataset(world.folder)
    from ml.field_validation.reports.readiness import Inspection
    assert "wrong_columns" in Inspection(world.folder, world.login, NOW).problems.codes() and problems.headers["observations"]


def test_missing_values_are_counted_and_never_filled_in(world):
    world.rows["observations"][0].update(observed_time="", growth_stage="unknown")
    world.rows["image_metadata"][0]["growth_stage"] = "unknown"
    i = world.inspect()
    empty = i.summary()["empty_or_unknown"]["observations"]
    assert i.problems == [] and (empty["observed_time"], empty["growth_stage"]) == (1, 1) and i.dataset["observations"][0]["observed_time"] == ""


def test_a_draft_leaves_open_what_the_photo_table_does_not_know(world):
    world.rows["observations"].clear()
    world.save()
    rows = D.draft(D.Dataset(world.folder))
    assert len(rows) == 6 and rows[0]["condition_label"] == "COTTON_RUST" and rows[0]["label_certainty"] == "suspected"
    assert all(rows[0][c] == "" for c in ("field_id", "observer_role", "capture_method", "provenance_ref"))
    world.rows["observations"] = rows
    assert world.codes() == {"missing_metadata"}  # a draft is not an observation until a person completes it


def test_a_draft_does_not_repeat_known_observations(world):
    del world.rows["observations"][2:]
    world.save()
    assert [r["observation_id"] for r in D.draft(D.Dataset(world.folder))] == ["OBS_SYN_0003", "OBS_SYN_0004", "OBS_SYN_0005", "OBS_SYN_0006"]


@pytest.mark.parametrize("label,certainty,expected", [
    ("healthy", "suspected", "healthy"), ("COTTON_RUST", "suspected", "suspected"), ("COTTON_RUST", "expert_confirmed", "confirmed"), ("COTTON_RUST", "uncertain", "uncertain"),
    ("mixed", "expert_confirmed", "uncertain"), ("unknown_unresolved", "expert_confirmed", "unknown_disease"), ("unknown", "suspected", "unknown_disease")])
def test_the_five_kinds_of_cases(label, certainty, expected):
    assert case_type({"condition_label": label, "label_certainty": certainty}) == expected


def _survey(world, **changes):
    world.rows["field_surveys"].append(dict.fromkeys(TABLES["field_surveys"], "") | {
        "survey_id": f"SUR_SYN_{len(world.rows['field_surveys']) + 1:03d}", "farm_id": "FARM_SYN_001", "farm_group_id": "FGRP_SYN_001", "field_id": "FARM_SYN_001_F01", "visit_id": "FARM_SYN_001_V1",
        "crop": "cotton", "surveyed_on": "2027-08-10", "condition_label": "COTTON_RUST", "selection_method": "random_plants", "plants_inspected": "50", "plants_affected": "3",
        "confirming_observations": "OBS_SYN_0001", "data_origin": SYNTHETIC, **changes})


@pytest.mark.parametrize("change,expected", [
    ({}, None), ({"plants_affected": "0", "confirming_observations": ""}, None), ({"plants_affected": "51"}, "invalid_value"), ({"plants_inspected": "0"}, "invalid_value"),
    ({"plants_affected": ""}, "missing_metadata"), ({"plants_affected": "0"}, "invalid_value"), ({"confirming_observations": "OBS_SYN_0003"}, "differs_from_observation"),
    ({"confirming_observations": "OBS_SYN_0099"}, "differs_from_observation"), ({"condition_label": "COTTON_GREY_MILDEW"}, "differs_from_observation")])
def test_field_surveys(world, change, expected):
    _survey(world, **change)
    assert world.codes() == ({expected} if expected else set())


def test_the_same_survey_twice_is_a_duplicate(world):
    _survey(world)
    _survey(world)
    assert "duplicate_observation" in world.codes()


def test_the_tables_take_their_lists_from_the_photo_tables():
    assert TABLES["observations"]["growth_stage"]["by_crop"] == PHOTO_TABLES["image_metadata"]["growth_stage"]["by_crop"]
    assert TABLES["observations"]["crop"]["values"] == PHOTO_TABLES["image_metadata"]["crop_type"]["values"]
    assert len(DISTRICTS) == len(set(DISTRICTS)) == 34
