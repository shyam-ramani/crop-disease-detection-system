"""The committed knowledge base is valid, and the validator catches each kind of mistake."""

import copy
import json
import os
import re

import pytest

from ml.knowledge_base.validation import validate_kb as V

CLASSES = V.approved_model_classes()
BLIGHT = "cotton/cotton_bacterial_blight.json"
ROSETTE = "groundnut/groundnut_rosette.json"


@pytest.fixture(scope="module")
def committed():
    return V.load()


@pytest.fixture
def kb(committed):
    return copy.deepcopy(committed)


def test_committed_knowledge_base_is_valid(committed):
    assert V.validate(committed, CLASSES) == []


def test_every_entry_awaits_expert_review(committed):
    assert {e["expert_review"]["status"] for e in committed["entries"].values()} == {"pending"}
    assert not any(o["show_to_farmer"] for e in committed["entries"].values() for o in e["management"]["chemical"]["options"])


def test_rosette_is_never_confirmed_for_india(committed):
    e = committed["entries"][ROSETTE]
    assert e["disease_id"] == "GROUNDNUT_ROSETTE" and e["image_classification"]["model_class"] == "rosette_virus"
    assert (e["review_status"], e["regional_guidance"]["relevance"]) == ("EXPERT_REVIEW_REQUIRED", "not_reported")
    assert e["management"]["chemical"]["options"] == [] and not e["prevention"]["points"]
    advice = [p["text"].lower() for k in ("cultural", "biological", "organic") for p in e["management"][k]["points"]]
    assert advice and not any(word in t for t in advice for word in ("spray", "aphid", "insecticide"))


def test_every_approved_model_class_is_mapped(committed):
    for crop, classes in CLASSES.items():
        mapping = committed["index"]["model_class_map"][crop]
        assert all(mapping[c]["disease_ids"] for c in classes if c != "healthy")


def test_backend_keys_exist_in_the_backend_seed(committed):
    with open(os.path.join(V.KB_DIR, "..", "..", "backend", "prisma", "knowledge-seed.ts"), encoding="utf-8") as f:
        seed = f.read()
    keys = {e["backend_disease_key"] for e in committed["entries"].values()} - {None}
    assert keys and all(re.search(rf"\b{k}\b", seed) for k in keys)


def _entry(name, change):
    return lambda kb: change(kb["entries"][name])


def _duplicate(kb):
    kb["entries"]["cotton/copy.json"] = copy.deepcopy(kb["entries"][BLIGHT])


def _add_dose(e):
    e["prevention"]["points"].append({"text": "Spray 2 g/l of water", "basis": "project_guidance", "sources": []})


def _dose_in_product(e):
    e["management"]["chemical"]["options"][0]["product"] = "Mancozeb 2 g/l of water"


def _add_chemical(e):
    e["management"]["chemical"] = {"status": "pending_expert_review", "options": [
        {"product": "Any product", "use": "spray", "registration_status": "not_checked", "show_to_farmer": False, "sources": []}]}


def _over_claim(e):
    e["regional_guidance"]["verification_status"] = "verified"


def _set(path, value):
    def change(e):
        for key in path[:-1]:
            e = e[key]
        e[path[-1]] = value
    return change


def _approve(e):
    e["expert_review"] = {"status": "approved", "reviewer": "A Reviewer", "reviewed_on": "2027-01-01"}


def _drop_gap(topic):
    return lambda e: e["gaps"].__delitem__(next(n for n, g in enumerate(e["gaps"]) if g["topic"] == topic))


def _repeated_source(e):  # these two pages use the same wording, so they count as one
    e["symptoms"]["leaf"] = {"status": "verified", "points": [
        {"text": "Pale spots", "basis": "source", "sources": ["SRC_IBE36", "SRC_T_ALTG"]}]}


def _management(text):
    return lambda e: e["management"]["cultural"]["points"].append({"text": text, "basis": "project_guidance", "sources": []})


def _foreign_advice(e):
    e["prevention"]["points"].append({"text": "Rotate crops", "basis": "source", "sources": ["SRC_OKS"]})


def _copy_disease(kb):  # the same disease under a second ID
    e = copy.deepcopy(kb["entries"][BLIGHT])
    e["disease_id"] = "COTTON_BLIGHT_AGAIN"
    kb["entries"]["cotton/cotton_blight_again.json"] = e
    kb["index"]["entries"]["cotton"].append("COTTON_BLIGHT_AGAIN")


def _show_product(checked_on):
    def change(e):
        _approve(e)
        e["review_status"] = "EXPERT_APPROVED"
        e["management"]["chemical"]["options"][0].update(show_to_farmer=True, **({"label_checked_on": checked_on} if checked_on else {}))
    return change


def _same_url(kb):
    kb["register"]["sources"][1]["url"] = kb["register"]["sources"][0]["url"]


