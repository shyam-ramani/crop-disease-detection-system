"""Expert decisions: what counts, what does not, and that no opinion is outvoted. Reviewers and reviews are SYNTHETIC."""

import json

import pytest

from ml.field_validation.expert_review import disagreement, identity, policy, records
from ml.field_validation.expert_review.policy import CATEGORIES
from ml.field_validation.schemas import DISTRICTS, TABLES
from ml.field_validation.tests.support import NOW, FakeLogin, World, agreed_policy, reviewer
from ml.pipeline.common import PipelineError

ENTRY = "COTTON_BACTERIAL_BLIGHT"
KEY = (("kb_entry", ENTRY), "disease_identity")
PHOTO = (("observation", "OBS_SYN_0001"), "disease_identity")


@pytest.fixture
def world(tmp_path):
    return World(tmp_path / "data")


def report(i):
    return disagreement.report(i.states, {o["observation_id"]: o["farm_group_id"] for o in i.dataset["observations"]})


def state(world, key=KEY, **more):
    return world.inspect(**more).states[key]


def test_two_signed_reviews_approve_for_gujarat(world):
    world.review(1, ENTRY)
    assert state(world)["state"] == "PENDING_REVIEW" and state(world)["blocked_by"] == ["TOO_FEW_VALID_APPROVALS"]
    world.review(2, ENTRY)
    s = state(world)
    assert (s["state"], s["blocked_by"], len(s["districts"]), s["valid_until"]) == ("APPROVED", [], 34, "2028-08-31") and world.codes() == set()


def test_nothing_is_approved_without_a_login_system(world):
    world.review(1, ENTRY)
    world.review(2, ENTRY)
    s = state(world, login=identity.NoLogin())
    assert s["state"] == "PENDING_REVIEW" and {"NOT_AUTHENTICATED", "POLICY_NOT_APPROVED"} <= set(s["blocked_by"])


@pytest.mark.parametrize("change,reason", [
    ({"approval_reference": ""}, "NOT_AUTHENTICATED"), ({"approval_reference": "signed on paper"}, "NOT_AUTHENTICATED"), ({"explanation": "changed after signing"}, "NOT_AUTHENTICATED"),
    ({"geographic_scope": "Gujarat;India"}, "NOT_AUTHENTICATED")])
def test_an_approval_needs_a_signature_on_exactly_this_record(world, change, reason):
    world.review(1, ENTRY)
    world.review(2, ENTRY).update(change)
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and s["opinions"][1]["not_counted_because"] == [reason]


@pytest.mark.parametrize("person,is_person,may,reason", [
    ("EXP_REV_02", False, ("expert_review",), "SIGNED_BY_A_PROGRAM"), ("EXP_REV_07", True, ("expert_review",), "SIGNED_BY_ANOTHER_PERSON"), ("EXP_REV_02", True, (), "NOT_AUTHORISED")])
def test_the_right_person_must_sign(world, person, is_person, may, reason):
    world.review(1, ENTRY)
    world.login.sign(world.review(2, ENTRY, sign=False), person, *may, is_person=is_person)
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and reason in s["blocked_by"]


@pytest.mark.parametrize("change,reason,code", [
    ({"qualification": ""}, "MISSING_QUALIFICATION", "missing_qualification"), ({"credentials_status": "pending"}, "CREDENTIALS_NOT_VERIFIED", None),
    ({"role": "sensor_specialist"}, "ROLE_NOT_SUITABLE", None), ({"crops": "groundnut"}, "CROP_NOT_COVERED", None), ({"conflict_of_interest": "sells fungicides"}, "CONFLICT_OF_INTEREST", None)])
def test_the_reviewer_must_be_qualified(world, change, reason, code):
    world.review(1, ENTRY)
    world.review(2, ENTRY)
    world.rows["reviewers"][1].update(change)
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and reason in s["blocked_by"] and (code is None or code in world.codes())


def test_a_decision_that_was_changed_after_signing_does_not_count(world):
    world.review(1, ENTRY)
    world.review(2, ENTRY, decision="REJECTED")["decision"] = "APPROVED"
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and "NOT_AUTHENTICATED" in s["blocked_by"]


