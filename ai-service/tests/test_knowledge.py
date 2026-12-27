"""Knowledge endpoints: contract, treatment safety and isolation from prediction."""

import copy
import json
import os
import re
import shutil
import sys
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, settings
from app.core.label_safety import diagnosis_status
from app.main import app
from app.services.knowledge import KnowledgeBase, display_blockers

BASE = "/v1/knowledge"
_DIR = Settings().knowledge_base_dir


@pytest.fixture(scope="module")
def real_kb():
    return KnowledgeBase(_DIR)


@pytest.fixture
def client(real_kb):
    app.state.knowledge_base = real_kb
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def approved_kb(real_kb):
    """A test-only copy in which an expert has approved one entry and one product."""
    kb = copy.deepcopy(real_kb)
    entry = kb.entries["COTTON_BACTERIAL_BLIGHT"]
    entry["expert_review"] = {"status": "approved", "reviewer": "test", "reviewed_on": "2026-01-01"}
    entry["review_status"] = "EXPERT_APPROVED"
    entry["management"]["chemical"]["options"][0].update(show_to_farmer=True, label_checked_on=date.today().isoformat())
    return kb


def test_overview_reports_version_and_pending_review(client):
    body = client.get(BASE).json()
    assert body["kb_version"] == "1.3.0"
    assert body["expert_review_status"] == "pending"
    assert body["entry_counts"] == {"cotton": 21, "groundnut": 17}


@pytest.mark.parametrize("crop", ["cotton", "groundnut", "Cotton"])
def test_list_contains_only_the_requested_crop(client, crop):
    body = client.get(f"{BASE}/crops/{crop}/diseases").json()
    assert body["diseases"]
    assert {d["crop"] for d in body["diseases"]} == {crop.lower()}
    assert all(d["image_classification"]["status"] for d in body["diseases"])


def test_every_entry_and_section_is_served(client, real_kb):
    for disease_id in real_kb.entries:
        assert client.get(f"{BASE}/diseases/{disease_id}").json()["disease"]["disease_id"] == disease_id
        for section in ("symptoms", "prevention", "treatment", "sources", "farmer"):
            response = client.get(f"{BASE}/diseases/{disease_id}/{section}")
            assert response.status_code == 200 and response.json()[section], (disease_id, section)


def test_every_v1_class_maps_to_the_knowledge_base(client):
    with open(settings.model_registry_path, encoding="utf-8") as f:
        registry = json.load(f)["models"]
    for crop, model in registry.items():
        for name in model["class_names"]:
            body = client.get(f"{BASE}/crops/{crop}/classes/{name}").json()
            assert bool(body["diseases"]) == (name != "healthy"), name


def test_disputed_label_is_reported_as_disputed(client):
    body = client.get(f"{BASE}/crops/groundnut/classes/rosette_virus").json()
    assert body["mapping_status"] == "label_disputed"
    assert body["diagnosis_status"] == "EXPERT_VERIFICATION_REQUIRED" and body["advisory_message"]
    assert len(body["diseases"]) > 1
    assert client.get(f"{BASE}/crops/groundnut/classes/rust").json()["diagnosis_status"] is None


def test_code_and_knowledge_base_agree_on_unverified_classes(real_kb):
    for crop, classes in real_kb.index["model_class_map"].items():
        for name, mapping in classes.items():
            assert mapping.get("diagnosis_status") == diagnosis_status(crop, name), name


def test_disputed_disease_never_gets_a_chemical_even_if_approved(approved_kb):
    entry = approved_kb.entries["GROUNDNUT_ROSETTE"]
    donor = approved_kb.entries["COTTON_BACTERIAL_BLIGHT"]
    entry["expert_review"], entry["management"]["chemical"] = donor["expert_review"], donor["management"]["chemical"]
    chemical = approved_kb.section("GROUNDNUT_ROSETTE", "treatment", 1.0)["treatment"]["chemical"]
    assert chemical["options"] == [] and "Do not spray" in chemical["message"]


def test_research_status_is_never_shown_as_expert_approval(client):
    for crop in ("cotton", "groundnut"):
        for d in client.get(f"{BASE}/crops/{crop}/diseases").json()["diseases"]:
            assert d["review_status"] in ("INCOMPLETE", "RESEARCH_VERIFIED", "EXPERT_REVIEW_REQUIRED") and d["last_reviewed"]
            management = client.get(f"{BASE}/diseases/{d['disease_id']}/treatment").json()["treatment"]
            assert "No agriculture expert has approved it" in management["safety_notice"]


def test_safety_notice_is_dropped_only_after_expert_approval(approved_kb):
    assert approved_kb.section("COTTON_BACTERIAL_BLIGHT", "treatment", 1.0)["treatment"]["safety_notice"] is None


