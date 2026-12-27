"""The five gates stay closed until every item is proven, and nothing here deploys or changes a model. All evidence is SYNTHETIC."""

import copy
import json
from datetime import datetime, timezone

import pytest

from ml.field_validation.expert_review.identity import NoLogin
from ml.field_validation.reports import gates as G, readiness as R
from ml.field_validation.tests.support import NOW, FakeLogin, World, as_real, reviewer
from ml.pipeline.common import ROOT, PipelineError, sha256_data

ITEMS = [i for _, items in G.GATES.values() for i in items]
SHA = "a" * 64


class Case:
    """A gate form in which everything is proven, with invented evidence. Each test takes one thing away."""

    def __init__(self):
        self.login, self.form = FakeLogin(), G.form()
        self.facts = {"real_data": True, **{i: (True, "invented") for i in G.MEASURED}}
        self.results = {"evaluated_on": "2027-12-01", "cotton": {"checkpoint_sha256": SHA, "value": 0.9}}
        self.form["subject"] = {"model_version": "test-model", "checkpoint_sha256": SHA, "crop": "cotton", "use_case": "test", "geographic_scope": "Rajkot", "limitations": "test"}
        for g in self.form["limits"]["list"]:
            g.update(metric="cotton.value", rule="at_least", limit=0.8, reason="invented")
        self.form["limits"]["agreed_on"] = "2027-06-01"
        self.sign_limits()
        for gate, (_, items) in G.GATES.items():
            for item in items:
                self.sign(item, gate)

    def sign_limits(self, lead="LEAD_TEST", expert="EXP_REV_01"):
        limits = self.form["limits"]
        for role, person in (("project_lead", lead), ("expert", expert)):
            record = {"signs": sha256_data([limits["agreed_on"], limits["list"]]), "id": person}
            limits[role] = {"id": person, "approval_reference": self.login.sign(record, person, f"limits_{role}")["approval_reference"]}

    def sign(self, item, gate, person=None, on=None, is_person=True, may=None):
        person = person or f"PERSON_{gate[5]}"
        s = self.form["items"][item] = {"evidence": "invented report", "confirmed_by": person, "confirmed_on": on or ("2027-12-20" if gate[5] == "5" else "2027-12-10")}
        s["approval_reference"] = self.login.sign(G.to_sign(self.form, item, self.results), person, *([gate] if may is None else may), is_person=is_person)["approval_reference"]

    def run(self, login=None):
        return G.evaluate(self.form, self.facts, self.results, login or self.login, NOW)

    def reasons(self, item, **more):
        return next(g["items"][item]["reasons"] for g in self.run(**more)["gates"].values() if item in g["items"])


@pytest.fixture
def full():
    return Case()


def closed(found) -> set:
    return {gate for gate, g in found["gates"].items() if g["status"] == "BLOCKED"}


def test_there_are_five_gates_with_the_agreed_items():
    assert [len(items) for _, items in G.GATES.values()] == [5, 5, 7, 6, 6] and len(ITEMS) == len(set(ITEMS)) == 29 and G.MEASURED | G.LIMITED <= set(ITEMS)


def test_today_every_gate_is_closed():
    i = R.Inspection(None, NoLogin(), NOW)
    found = G.evaluate(G.form(), R.facts(i, {}, G.form()["subject"]), {}, NoLogin(), NOW)
    assert closed(found) == set(G.GATES) and found["field_collection"] == "BLOCKED" and found["production_release"] == "BLOCKED"
    assert not any(x["status"] == "COMPLETE" for g in found["gates"].values() for x in g["items"].values())
    assert R.statuses(i, found, {}) == {"expert_approval": "0 of 38 knowledge base entries, 0 of 5 risk rules, 0 of 3 weather descriptions", "gujarat_field_data": "NONE", "model_validation_in_gujarat": "NOT_DONE",
                                        "field_collection": "BLOCKED", "production_release": "BLOCKED"}


def test_the_empty_form_holds_no_limit_and_no_approval():
    form = G.form()
    assert all(v is None for s in form["items"].values() for v in s.values()) and all(g[k] is None for g in form["limits"]["list"] for k in ("metric", "rule", "limit"))
    assert {g["item"] for g in form["limits"]["list"]} == G.LIMITED


def test_complete_evidence_opens_the_gates_and_still_deploys_nothing(full):
    found = full.run()
    assert closed(found) == set(), found
    assert (found["production_release"], found["deployment"], found["field_collection"]) == ("APPROVED_BY_PEOPLE", "NEVER_DONE_BY_THIS_PROGRAM", "PERMISSION_ON_RECORD")


@pytest.mark.parametrize("item", ITEMS)
def test_one_missing_item_blocks_the_release(full, item):
    full.form["items"][item] = dict.fromkeys(full.form["items"][item])
    found = full.run()
    assert found["production_release"] == "BLOCKED" and len(closed(found)) == 1 and full.reasons(item) == ["NOT_CONFIRMED"]