def test_an_unknown_reviewer_does_not_count(world):
    world.review(1, ENTRY)
    world.review(9, ENTRY)
    assert state(world)["state"] == "PENDING_REVIEW" and "unknown_reviewer" in world.codes()


def test_a_review_without_a_decision_is_open(world):
    world.review(1, ENTRY)
    world.review(2, ENTRY)
    world.rows["reviewers"].append(reviewer(3))
    world.review(3, ENTRY, decision="")
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and "REVIEW_STILL_OPEN" in s["blocked_by"] and "missing_decision" in world.codes()


@pytest.mark.parametrize("decision", ["Approved", "YES", "ok"])
def test_an_unknown_decision_is_never_an_approval(world, decision):
    world.review(1, ENTRY, decision=decision)
    world.review(2, ENTRY, decision=decision)
    assert state(world)["state"] != "APPROVED" and "invalid_value" in world.codes()


@pytest.mark.parametrize("decision", ["REJECTED", "NEEDS_REVISION", "INSUFFICIENT_INFORMATION"])
def test_a_doubt_holds_back_even_without_a_signature(world, decision):
    world.review(1, ENTRY, decision=decision, sign=False)
    assert state(world)["state"] == decision


def test_differing_opinions_are_kept_and_never_outvoted(world):
    world.rows["reviewers"] += [reviewer(3), reviewer(4)]
    for person in (1, 2, 3):
        world.review(person, ENTRY)
    world.review(4, ENTRY, decision="REJECTED")
    i = world.inspect()
    s = i.states[KEY]
    assert s["state"] == "CONFLICTING_OPINION" and "DISAGREEMENT_OPEN" in s["blocked_by"] and len(s["opinions"]) == 4
    found = report(i)
    assert (found["disagreements"], found["open"], found["cases"][0]["status"]) == (1, 1, "ESCALATE")
    text = disagreement.markdown(found)
    assert all(f"EXP_REV_0{n}" in text for n in (1, 2, 3, 4)) and "REJECTED" in text and "majority" not in text


def _disagree(world):
    world.rows["reviewers"].append(reviewer(3))
    world.review(1, ENTRY)
    world.review(2, ENTRY, decision="REJECTED")


@pytest.mark.parametrize("decision", ["APPROVED", "REJECTED"])
def test_a_third_person_settles_a_disagreement(world, decision):
    _disagree(world)
    last = world.review(3, ENTRY, decision=decision, review_kind="adjudication")
    i = world.inspect()
    assert i.problems == [] and (i.states[KEY]["state"], i.states[KEY]["resolved_by"]) == (decision, last["review_id"])
    found = report(i)
    assert found["open"] == 0 and found["cases"][0]["status"] == "RESOLVED" and len(found["cases"][0]["opinions"]) == 3


@pytest.mark.parametrize("person,options,change,reason", [
    (1, {}, {}, "ADJUDICATOR_NOT_INDEPENDENT"), (3, {"sign": False}, {}, "NOT_AUTHENTICATED"), (3, {}, {"role": "extension_expert"}, "ROLE_NOT_SUITABLE")])
def test_a_disagreement_stays_open_without_a_valid_third_person(world, person, options, change, reason):
    _disagree(world)
    world.review(person, ENTRY, review_kind="adjudication", **options)
    world.rows["reviewers"][2].update(change)
    s = state(world)
    assert s["state"] == "CONFLICTING_OPINION" and reason in s["blocked_by"]


def test_two_judges_settle_nothing(world):
    _disagree(world)
    world.rows["reviewers"].append(reviewer(4))
    for person in (3, 4):
        world.review(person, ENTRY, review_kind="adjudication")
    assert state(world)["state"] == "CONFLICTING_OPINION" and state(world)["blocked_by"] == ["DISAGREEMENT_OPEN"]


def test_one_valid_person_cannot_settle_a_dispute_of_two_unknown_ones(world):
    world.rows["reviewers"].append(reviewer(3))
    world.review(1, ENTRY, sign=False)
    world.review(2, ENTRY, decision="REJECTED", sign=False)
    world.review(3, ENTRY, review_kind="adjudication")
    s = state(world)
    assert s["state"] == "CONFLICTING_OPINION" and "TOO_FEW_VALID_REVIEWS" in s["blocked_by"]