CURL, TARGET, TIKKA = "cotton/cotton_leaf_curl_disease.json", "cotton/cotton_target_spot.json", "groundnut/groundnut_early_leaf_spot.json"
CHEM = ("management", "chemical", "options", 0)
MISTAKES = {
    "missing field": (_entry(BLIGHT, lambda e: e.pop("symptoms")), "missing 'symptoms'"),
    "unknown field": (_entry(BLIGHT, _set(["dose"], "x")), "unknown field 'dose'"),
    "duplicate id": (_duplicate, "is used by 2 files"),
    "wrong crop": (_entry(BLIGHT, _set(["crop"], "groundnut")), "does not match crop"),
    "bad status": (_entry(BLIGHT, _set(["prevention", "status"], "certain")), "not an allowed value"),
    "unknown source": (_entry(BLIGHT, lambda e: e["references"].append("SRC_NOTHING")), "unknown source SRC_NOTHING"),
    "uncited reference": (_entry(BLIGHT, lambda e: e["references"].append("SRC_IBE36")), "never cited"),
    "rejected source": (_entry(ROSETTE, lambda e: e["references"].append("SRC_TNAU_GROUNDNUT_STEM_ROT_REJECTED")), "rejected source"),
    "bad url": (lambda kb: kb["register"]["sources"][0].update(url="http://example.org"), "wrong format"),
    "homepage as evidence": (lambda kb: kb["register"]["sources"][0].update(url="https://agritech.tnau.ac.in/"), "wrong format"),
    "over-claimed evidence": (_entry(BLIGHT, _over_claim), "needs two fully read sources"),
    "content marked unavailable": (_entry(BLIGHT, _set(["symptoms", "leaf", "status"], "not_available")), "but it has content"),
    "dose": (_entry(BLIGHT, _add_dose), "dose found"),
    "dose in product name": (_entry(BLIGHT, _dose_in_product), "dose found"),
    "chemical shown without approval": (_entry(BLIGHT, _set([*CHEM, "show_to_farmer"], True)), "must stay hidden"),
    "registration without label list": (_entry(BLIGHT, _set([*CHEM, "sources"], ["SRC_CICR"])), "official label list"),
    "chemical without source": (_entry(BLIGHT, _set([*CHEM, "sources"], [])), "no source"),
    "review without reviewer": (_entry(BLIGHT, _set(["expert_review", "status"], "approved")), "needs a named reviewer"),
    "review claimed in index": (lambda kb: kb["index"].update(expert_review_status="approved"), "claims expert review"),
    "class not in model": (_entry(BLIGHT, _set(["image_classification", "model_class"], "grey_mildew")), "is not a class"),
    "unmapped model class": (lambda kb: kb["index"]["model_class_map"]["cotton"].pop("healthy"), "class map does not match"),
    "version mismatch": (lambda kb: kb["index"].update(kb_version="9.0.0"), "different versions"),
    "entry not in index": (lambda kb: kb["index"]["entries"]["cotton"].pop(), "list does not match the files"),
    "disputed class not marked": (lambda kb: kb["index"]["model_class_map"]["groundnut"]["rosette_virus"].pop("diagnosis_status"), "must be marked"),
    "chemical for a disputed label": (_entry(ROSETTE, _add_chemical), "label is disputed"),
    "unused source not rejected": (lambda kb: kb["register"]["sources"][0].update(used=False), "only a rejected source"),
    "excerpt called verified": (lambda kb: kb["register"]["sources"][0].update(read_level="excerpt"), "needs the full text"),
    "commercial reuse without licence": (lambda kb: kb["register"]["sources"][0].update(commercial_reuse="allowed_with_credit"), "does not allow commercial reuse"),
    "source without licence": (lambda kb: kb["register"]["sources"][0].pop("licence"), "missing 'licence'"),
    "repeated source counted twice": (_entry("groundnut/groundnut_alternaria_leaf_disease.json", _repeated_source), "that are independent"),
    "one-sided shared content": (lambda kb: kb["register"]["sources"][0].update(shares_content_with=["SRC_IBE36"]), "must list each other"),
    "pesticide outside the hidden list": (_entry(BLIGHT, _management("Spray carbendazim on the leaves")), "pesticide named outside"),
    "pesticide in rosette advice": (_entry(ROSETTE, _management("Use imidacloprid against aphids")), "pesticide named outside"),
    "spray timetable": (_entry(BLIGHT, _management("Repeat after 15 days")), "treatment timetable"),
    "gap not declared": (_entry(ROSETTE, _drop_gap("conditions")), "must be listed in gaps"),
    "disputed label not declared": (_entry(ROSETTE, _drop_gap("label_identity")), "label_identity"),
    "rosette called research verified": (_entry(ROSETTE, _set(["evidence_level"], "research_verified")), "evidence_level must be"),
    "incomplete called verified": (_entry("groundnut/groundnut_peanut_mottle.json", _set(["review_status"], "RESEARCH_VERIFIED")), "must be INCOMPLETE"),
    "research called expert approval": (_entry(BLIGHT, _set(["review_status"], "EXPERT_APPROVED")), "must be RESEARCH_VERIFIED"),
    "approval not shown in status": (_entry(BLIGHT, _approve), "must be EXPERT_APPROVED"),
    "no place in the source": (_entry(BLIGHT, lambda e: e["evidence_locations"].popitem()), "where to look"),
    "no review date": (_entry(BLIGHT, lambda e: e.pop("last_reviewed")), "missing 'last_reviewed'"),
    "claim without a source": (_entry(BLIGHT, _set(["symptoms", "leaf", "points", 0, "sources"], [])), "needs sources"),
    "same disease twice": (_copy_disease, "belongs to more than one cotton entry"),
    "same source twice": (_same_url, "same url"),
    "shared common name not explained": (_entry(TIKKA, lambda e: e["lookalikes"].pop()), "common name 'tikka'"),
    "source about the other crop": (_entry(TIKKA, lambda e: (e["references"].append("SRC_CICR"), e["evidence_locations"].update(SRC_CICR="Page 1"),
                                                            e["prevention"]["points"][0]["sources"].append("SRC_CICR"))), "is about cotton, not groundnut"),
    "source lists the wrong entries": (lambda kb: kb["register"]["sources"][0]["diseases"].pop(), "exactly the entries that cite it"),
    "one-sided look-alike": (_entry(BLIGHT, lambda e: e["lookalikes"].pop()), "so it must list"),
    "uncertainty not stated": (_entry(BLIGHT, lambda e: e["diagnosis"]["labels"].remove("EXPERT_CONFIRMATION_RECOMMENDED")), "labels must be"),
    "laboratory need hidden": (_entry(CURL, _set(["diagnosis", "confirmation"], "expert")), "labels must be"),
    "uncertain place hidden": (_entry(CURL, lambda e: e["diagnosis"]["labels"].remove("GEOGRAPHIC_APPLICABILITY_UNCERTAIN")), "labels must be"),
    "photo called enough": (_entry(BLIGHT, _set(["diagnosis", "photo_alone_is_enough"], True)), "must be False"),
    "no look-alike and no gap": (_entry("cotton/cotton_rust.json", _drop_gap("differential_diagnosis")), "without look-alikes"),
    "foreign advice not marked": (_entry(TIKKA, _foreign_advice), "rests only on foreign sources"),
    "note without a reason": (_entry(CURL, lambda e: e["prevention"]["points"][0].update(review_note="Please check this one")), "needs a review_reason"),
    "Gujarat claimed without evidence": (_entry(CURL, _set(["geographic_evidence", "gujarat"], "field_record")), "relevance does not match"),
    "Gujarat claimed from a foreign source": (_entry("groundnut/groundnut_web_blotch.json", _set(["geographic_evidence", "gujarat"], "named_by_source")), "no source covers Gujarat"),
    "rosette called relevant": (_entry(ROSETTE, _set(["regional_guidance", "relevance"], "high")), "relevance does not match"),
    "old record called current": (_entry("groundnut/groundnut_peanut_mottle.json", _set(["regional_guidance", "relevance"], "medium")), "does not show relevance today"),
    "local figures without a record": (_entry(CURL, _set(["geographic_evidence", "prevalence"], "some_local_figures")), "need a field record"),
    "pesticide in a note": (_entry(ROSETTE, lambda e: e["gaps"][0].update(note="Farmers use imidacloprid here")), "pesticide named outside"),
    "dose in a gap": (_entry(BLIGHT, lambda e: e["gaps"].append({"topic": "management", "status": "UNKNOWN", "note": "Some use 2 g/l of water"})), "dose found"),
    "approved product, label never checked": (_entry(BLIGHT, _show_product(None)), "current label has not been checked"),
    "approved product, label too old": (_entry(BLIGHT, _show_product("2024-03-31")), "current label has not been checked"),
    "unknown look-alike": (_entry(BLIGHT, _set(["lookalikes", 0, "disease_id"], "COTTON_NOTHING")), "is not another entry"),
}


