"""The review record of each knowledge base entry. Reviews are SYNTHETIC; the knowledge base is the real one and is only read."""

import copy

import pytest

from ml.field_validation.expert_review import knowledge, materials, policy, records
from ml.field_validation.expert_review.identity import NoLogin
from ml.field_validation.expert_review.policy import CATEGORIES
from ml.field_validation.tests.support import NOW, World
from ml.knowledge_base.validation import validate_kb as V

BLIGHT, GREY, RUST = "COTTON_BACTERIAL_BLIGHT", "COTTON_GREY_MILDEW", "GROUNDNUT_RUST"
NEEDED = ("disease_identity", "symptom_correctness", "agricultural_claim", "geographic_applicability", "environmental_relationship", "management_guidance")


@pytest.fixture
def world(tmp_path):
    return World(tmp_path / "data")


@pytest.fixture(scope="module")
def kb():
    return V.load()


def approve(world, entry=BLIGHT, categories=NEEDED, **changes):
    for category in categories:
        for person in (1, 2):
            world.review(person, entry, category=category, **changes)


def record(world, entry=BLIGHT):
    return next(r for r in world.inspect().knowledge() if r["entry_id"] == entry)


def changed(kb, entry_id, change):
    """Problems of one entry after `change`, worked out on a copy. The files stay as they are."""
    other = copy.deepcopy(kb)
    entry = next(e for e in other["entries"].values() if e["disease_id"] == entry_id)
    change(entry)
    return knowledge.content_problems(entry, {s["source_id"]: s for s in other["register"]["sources"]})


def test_today_all_38_entries_are_pending(kb):
    rows = knowledge.records(kb, {}, policy.load(NoLogin()))
    assert len(rows) == 38 and [sum(r["crop"] == c for r in rows) for c in ("cotton", "groundnut")] == [21, 17]
    assert {(r["expert_review_status"], r["approval_scope"], r["review_date"]) for r in rows} == {("PENDING_REVIEW", "none", "none")}
    assert all("NOT_REVIEWED" in r["blocked_by"] and "POLICY_NOT_APPROVED" in r["blocked_by"] for r in rows)


def test_an_entry_needs_every_category(world):
    approve(world, categories=NEEDED[:-1])
    r = record(world)
    assert r["expert_review_status"] == "PENDING_REVIEW" and r["blocked_by"] == "NOT_REVIEWED:management_guidance"
    approve(world, categories=NEEDED[-1:])
    r = record(world)
    assert (r["expert_review_status"], r["blocked_by"], r["review_again"], len(r["approval_scope"].split(";"))) == ("APPROVED", "", "2028-08-31", 34)


def test_one_refusal_holds_the_whole_entry_back(world):
    approve(world)
    world.review(1, BLIGHT, category="class_ambiguity", decision="REJECTED", sign=False)
    assert record(world)["expert_review_status"] == "REJECTED"


def test_an_approval_for_gujarat_needs_evidence_from_gujarat(world):
    approve(world, GREY)
    r = record(world, GREY)
    assert r["expert_review_status"] == "PENDING_REVIEW" and r["blocked_by"] == "GEOGRAPHIC_OVERCLAIM" and "NO_EVIDENCE_FROM_GUJARAT" in r["content_problems"]


@pytest.mark.parametrize("change,reason", [({"valid_until": "2027-10-01"}, "APPROVAL_EXPIRED"), ({"geographic_scope": "Surat"}, "SCOPE_MISMATCH"), ({"material_version": "1.2.0"}, "VERSION_MISMATCH"),
                                           ({"sign": False}, "NOT_AUTHENTICATED")])
def test_reviews_that_do_not_fit_leave_the_entry_pending(world, change, reason):
    approve(world, **change)
    r = record(world)
    assert r["expert_review_status"] == "PENDING_REVIEW" and reason in r["blocked_by"].split(";")