def test_two_labels_for_one_photo_are_a_disagreement(world):
    o = world.rows["observations"][0]
    world.label(o, 1)
    world.label(o, 2, label="COTTON_GREY_MILDEW")
    s = state(world, PHOTO)
    assert s["state"] == "CONFLICTING_OPINION" and {x["condition_label"] for x in s["opinions"]} == {"COTTON_RUST", "COTTON_GREY_MILDEW"}


def test_a_second_review_of_the_same_person_is_not_a_second_opinion(world):
    world.review(1, ENTRY)
    world.review(1, ENTRY)
    s = state(world)
    assert "duplicate_review" in world.codes() and s["state"] == "PENDING_REVIEW" and "RECORD_HAS_PROBLEMS" in s["blocked_by"]


def test_a_person_may_replace_an_own_review_and_both_stay(world):
    first = world.review(1, ENTRY, decision="NEEDS_REVISION")
    world.review(1, ENTRY, supersedes=first["review_id"])
    world.review(2, ENTRY)
    i = world.inspect()
    assert i.problems == [] and i.states[KEY]["state"] == "APPROVED" and [o["status"] for o in i.states[KEY]["opinions"]] == ["REPLACED", "CURRENT", "CURRENT"]


def test_nobody_can_replace_the_review_of_another_person(world):
    first = world.review(1, ENTRY, decision="REJECTED")
    world.review(2, ENTRY, supersedes=first["review_id"])
    assert "invalid_replacement" in world.codes() and state(world)["state"] != "APPROVED"


@pytest.mark.parametrize("changes", [{"valid_until": "2027-12-31"}, {"reviewed_at": "2026-12-01T10:00:00+05:30"}])
def test_an_expired_approval_does_not_count(world, changes):
    world.review(1, ENTRY)
    world.review(2, ENTRY, **changes)
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and "APPROVAL_EXPIRED" in s["blocked_by"]


@pytest.mark.parametrize("time", ["2027-09-01", "2027-09-01T10:00:00", "2029-01-01T00:00:00+05:30"])
def test_a_review_needs_an_exact_time_in_the_past(world, time):
    world.review(1, ENTRY)
    world.review(2, ENTRY, reviewed_at=time)
    assert state(world)["state"] == "PENDING_REVIEW" and "invalid_timestamp" in world.codes()


@pytest.mark.parametrize("scope,districts", [("Rajkot;Amreli", ["Amreli", "Rajkot"]), ("India", []), ("Surat", ["Surat"])])
def test_an_approval_holds_only_for_its_districts(world, scope, districts):
    world.review(1, ENTRY)
    world.review(2, ENTRY, geographic_scope=scope)
    s = state(world)
    assert (s["state"], s["districts"], s["blocked_by"]) == ("PENDING_REVIEW", districts, ["SCOPE_MISMATCH"])


def test_a_photo_needs_approval_for_its_own_district(world):
    o = world.rows["observations"][0]
    assert o["district"] == "Rajkot"
    world.label(o, 1, 2, geographic_scope="Rajkot")
    assert state(world, PHOTO)["state"] == "APPROVED"
    world.rows["expert_reviews"].clear()
    world.label(o, 1, 2, geographic_scope="Surat")
    assert state(world, PHOTO)["blocked_by"] == ["SCOPE_MISMATCH"]


def test_a_review_of_the_wrong_crop_is_found(world):
    world.review(1, ENTRY, crop="groundnut")
    assert "scope_mismatch" in world.codes()


@pytest.mark.parametrize("change", [{"material_version": "1.2.0"}, {"material_sha256": "0" * 64}])
def test_an_approval_of_another_version_does_not_count(world, change):
    world.review(1, ENTRY)
    world.review(2, ENTRY, **change)
    s = state(world)
    assert s["state"] == "PENDING_REVIEW" and "VERSION_MISMATCH" in s["blocked_by"] and s["opinions"][1]["status"] == "OTHER_VERSION"