@pytest.mark.parametrize("name", MISTAKES)
def test_validator_catches(kb, name):
    break_it, expected = MISTAKES[name]
    break_it(kb)
    assert any(expected in e for e in V.validate(kb, CLASSES))


def test_formulation_strength_is_not_a_dose():
    assert not V.DOSE.search(V.STRENGTH.sub("", "Fluxapyroxad 167 g/l + Pyraclostrobin 333 g/l SC"))
    for text in ("2 g/l of water", "750 g a.i./ha", "200 ppm", "3 ml per litre"):
        assert V.DOSE.search(V.STRENGTH.sub("", text)), text


def test_unsupported_schema_keyword_is_an_error():
    with pytest.raises(ValueError):
        V.check_schema("x", {"maxLength": 1}, {})


def test_files_are_plain_utf8_json():
    for folder, _, names in os.walk(V.KB_DIR):
        for name in (n for n in names if n.endswith(".json")):
            with open(os.path.join(folder, name), "rb") as f:
                json.loads(f.read().decode("utf-8"))


def test_every_stored_ingredient_is_a_known_pesticide_name(committed):
    """Otherwise the same name could slip into text that farmers see."""
    for e in committed["entries"].values():
        for o in e["management"]["chemical"]["options"]:
            for part in re.split(r"\s\+\s", o["product"]):
                assert V.PESTICIDE.search(part) or part.startswith("Insecticides against"), part