def test_a_changed_text_ends_the_approval(world, kb):
    approve(world)
    i = world.inspect()
    assert next(r for r in i.knowledge() if r["entry_id"] == BLIGHT)["expert_review_status"] == "APPROVED"
    other = copy.deepcopy(kb)
    next(e for e in other["entries"].values() if e["disease_id"] == BLIGHT)["symptoms"]["leaf"]["points"][0]["text"] += " and more"
    _, states = records.states(i.dataset, i.policy, materials.everything(i.dataset, other), world.login, NOW)
    assert knowledge.decision(next(e for e in other["entries"].values() if e["disease_id"] == BLIGHT), states, i.policy)["state"] == "PENDING_REVIEW"


def test_every_part_of_an_entry_counts_except_the_note_about_its_review(kb):
    for name in next(iter(kb["entries"].values())):
        if name != "disease_id":
            other = copy.deepcopy(kb)
            next(iter(other["entries"].values()))[name] = "changed"
            assert (materials.kb_entries(kb) == materials.kb_entries(other)) is (name in ("expert_review", "review_status", "last_reviewed")), name


def _first_claim(entry):
    return entry["symptoms"]["leaf"]["points"][0]


@pytest.mark.parametrize("change,expected", [
    (lambda e: _first_claim(e).update(sources=[]), "MISSING_SOURCE"), (lambda e: _first_claim(e).update(review_reason="conflicting_sources"), "UNRESOLVED_CONFLICT"),
    (lambda e: e["prevention"].update(points=[]), "MISSING_CONTENT"), (lambda e: e["geographic_evidence"].update(gujarat="none_found"), "GEOGRAPHIC_OVERCLAIM"),
    (lambda e: e["geographic_evidence"].update(gujarat="wider_area_only"), "NO_EVIDENCE_FROM_GUJARAT")])
def test_weak_content_is_named(kb, change, expected):
    assert changed(kb, BLIGHT, lambda e: None) == [] and expected in changed(kb, BLIGHT, change)


def test_a_claim_from_a_source_that_was_never_read_in_full_is_unsupported(kb):
    unread = next(s["source_id"] for s in kb["register"]["sources"] if s["read_level"] != "full_text")
    assert "UNSUPPORTED_CLAIM" in changed(kb, BLIGHT, lambda e: _first_claim(e).update(sources=[unread]))


def test_known_doubts_stay_visible_even_after_an_approval(world):
    approve(world, RUST)
    rows = {r["entry_id"]: r for r in world.inspect().knowledge()}
    assert rows[RUST]["expert_review_status"] == "APPROVED" and rows[RUST]["open_points"] == "none"
    assert "cause is not established" in rows["COTTON_LEAF_VARIEGATION"]["open_points"]
    assert "No nutrient may be named" in rows["GROUNDNUT_IRON_CHLOROSIS"]["open_points"] and "also not iron" in rows["GROUNDNUT_IRON_CHLOROSIS"]["open_points"]
    assert "no source confirms rosette in India" in rows["GROUNDNUT_ROSETTE"]["open_points"] and rows["GROUNDNUT_ROSETTE"]["india_relevance"] == "not_confirmed"
    assert all("not split without evidence" in rows[i]["open_points"] for i in ("GROUNDNUT_EARLY_LEAF_SPOT", "GROUNDNUT_LATE_LEAF_SPOT"))


def test_the_open_points_do_not_depend_on_reviews(kb):
    entry = next(e for e in kb["entries"].values() if e["disease_id"] == "GROUNDNUT_ROSETTE")
    approved = {**entry, "expert_review": {"status": "approved", "reviewer": "x", "reviewed_on": "2028-01-01"}, "review_status": "EXPERT_APPROVED"}
    assert knowledge.stays_open(approved, kb["index"]["model_class_map"]) == knowledge.stays_open(entry, kb["index"]["model_class_map"]) != []


def test_every_entry_shows_its_weather_evidence(kb):
    rows = knowledge.records(kb, {}, policy.load(NoLogin()))
    assert sum(r["environmental_evidence"].startswith("RISK-") for r in rows) == 5 and all(r["environmental_evidence"] for r in rows)
    assert all("comparison only" in r["environmental_evidence"] for r in rows if r["environmental_evidence"].startswith("RISK-"))


def test_the_policy_proposal_uses_known_categories():
    assert set(NEEDED) < set(CATEGORIES)