def test_a_changed_photo_ends_the_approval_of_its_label(world):
    world.confirm_all()
    world.rows["image_metadata"][0]["original_sha256"] = "f" * 64
    i = world.inspect()
    assert i.states[PHOTO]["state"] == "PENDING_REVIEW" and "label_not_verified" in i.problems.codes()


@pytest.mark.parametrize("certainty", ["expert_confirmed", "suspected", "uncertain"])
def test_a_label_that_the_experts_did_not_give_is_found(world, certainty):
    """Also a mere suspicion must be corrected once the experts have agreed on something else."""
    world.confirm_all()
    world.rows["observations"][0].update(condition_label="COTTON_GREY_MILDEW", label_certainty=certainty)
    assert [(p["code"], p["where"], p["detail"]) for p in world.inspect().problems] == [("label_not_verified", "observations:OBS_SYN_0001", "the experts agreed on COTTON_RUST on cotton")]


def test_a_photo_that_nobody_can_name_can_be_settled_as_unresolved(world):
    """Two experts differ and the third one cannot name it either. This person may approve 'unknown_unresolved', and the case is closed."""
    world.rows["reviewers"].append(reviewer(3))
    o = world.rows["observations"][0]
    world.label(o, 1)
    world.label(o, 2, label="COTTON_GREY_MILDEW")
    o["expert_verification"] = "conflicting"
    assert world.codes() == set()
    world.label(o, 3, label="unknown_unresolved", review_kind="adjudication")
    o.update(condition_label="unknown_unresolved", label_certainty="expert_confirmed", expert_verification="verified")
    i = world.inspect()
    assert i.problems == [] and (i.decisions[PHOTO[0]]["state"], i.decisions[PHOTO[0]]["label"]) == ("APPROVED", "unknown_unresolved") and len(i.states[PHOTO]["opinions"]) == 3


def test_a_disease_that_needs_a_laboratory_is_not_confirmed_from_a_photo(tmp_path):
    world = World(tmp_path / "data", crop="groundnut", label="GROUNDNUT_BUD_NECROSIS").confirm_all()
    assert "laboratory_needed" in world.codes()
    _laboratory(world)
    assert world.codes() == set()


def _laboratory(world):
    """A complete invented laboratory record for every observation."""
    for n, o in enumerate(world.rows["observations"], 1):
        world.rows["lab_samples"].append({
            "lab_sample_id": f"LAB_SYN_{n:03d}", "plant_id": o["plant_id"], "visit_id": o["visit_id"], "crop_type": o["crop"], "result_label": o["condition_label"], "collected_on": "2027-08-10",
            "handed_over_on": "2027-08-11", "handed_over_by": "COL_01", "received_on": "2027-08-12", "condition_received": "acceptable", "laboratory_code": "LAB_X", "test_method": "invented",
            "controls_passed": "yes", "report_id": f"R-{n}", "reported_on": "2027-08-20"})
        o.update(label_certainty="laboratory_confirmed", lab_sample_id=f"LAB_SYN_{n:03d}")


@pytest.mark.parametrize("change", [{"report_id": ""}, {"reported_on": ""}, {"handed_over_by": ""}, {"condition_received": "damaged"}, {"controls_passed": "not_stated"}, {"result_label": "COTTON_GREY_MILDEW"},
                                    {"plant_id": "FARM_SYN_003_P002"}, {"visit_id": "FARM_SYN_001_V2"}])
def test_a_laboratory_result_needs_a_complete_record_of_this_plant(world, change):
    _laboratory(world.confirm_all())
    assert world.codes() == set()
    world.rows["lab_samples"][0].update(change)
    assert [(p["code"], p["where"]) for p in world.inspect().problems] == [("label_not_verified", "observations:OBS_SYN_0001")]


def test_a_laboratory_does_not_replace_the_experts(world):
    """The experts read the report and then decide. A report alone proves no label here."""
    _laboratory(world)
    assert {p["detail"] for p in world.inspect().problems if p["code"] == "label_not_verified"} == {"no valid expert approval: NOT_REVIEWED"}