def test_product_may_be_released_only_after_every_check(kb):
    _show_product("2026-12-01")(kb["entries"][BLIGHT])
    assert V.validate(kb, CLASSES) == []


@pytest.mark.parametrize("change", [{}, {"signed_record_id": ""}, {"kb_version": ""}, {"area_covered": ""}, {"reviewer_id": "EXP_REV_09"}, {"decided_on": "2027-01-02"}, {"expert_review_status": "pending"}])
def test_approval_needs_the_matching_signed_record(kb, change):
    _approve(kb["entries"][BLIGHT])
    row = {"disease_id": "COTTON_BACTERIAL_BLIGHT", "expert_review_status": "approved", "reviewer_id": "A Reviewer", "decided_on": "2027-01-01",
           "signed_record_id": "KBREV0001", "kb_version": "1.3.0", "area_covered": "Surat district", **change}
    assert bool(V.check_approvals(kb["entries"], [row])) == bool(change)
    assert V.check_approvals(kb["entries"], V.read_tracker())  # the real tracker holds no approval


def test_readiness_answers_are_independent(committed, kb):
    sources = {s["source_id"]: s for s in committed["register"]["sources"]}
    ready = {e["disease_id"]: V.readiness(e, sources) for e in committed["entries"].values()}
    assert not any(r["expert_approved"] for r in ready.values()) and all("NO_EXPERT_APPROVAL" in r["display_blockers"] for r in ready.values())
    assert ready["COTTON_BACTERIAL_BLIGHT"]["content_complete"] and ready["COTTON_BACTERIAL_BLIGHT"]["known_in_gujarat"]
    assert not ready["GROUNDNUT_ROSETTE"]["content_complete"]  # its review_status alone does not say so
    assert not ready["COTTON_LEAF_CURL_DISEASE"]["known_in_gujarat"]
    rosette = kb["entries"][ROSETTE]
    _approve(rosette)
    rosette["review_status"] = "EXPERT_APPROVED"
    assert V.display_blockers(rosette) == ["LABEL_IDENTITY_UNCONFIRMED"]  # approval does not settle what the photos show


def test_claim_strength(committed):
    sources = {s["source_id"]: s for s in committed["register"]["sources"]}
    cases = {"unverified": [], "insufficient": ["SRC_ROS07"], "supporting": ["SRC_CICR"], "strong": ["SRC_CICR", "SRC_T_BLB"], "indirect": ["SRC_OKS"]}
    for expected, ids in cases.items():
        assert V.claim_strength({"sources": ids}, sources) == expected
    assert V.claim_strength({"sources": ["SRC_CICR", "SRC_T_BLB"], "review_reason": "conflicting_sources"}, sources) == "conflicting"


def test_zone_ratings_match_the_source_table(committed):
    """Page 74 of the CICR guide. Two ratings were once swapped because the table's text was extracted out of order."""
    for name, words in (("anthracnose", "South zone only"), ("cercospora_leaf_spot", "minor in all three cotton zones"), ("verticillium_wilt", "minor in the Central zone"),
                        ("boll_rot_internal", "major in the Central zone"), ("fusarium_wilt", "major in the Central zone"), ("root_rot", "minor in the Central zone")):
        region = committed["entries"][f"cotton/cotton_{name}.json"]["regional_guidance"]["points"]
        assert any("CICR" in p["text"] and words in p["text"] and "SRC_CICR" in p["sources"] for p in region), name


def test_there_is_no_cotton_rosette(committed):
    assert [i for i in committed["index"]["entries"]["cotton"] if "ROSETTE" in i] == []
    assert committed["entries"][ROSETTE]["geographic_evidence"]["india"] == "not_confirmed"


def test_published_registers_are_up_to_date(committed):
    from ml.knowledge_base.validation import kb_report
    for name, rows in kb_report.tables(committed).items():
        with open(os.path.join(kb_report.OUT, name), encoding="utf-8", newline="") as f:
            assert f.read() == kb_report.as_csv(rows), f"{name}: run kb_report.py"