@pytest.mark.parametrize("query", ["", "?confidence=0.2", "?confidence=0.99"])
def test_no_chemical_is_served_before_expert_approval(client, real_kb, query):
    for disease_id in real_kb.entries:
        full = client.get(f"{BASE}/diseases/{disease_id}{query}").json()["disease"]["management"]["chemical"]
        section = client.get(f"{BASE}/diseases/{disease_id}/treatment{query}").json()["treatment"]["chemical"]
        assert full["options"] == section["options"] == []
        assert full["message"] and section["message"]


@pytest.mark.parametrize("confidence,shown", [(None, 0), (0.69, 0), (0.70, 1), (1.0, 1)])
def test_approved_chemical_needs_a_confident_result(approved_kb, confidence, shown):
    chemical = approved_kb.section("COTTON_BACTERIAL_BLIGHT", "treatment", confidence)["treatment"]["chemical"]
    assert len(chemical["options"]) == shown
    assert (chemical["message"] is None) == bool(shown)


@pytest.mark.parametrize("change", ["review", "registration", "no_reviewer", "no_date", "label_never_checked", "label_too_old", "label_in_future", "label_not_a_date"])
def test_show_flag_alone_never_releases_a_chemical(approved_kb, change):
    entry = approved_kb.entries["COTTON_BACTERIAL_BLIGHT"]
    if change == "review":
        entry["expert_review"]["status"] = "pending"
    elif change == "no_reviewer":
        entry["expert_review"]["reviewer"] = None
    elif change == "no_date":
        entry["expert_review"]["reviewed_on"] = None
    elif change.startswith("label"):
        today = date.today()
        entry["management"]["chemical"]["options"][0]["label_checked_on"] = {
            "label_never_checked": None, "label_too_old": (today - timedelta(days=366)).isoformat(),
            "label_in_future": (today + timedelta(days=1)).isoformat(), "label_not_a_date": "soon"}[change]
    else:
        entry["management"]["chemical"]["options"][0]["registration_status"] = "not_found_on_checked_label_list"
    assert approved_kb.section("COTTON_BACTERIAL_BLIGHT", "treatment", 1.0)["treatment"]["chemical"]["options"] == []


@pytest.mark.parametrize("path,status,code", [
    ("/crops/wheat/diseases", 404, "UNSUPPORTED_CROP"),
    ("/crops/cotton/classes/rust", 404, "NOT_FOUND"),
    ("/diseases/COTTON_NOTHING", 404, "NOT_FOUND"),
    ("/diseases/COTTON_NOTHING/symptoms", 404, "NOT_FOUND"),
    ("/diseases/..%2f..%2findex", 404, "NOT_FOUND"),
    ("/diseases/COTTON_RUST/dosage", 422, "INVALID_REQUEST"),
    ("/diseases/COTTON_RUST/treatment?confidence=2", 422, "INVALID_REQUEST"),
    ("/diseases/COTTON_RUST/treatment?confidence=nan", 422, "INVALID_REQUEST"),
])
def test_errors_use_the_service_format(client, path, status, code):
    response = client.get(BASE + path)
    assert response.status_code == status
    assert response.json()["success"] is False and response.json()["error_code"] == code


def test_bad_request_message_does_not_ask_for_an_image(client):
    assert "image" not in client.get(f"{BASE}/diseases/COTTON_RUST/dosage").json()["error"]
    assert "image" in client.post("/predict/cotton").json()["error"]


def test_farmer_view_holds_everything_back_before_approval(client, real_kb):
    for disease_id, entry in real_kb.entries.items():
        view = client.get(f"{BASE}/diseases/{disease_id}/farmer?confidence=1").json()["farmer"]
        assert view["eligible"] is False and view["content"] is None and view["status"] == "NOT_APPROVED_FOR_FARMER_DISPLAY"
        assert "NO_EXPERT_APPROVAL" in view["blockers"] and "not approved" in view["message"]
        texts = [p["text"] for k in ("cultural", "biological", "organic") for p in entry["management"][k]["points"]] + entry["gaps"]
        assert not any(str(t) in json.dumps(view) for t in texts), disease_id


def test_farmer_view_after_approval_has_no_product_note_or_open_question(approved_kb):
    view = approved_kb.section("COTTON_BACTERIAL_BLIGHT", "farmer")["farmer"]
    assert view["eligible"] and view["blockers"] == [] and view["content"]["signs"] and view["content"]["check_first"]
    assert "possible match" in view["message"]
    text = json.dumps(view)
    assert not any(word in text for word in ("Pseudomonas", "Carboxin", "neem", "SRC_", "review_note"))
    entry = approved_kb.entries["COTTON_BACTERIAL_BLIGHT"]
    entry["prevention"]["points"][0]["review_note"] = "An expert should confirm this."
    assert entry["prevention"]["points"][0]["text"] not in approved_kb.farmer_view(entry)["content"]["prevention"]