def test_reviews_of_things_that_do_not_exist_are_found(world):
    world.review(1, ENTRY)["subject_id"] = "COTTON_NO_SUCH_ENTRY"
    assert "unknown_subject" in world.codes()


# ---- the policy

def _policy(tmp_path, data, login):
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return policy.load(login, path)


def test_the_shipped_policy_is_not_approved_and_agrees_on_nothing():
    p = policy.load(identity.NoLogin())
    data = json.loads(policy.TEMPLATE.read_text(encoding="utf-8"))
    assert not p.in_force and p.minimum == 0 and data["status"] == "POLICY_NOT_APPROVED" and all(r["agreed"] is None for r in data["rules"].values())
    assert data["rules"]["approval_valid_days"]["proposal"] is None


def test_a_policy_counts_only_with_the_signature_of_the_lead(tmp_path):
    login = FakeLogin()
    data = agreed_policy(login)
    assert _policy(tmp_path, data, login).in_force
    assert not _policy(tmp_path, data, identity.NoLogin()).in_force
    data["rules"]["minimum_independent_reviewers"]["agreed"] = 1  # changed after signing
    assert "NOT_AUTHENTICATED" in " ".join(_policy(tmp_path, data, login).missing)


def test_a_signed_policy_that_calls_itself_a_draft_is_a_draft(tmp_path):
    login = FakeLogin()
    data = {**agreed_policy(login), "status": "POLICY_NOT_APPROVED"}
    assert _policy(tmp_path, login.sign(data, "LEAD_TEST", "review_policy"), login).missing == ("the project lead has not approved the policy",)


def test_a_policy_with_one_open_rule_is_not_in_force(tmp_path):
    login = FakeLogin()
    data = agreed_policy(login)
    data["rules"]["approval_valid_days"]["agreed"] = None
    assert not _policy(tmp_path, login.sign(data, "LEAD_TEST", "review_policy"), login).in_force


@pytest.mark.parametrize("rule,value", [("minimum_independent_reviewers", 0), ("minimum_independent_reviewers", True), ("conflict_of_interest", "ignore"), ("approval_valid_days", -1),
                                        ("adjudicator_roles", []), ("roles_allowed", {}), ("categories_needed", {"observation": ["taste"]})])
def test_an_impossible_policy_is_refused(tmp_path, rule, value):
    login = FakeLogin()
    with pytest.raises(PipelineError, match=rule):
        _policy(tmp_path, agreed_policy(login, **{rule: value}), login)


def test_the_agreed_number_of_reviewers_is_used(world):
    world.policy = agreed_policy(world.login, minimum_independent_reviewers=3)
    world.rows["reviewers"].append(reviewer(3))
    world.review(1, ENTRY)
    world.review(2, ENTRY)
    assert state(world)["state"] == "PENDING_REVIEW"
    world.review(3, ENTRY)
    assert state(world)["state"] == "APPROVED"


def test_every_category_the_policy_asks_for_is_needed_for_a_photo(world):
    needed = {**policy.load_proposals()["categories_needed"], "observation": ["disease_identity", "image_quality"]}
    world.policy = agreed_policy(world.login, categories_needed=needed)
    world.confirm_all()
    i = world.inspect()
    assert i.decisions[PHOTO[0]]["blocked_by"] == ["NOT_REVIEWED:image_quality"] and "label_not_verified" in i.problems.codes()
    for o in world.rows["observations"]:
        world.label(o, 1, 2, category="image_quality")
    assert world.codes() == set() and world.inspect().decisions[PHOTO[0]]["label"] == "COTTON_RUST"


@pytest.mark.parametrize("verdicts,expected", [
    (("REJECTED", "APPROVED"), "REJECTED"), (("NEEDS_REVISION", "REJECTED"), "REJECTED"), (("NEEDS_REVISION", "INSUFFICIENT_INFORMATION"), "NEEDS_REVISION"), (("INSUFFICIENT_INFORMATION", "APPROVED"), "INSUFFICIENT_INFORMATION")])
def test_the_worst_category_decides(world, verdicts, expected):
    for category, verdict in zip(("disease_identity", "management_guidance"), verdicts):
        world.review(1, ENTRY, decision=verdict, category=category)
    assert world.inspect().decisions["kb_entry", ENTRY]["state"] == expected