@pytest.mark.parametrize("item", sorted(G.MEASURED))
def test_a_signature_does_not_repair_missing_or_false_facts(full, item):
    full.facts[item] = (False, "3 of 9")
    assert full.reasons(item) == ["NOT_TRUE: 3 of 9"] and full.run()["production_release"] == "BLOCKED"
    del full.facts[item]
    assert full.reasons(item) == ["NOT_MEASURED"] and full.run()["production_release"] == "BLOCKED"


def test_without_a_login_system_no_signature_counts(full):
    found = full.run(login=NoLogin())
    assert closed(found) == set(G.GATES) and "NOT_AUTHENTICATED" in full.reasons("farmer_consent", login=NoLogin())


def test_a_program_cannot_approve_a_release(full):
    full.sign("documented_decision", "gate_5_project", person="DEPLOY_BOT", is_person=False)
    assert full.reasons("documented_decision") == ["SIGNED_BY_A_PROGRAM"] and full.run()["production_release"] == "BLOCKED"


def test_a_person_without_the_right_cannot_approve(full):
    full.sign("authorised_approver", "gate_5_project", may=())
    assert full.reasons("authorised_approver") == ["NOT_AUTHORISED"]


def test_the_people_of_the_evaluation_cannot_release_it(full):
    full.sign("documented_decision", "gate_5_project", person="PERSON_3")
    assert full.reasons("documented_decision") == ["SAME_PERSON_AS_THE_EVALUATION"]


def test_a_decision_before_the_evidence_does_not_count(full):
    full.sign("approved_use_case", "gate_5_project", on="2027-12-01")
    assert full.reasons("documented_decision") == ["DECIDED_BEFORE_THE_EVIDENCE"]


def test_a_changed_subject_ends_every_approval(full):
    full.form["subject"]["geographic_scope"] = "Gujarat"
    assert closed(full.run()) == set(G.GATES) and full.reasons("licence_review") == ["NOT_AUTHENTICATED"]


def test_a_release_names_what_where_and_for_what(full):
    full.form["subject"]["limitations"] = None
    for gate, (_, items) in G.GATES.items():
        for item in items:
            full.sign(item, gate)
    assert closed(full.run()) == {"gate_5_project"} and full.reasons("documented_decision") == ["SUBJECT_NOT_NAMED"]


def test_an_exchanged_result_file_ends_the_approvals_that_rest_on_it(full):
    full.results["cotton"]["value"] = 0.99
    assert closed(full.run()) == {"gate_3_model", "gate_4_field", "gate_5_project"} and full.reasons("robustness") == full.reasons("release_limitations") == ["NOT_AUTHENTICATED"]


def test_a_future_date_is_not_a_confirmation(full):
    full.sign("licence_review", "gate_1_permissions", on="2029-01-01")
    assert full.reasons("licence_review") == ["NOT_CONFIRMED"]


def test_results_without_field_data_open_nothing_that_needs_them(full):
    full.facts["real_data"] = False
    found = full.run()
    assert closed(found) == set(G.GATES) and "NO_REAL_FIELD_DATA" in full.reasons("calibration") and full.reasons("collection_permission") == []


@pytest.mark.parametrize("change,reason", [({"limit": None}, "LIMIT_NOT_AGREED"), ({"metric": None}, "LIMIT_NOT_AGREED"), ({"reason": None}, "LIMIT_NOT_AGREED"), ({"limit": 0.95}, "LIMIT_MISSED:cotton.value"),
                                           ({"metric": "cotton.nothing"}, "NOT_MEASURED:cotton.nothing"), ({"rule": "at_most", "limit": 0.1}, "LIMIT_MISSED:cotton.value")])
def test_limits_must_be_agreed_measured_and_met(full, change, reason):
    next(g for g in full.form["limits"]["list"] if g["item"] == "calibration").update(change)
    full.sign_limits()
    assert full.reasons("calibration") == [reason] and full.reasons("robustness") == [] and full.run()["production_release"] == "BLOCKED"


def test_a_limit_that_was_changed_after_signing_does_not_count(full):
    full.form["limits"]["list"][0]["limit"] = 0.1
    assert {"LIMITS_NOT_SIGNED_BY_PROJECT_LEAD", "LIMITS_NOT_SIGNED_BY_EXPERT"} == set(full.reasons("calibration"))


def test_limits_must_be_older_than_the_test(full):
    full.form["limits"]["agreed_on"] = "2027-12-01"
    full.sign_limits()
    assert full.reasons("per_class_performance") == ["LIMITS_AGREED_AFTER_THE_TEST"]


def test_results_without_a_date_do_not_escape_that_rule(full):
    del full.results["evaluated_on"]
    assert "DATE_OF_THE_TEST_UNKNOWN" in full.reasons("per_class_performance") and full.run()["production_release"] == "BLOCKED"


def test_lead_and_expert_are_two_people(full):
    full.sign_limits(expert="LEAD_TEST")
    assert full.reasons("wrong_crop_rejection") == ["LIMITS_SIGNED_BY_ONE_PERSON"]


def test_a_misspelled_form_is_refused(full):
    full.form["items"]["farmers_consent"] = {}
    with pytest.raises(PipelineError, match="farmers_consent"):
        full.run()