def test_approval_does_not_release_a_label_nobody_has_confirmed(approved_kb):
    donor = approved_kb.entries["COTTON_BACTERIAL_BLIGHT"]
    for disease_id in ("GROUNDNUT_ROSETTE", "COTTON_LEAF_VARIEGATION"):
        entry = approved_kb.entries[disease_id]
        entry["expert_review"], entry["review_status"] = donor["expert_review"], "EXPERT_APPROVED"
        view = approved_kb.farmer_view(entry)
        assert view["blockers"] == ["LABEL_IDENTITY_UNCONFIRMED"] and view["content"] is None


def test_service_and_validator_use_the_same_display_rule(real_kb, approved_kb):
    sys.path.append(os.path.join(_DIR, "validation"))
    try:
        import validate_kb
    finally:
        sys.path.pop()
    for kb in (real_kb, approved_kb):
        assert all(display_blockers(e) == validate_kb.display_blockers(e) for e in kb.entries.values())


def test_no_answer_names_a_stored_product_or_a_dose(client, real_kb):
    """Every endpoint, not only the treatment section. Source titles are allowed; product names are not."""
    names = {part.split()[0].lower() for e in real_kb.entries.values() for o in e["management"]["chemical"]["options"]
             for part in o["product"].split(" + ")} - {"insecticides"}
    pages = [f"/crops/{c}/diseases" for c in ("cotton", "groundnut")]
    pages += [f"/crops/{c}/classes/{n}" for c, m in real_kb.index["model_class_map"].items() for n in m]
    pages += [f"/diseases/{i}{s}?confidence=1" for i in real_kb.entries for s in ("", "/symptoms", "/prevention", "/treatment", "/farmer")]
    assert len(names) > 15
    for page in pages:
        text = client.get(BASE + page).text.lower()
        assert not [n for n in names if re.search(rf"\b{re.escape(n)}\b", text)], page
        assert not re.search(r"\d\s*(g|ml|kg)\s*/\s*(l|ha|kg)\b|\d\s*ppm\b", text), page


def test_list_says_what_is_uncertain(client):
    rows = {d["disease_id"]: d for c in ("cotton", "groundnut") for d in client.get(f"{BASE}/crops/{c}/diseases").json()["diseases"]}
    assert all("POSSIBLE_SYMPTOM_MATCH" in d["diagnosis_labels"] and d["farmer_display_blockers"] for d in rows.values())
    assert "GEOGRAPHIC_APPLICABILITY_UNCERTAIN" in rows["COTTON_LEAF_CURL_DISEASE"]["diagnosis_labels"]
    assert rows["GROUNDNUT_ROSETTE"]["geographic_evidence"]["india"] == "not_confirmed"
    assert "LABORATORY_CONFIRMATION_REQUIRED" in rows["GROUNDNUT_BUD_NECROSIS"]["diagnosis_labels"]


def test_endpoints_are_read_only(client):
    assert client.post(BASE).status_code == 405
    assert client.delete(f"{BASE}/diseases/COTTON_RUST").status_code == 405


@pytest.mark.parametrize("damage", ["missing", "bad_json", "missing_entry", "wrong_version", "wrong_shape", "old_entry"])
def test_damaged_knowledge_base_does_not_stop_predictions(synthetic_settings, monkeypatch, tmp_path, leaf_bytes, damage):
    kb = tmp_path / "kb"
    if damage != "missing":
        shutil.copytree(_DIR, kb)
    if damage == "bad_json":
        (kb / "index.json").write_text("{", encoding="utf-8")
    elif damage == "wrong_shape":
        (kb / "index.json").write_text("[]", encoding="utf-8")
    elif damage == "missing_entry":
        (kb / "cotton" / "cotton_rust.json").unlink()
    elif damage == "old_entry":  # a file from version 1.2.0
        path = kb / "cotton" / "cotton_rust.json"
        entry = json.loads(path.read_text(encoding="utf-8"))
        del entry["diagnosis"]
        path.write_text(json.dumps(entry), encoding="utf-8")
    elif damage == "wrong_version":
        path = kb / "sources" / "sources.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"kb_version": "1.3.0"', '"kb_version": "9.0.0"'), encoding="utf-8")
    monkeypatch.setattr(settings, "knowledge_base_dir", str(kb))
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get(BASE)
        assert response.status_code == 503 and response.json()["error_code"] == "KNOWLEDGE_UNAVAILABLE"
        assert client.get("/ready").status_code == 200
        upload = {"file": ("leaf.jpg", leaf_bytes["cotton"], "image/jpeg")}
        assert client.post("/predict/cotton", files=upload).status_code == 200


def test_startup_loads_the_knowledge_base(synthetic_settings):
    with TestClient(app) as client:
        assert client.get(BASE).status_code == 200
        assert client.get("/v2/health").json()["enabled"] is False