def test_one_open_disagreement_stands_above_everything_else(world):
    world.review(1, ENTRY, decision="REJECTED", category="management_guidance")
    world.review(1, ENTRY)
    world.review(2, ENTRY, decision="NEEDS_REVISION")
    assert world.inspect().decisions["kb_entry", ENTRY]["state"] == "CONFLICTING_OPINION"


def test_a_policy_must_ask_for_the_disease(tmp_path):
    login = FakeLogin()
    needed = {**policy.load_proposals()["categories_needed"], "observation": ["image_quality"]}
    with pytest.raises(PipelineError, match="categories_needed"):
        _policy(tmp_path, agreed_policy(login, categories_needed=needed), login)


def test_risk_rules_and_weather_descriptions_are_reviewed_like_everything_else(world):
    rule, text = ("risk_rule", "RISK-COT-BACTERIAL-BLIGHT"), ("environment_description", "ENV-COT-RH-HIGH")
    assert {world.inspect().decisions[s]["state"] for s in (rule, text)} == {"PENDING_REVIEW"}
    for person in (1, 2):
        for kind, name in (rule, text):
            world.review(person, name, subject_type=kind, category="environmental_relationship")
    assert {world.inspect().decisions[s]["state"] for s in (rule, text)} == {"APPROVED"}


def test_a_review_sheet_holds_questions_and_no_answers(world):
    subjects = [("kb_entry", ENTRY), ("risk_rule", "RISK-COT-ROOT-ROT")]
    rows = records.sheet(subjects, "EXP_REV_01", policy.load_proposals()["categories_needed"], world.inspect().materials, taken=4, word="SYN")
    assert len(rows) == 7 and rows[0]["review_id"] == "REV_SYN_010005" and all(r["material_sha256"] and r["material_version"] for r in rows)
    assert all(r[c] == "" for r in rows for c in ("decision", "explanation", "geographic_scope", "evidence_reviewed", "certainty", "reviewed_at", "approval_reference", "conflict_of_interest"))
    world.rows["expert_reviews"] = rows
    assert {"missing_decision", "missing_metadata"} <= world.codes() and world.inspect().decisions["kb_entry", ENTRY]["state"] == "PENDING_REVIEW"


def test_a_disclosed_conflict_may_count_if_people_agreed_so(world):
    world.policy = agreed_policy(world.login, conflict_of_interest="disclose")
    world.review(1, ENTRY, conflict_of_interest="advises a seed company")
    world.review(2, ENTRY)
    s = state(world)
    assert s["state"] == "APPROVED" and "seed company" in s["opinions"][0]["conflict_of_interest"]


# ---- the report

def test_no_reviews_are_not_an_agreement(world):
    found = report(world.inspect())
    assert found["disagreements"] == 0 and "This is not agreement" in found["note"] and found["photo_agreement"]["exactly_two_reviews"]["cohen_kappa"] is None


def test_agreement_is_measured_on_the_photos(world):
    for n, o in enumerate(world.rows["observations"]):
        world.label(o, 1, label="COTTON_RUST" if n % 2 else "COTTON_GREY_MILDEW")
        world.label(o, 2, label="COTTON_RUST" if n % 2 or n == 0 else "COTTON_GREY_MILDEW")
    found = report(world.inspect())["photo_agreement"]
    two = found["exactly_two_reviews"]
    assert (found["observations_with_two_or_more_reviews"], found["all_agree"], two["cohen_kappa"], two["farm_groups"]) == (6, 5, 0.667, 3)


def test_the_tables_offer_the_agreed_outcomes_and_categories():
    assert TABLES["expert_reviews"]["decision"]["values"] == ["PENDING_REVIEW", "APPROVED", "REJECTED", "NEEDS_REVISION", "CONFLICTING_OPINION", "INSUFFICIENT_INFORMATION"]
    assert len(CATEGORIES) == 10 and set(DISTRICTS) & {"Rajkot", "Vav-Tharad"} == {"Rajkot", "Vav-Tharad"} and NOW.tzinfo
