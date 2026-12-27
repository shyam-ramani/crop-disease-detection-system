"""The expert trackers match the knowledge base, and nothing is approved without a named record."""

import csv
import json
import os
import re

from ml.knowledge_base.validation import validate_kb as V

ROOT = os.path.join(V.KB_DIR, "..", "..")
DOCS = os.path.join(ROOT, "docs", "agricultural-intelligence")
FIELD = os.path.join(DOCS, "field-collection")
ENTRIES = {e["disease_id"]: e for e in V.load()["entries"].values()}
with open(os.path.join(ROOT, "ml", "experiments", "e6_field_collection", "field_schema.json"), encoding="utf-8") as f:
    SCHEMA = json.load(f)


def _table(name):
    with open(os.path.join(DOCS, "expert-validation", name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _text(*path):
    with open(os.path.join(DOCS, *path), encoding="utf-8") as f:
        return f.read()


def test_entry_tracker_agrees_with_the_knowledge_base():
    rows = {r["disease_id"]: r for r in _table("KB_ENTRY_REVIEW_TRACKER.csv")}
    assert set(rows) == set(ENTRIES)
    for disease_id, r in rows.items():
        entry = ENTRIES[disease_id]
        assert r["research_status"] == entry["evidence_level"], disease_id
        assert r["expert_review_status"] in ("pending", "approved", "changes_requested", "rejected"), disease_id
        decided = [bool(r[k]) for k in ("reviewer_id", "decision", "area_covered", "decided_on", "signed_record_id")]
        assert all(decided) if r["expert_review_status"] != "pending" else not any(decided), disease_id
        assert (entry["expert_review"]["status"] == "approved") <= (r["expert_review_status"] == "approved"), disease_id


def test_no_pending_row_asks_an_expert_to_read_an_old_version():
    version = V.load()["index"]["kb_version"]
    assert {r["kb_version"] for r in _table("KB_ENTRY_REVIEW_TRACKER.csv") if r["expert_review_status"] == "pending"} <= {version}


def test_open_questions_agree_between_the_two_trackers():
    asked = {}
    for r in _table("EXPERT_QUESTION_TRACKER.csv"):
        for disease_id in r["disease_ids"].split(";"):
            asked.setdefault(disease_id, []).append(int(r["question_no"]))
    for r in _table("KB_ENTRY_REVIEW_TRACKER.csv"):
        assert [int(n) for n in r["open_questions"].replace(",", ";").split(";") if n.strip()] == sorted(asked.get(r["disease_id"], [])), r["disease_id"]


def test_laboratory_need_matches_the_labelling_guide():
    rows = dict(re.findall(r"^\| `((?:COTTON|GROUNDNUT)_\w+)` \| [^|]+ \| ([^|]+) \|", _text("field-collection", "EXPERT_LABELLING_GUIDE.md"), re.M))
    for disease_id, evidence in rows.items():
        evidence = evidence.replace("*", "")
        need = "laboratory_required" if evidence.startswith("Laboratory") else "laboratory_advised" if "then laboratory" in evidence else "expert"
        assert ENTRIES[disease_id]["diagnosis"]["confirmation"] == need, disease_id


def test_question_tracker_holds_every_question_and_no_unsigned_answer():
    rows = _table("EXPERT_QUESTION_TRACKER.csv")
    asked = dict(re.findall(r"^\| (\d+) \| [^|]+ \| ([^|]+) \|", _text("KNOWLEDGE_BASE_EXPERT_REVIEW_QUEUE.md"), re.M))
    assert {r["question_no"]: r["question"] for r in rows} == asked and len(rows) == 30
    for r in rows:
        assert set(r["disease_ids"].split(";")) <= set(ENTRIES) and r["qualification_needed"]
        assert r["status"] in ("open", "answered", "disagreement", "resolved", "not_known")
        assert (r["status"] == "open") == (not (r["reviewer_id"] or r["answer"] or r["final_answer"])), r["question_no"]
        assert r["status"] == "open" or (r["reviewer_id"] and r["answered_on"]), r["question_no"]


def test_templates_match_the_schema_and_hold_no_data():
    for name, columns in SCHEMA["tables"].items():
        folder = () if name == "image_metadata" else ("templates",)
        lines = _text("field-collection", *folder, f"{name.upper()}_TEMPLATE.csv").split()
        assert lines == [",".join(columns)], name
    for name in os.listdir(os.path.join(FIELD, "templates")):
        assert len(_text("field-collection", "templates", name).split()) == 1, name


def test_specification_describes_every_column():
    text = _text("field-collection", "DATASET_METADATA_SPECIFICATION.md")
    for name, columns in SCHEMA["tables"].items():
        section = text.split(f"### `{name}.csv`")[1].split("\n### ")[0].split("\n## ")[0]
        assert re.findall(r"^\| `(\w+)` \|", section, re.M) == list(columns), name


def test_laboratory_rule_matches_the_labelling_guide():
    guide = re.findall(r"^\| `(\w+)` \| [^|]+ \| \**Laboratory", _text("field-collection", "EXPERT_LABELLING_GUIDE.md"), re.M)
    assert sorted(guide) == sorted(SCHEMA["lab_required"])


def test_commercial_possibility_is_disclosed_and_never_called_approved():
    papers = {"INSTITUTIONAL_APPROVAL_REQUEST", "EXPERT_INVITATION_PACKAGE", "LABORATORY_COLLABORATION_REQUIREMENTS", "TWO_FARM_PILOT_READINESS_PLAN",
              "CONSENT_REVIEW_PACKAGE", "BLINDED_EXPERT_TRIAL_PACKAGE", "DATA_PROTECTION_REQUIREMENTS", "COMMERCIAL_USE_AND_PERMISSIONS"}
    folder = os.path.join(DOCS, "phase-3-approvals")
    for name in os.listdir(folder):
        text = _text("phase-3-approvals", name).lower()
        assert name[:-3] not in papers or "commercial" in text and "future" in text, name
        assert not re.search(r"(?<!not )(?<!write \")(is|are|been) approved for (commercial|sale)|(is|are) legally compliant|(?<!\")commercially licensed", text), name


def test_consent_form_is_marked_unapproved_and_matches_its_review_copies():
    form = _text("field-collection", "FARMER_CONSENT_FORM.md")
    english, gujarati = (form.split(f"## {name}\n")[1].split("\n## ")[0] for name in ("English", "ગુજરાતી"))
    assert form.count("DRAFT / NOT APPROVED") == 3 and "DRAFT / NOT APPROVED" in english and "DRAFT / NOT APPROVED" in gujarati
    for text in (english, gujarati):
        assert [n for n in re.findall(r"^- \[ \] (\d)\. ", text, re.M)] == ["1", "2", "3", "4", "5"]  # research, training, developing, selling, publishing
    assert "may become a product or service that is sold. That has not been decided or approved." in english
    assert "ભવિષ્યમાં તે વેચાતી વસ્તુ કે સેવા બની શકે છે. તે હજુ નક્કી થયું નથી અને તેને મંજૂરી મળી નથી." in gujarati
    for value in SCHEMA["tables"]["farm_registry"]["commercial_use"]["values"]:
        assert f"`{value}`" in form.split("## For the collector")[1]
    for text, copy in ((english, "ENGLISH"), (english, "GUJARATI"), (gujarati, "GUJARATI")):
        review = _text("phase-3-approvals", f"CONSENT_FORM_REVIEW_COPY_{copy}.md")
        assert "DRAFT / NOT APPROVED" in review
        for line in filter(None, map(str.strip, text.splitlines())):
            assert re.sub(r"^- (\[ \] )?", "", line) in review, line