def test_a_number_inside_a_list_can_be_a_limit():
    assert G._value({"a": {"interval_95": [0.7, 0.9]}}, "a.interval_95.0") == 0.7 and G._value({"a": [1]}, "a.5") is None and G._value({"a": True}, "a") is None


# ---- facts that come from the tables

def facts(world, results=None, **subject):
    return R.facts(world.inspect(), results or {}, {"crop": "cotton", **subject})


def test_test_rows_never_count_as_field_data(tmp_path):
    world = World(tmp_path / "data").confirm_all()
    assert facts(world)["real_data"] is False and facts(world)["farmer_consent"] == (True, "3 of 3")
    real = as_real(world)
    assert R.facts(real.inspect(), {}, {})["real_data"] is True


def test_facts_name_what_is_missing(tmp_path):
    world = World(tmp_path / "data").confirm_all()
    world.rows["expert_reviews"].pop()
    world.rows["farm_registry"][0]["withdrawal_date"] = "2027-10-01"
    world.rows["image_metadata"][0]["dataset_partition"] = "train"
    found = facts(world)
    assert found["farmer_consent"] == (False, "2 of 3") and found["disease_label_review"] == (False, "5 of 6") and found["knowledge_base_review"] == (False, "0 of 21")
    assert found["leakage_review"][0] is False and "farm_id" in found["leakage_review"][1] and "independent_test_data" not in found


def test_a_sensor_counts_as_farm_data_that_needs_consent(tmp_path):
    world = World(tmp_path / "data").confirm_all()
    world.rows["observations"] = world.rows["observations"][2:]  # farm 1 has only a sensor left
    world.reading(datetime(2027, 8, 1, tzinfo=timezone.utc), 88, farm=1)
    assert facts(world)["farmer_consent"] == (True, "3 of 3")
    world.rows["farm_registry"][0]["collection_consent_status"] = "withdrawn"
    assert facts(world)["farmer_consent"] == (False, "2 of 3")


def test_an_item_can_be_completed_although_another_crop_or_a_declined_person_is_in_the_tables(tmp_path):
    world = World(tmp_path / "data").confirm_all()
    world.rows["observations"][0].update(crop="wheat", condition_label="other")
    world.rows["expert_reviews"] = world.rows["expert_reviews"][2:]
    world.rows["reviewers"].append(reviewer(3, credentials_status="declined"))
    found = facts(world)
    assert found["disease_label_review"] == facts(world, crop=None)["disease_label_review"] == (True, "5 of 5") and found["reviewer_qualification"] == (True, "2 of 2")
    world.rows["reviewers"][2]["credentials_status"] = "pending"
    assert facts(world)["reviewer_qualification"] == (False, "2 of 3")
    world.review(1, "GROUNDNUT_RUST", decision="REJECTED")
    world.review(2, "GROUNDNUT_RUST")
    assert facts(world)["disagreement_resolution"] == (True, "5 of 5") and facts(world, crop=None)["disagreement_resolution"] == (False, "5 of 6")
    assert facts(world, crop="groundnut")["disease_label_review"][0] is None


def test_without_a_test_part_nothing_is_known_about_leakage(tmp_path):
    world = World(tmp_path / "data")
    assert facts(world)["leakage_review"] == (True, "6 photos")
    for r in world.rows["image_metadata"]:
        r["dataset_partition"] = "unassigned"
    assert facts(world)["leakage_review"] == (None, "no photo is in a test part")


def test_an_empty_dataset_proves_nothing(tmp_path):
    world = World(tmp_path / "data")
    for rows in world.rows.values():
        rows.clear()
    assert {k: v[0] for k, v in facts(world).items() if k not in ("real_data", "knowledge_base_review")} == dict.fromkeys(
        ("farmer_consent", "image_use_permission", "reviewer_qualification", "disease_label_review", "disagreement_resolution", "leakage_review"))


def test_the_approved_file_must_be_the_tested_and_registered_file(tmp_path):
    world = as_real(World(tmp_path / "data"))
    registered = json.loads((ROOT / "ai-service" / "model_registry.json").read_text(encoding="utf-8"))["models"]["cotton"]["checkpoint_sha256"]
    results = {"data_origin": "gujarat_field", "photos_known_to_the_model": 0, "cotton": {"checkpoint_sha256": registered}}
    assert facts(world, results, checkpoint_sha256=registered)["approved_model_version"][0] is True and facts(world, results, checkpoint_sha256=SHA)["approved_model_version"][0] is False
    assert facts(world, {**results, "cotton": {"checkpoint_sha256": SHA}}, checkpoint_sha256=SHA)["approved_model_version"][0] is False  # tested, but not the file of the service
    assert facts(world, {**results, "photos_known_to_the_model": 2})["independent_test_data"][0] is False
    assert "approved_model_version" not in facts(world, {**results, "data_origin": "synthetic_test"}, checkpoint_sha256=registered)


def test_a_form_is_not_changed_by_the_check(full):
    before = copy.deepcopy(full.form)
    full.run()
    assert full.form == before
