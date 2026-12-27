"""Tests for the field dataset and expert review tools.

Every photo here is generated noise in a temporary folder. None of it is field data.
"""

import csv
import io
import random
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import build_public_trial as B  # noqa: E402
import expert_review as R  # noqa: E402
import field_dataset as F  # noqa: E402
from audit_collection import _sha256_file, run_audit  # noqa: E402

TODAY = date(2027, 12, 1)
BUD, MILDEW, TARGET = "GROUNDNUT_BUD_NECROSIS", "COTTON_GREY_MILDEW", "COTTON_TARGET_SPOT"
LABELS = [("cotton", MILDEW), ("cotton", "healthy"), ("cotton", "COTTON_BACTERIAL_BLIGHT"), ("groundnut", "GROUNDNUT_RUST")]


def _photo(path, seed, **kw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_noise(seed, **kw))


@lru_cache(maxsize=None)
def _noise(seed, taken="2027:08:14 10:00:00", size=(300, 300), gps=False):
    coarse = np.random.default_rng(seed).integers(40, 215, (12, 12, 3), dtype=np.uint8)
    fine = np.random.default_rng(seed + 9999).integers(-25, 25, (*size, 3))
    big = np.asarray(Image.fromarray(coarse).resize(size[::-1], Image.Resampling.BILINEAR)).astype(int)
    exif = Image.Exif()
    if taken:
        exif.get_ifd(0x8769)[0x9003] = taken
    if gps:
        exif.get_ifd(0x8825)[1] = "N"
    out = io.BytesIO()
    Image.fromarray(np.clip(big + fine, 0, 255).astype(np.uint8)).save(out, "JPEG", quality=95, exif=exif)
    return out.getvalue()


class Data:
    """A small valid dataset: 6 farms, 4 plants each."""

    def __init__(self, root):
        self.root = root / "data"
        F.init(self.root)
        self.t = {name: [] for name in F.TABLES}
        self.t["collector_registry"] = [{"collector_id": "COL_01", "agreement_status": "signed", "agreement_date": "2027-06-01"}]
        self.t["expert_registry"] = [{"expert_id": f"EXP_REV_0{n}", "qualification": "test", "field": "plant_pathology",
                                      "institution_type": "agricultural_university", "crops": "cotton;groundnut",
                                      "credentials_status": "verified", "credentials_checked_on": "2027-06-01",
                                      "conflict_of_interest": "none"} for n in (1, 2, 3)]
        n = 0
        for f in range(1, 7):
            farm = f"FARM_GJ_{f:03d}"
            part = "test" if f < 3 else "validation" if f == 3 else "train"
            self.t["farm_registry"].append({
                "farm_id": farm, "district": "D", "taluka": "T", "village_code": "VIL_001", "crop_types": "cotton;groundnut",
                "collection_consent_status": "verified", "collection_start_date": "2027-08-14", "collector_id": "COL_01",
                "farm_group_id": f"FGRP_GJ_{f:03d}", "consent_record_id": f"CONSENT_GJ_{f:03d}", "consent_form_version": "1.0",
                "consent_date": "2027-08-14", "image_permission": "training", "commercial_use": "none"})
            for p, (crop, label) in enumerate(LABELS, 1):
                n += 1
                rel = f"raw/{farm}/IMG_GJ_{n:04d}.jpg"
                _photo(self.root / rel, n)
                self.t["image_metadata"].append({
                    "image_id": f"IMG_GJ_{n:04d}", "farm_id": farm, "image_relative_path": rel, "crop_type": crop, "plant_part": "leaf",
                    "suspected_condition": "unknown", "expert_confirmed_label": label, "expert_review_status": "confirmed",
                    "disease_known_status": "healthy" if label == "healthy" else "known", "collection_date": "2027-08-14",
                    "growth_stage": "flowering", "camera_type": "test", "consent_status": "verified", "collector_id": "COL_01",
                    "original_sha256": _sha256_file(str(self.root / rel)), "dataset_partition": part, "plant_id": f"{farm}_P{p:03d}",
                    "visit_id": f"{farm}_V1", "photo_view": "leaf_upper", "variety": "unknown", "days_after_sowing": "60",
                    "severity": "none" if label == "healthy" else "mild", "recent_sprays": "none", "image_permission": "training", "commercial_use": "none",
                    "expert_id": "EXP_REV_01", "expert_label_date": "2027-09-01", "expert_confidence": "high",
                    "second_expert_id": "EXP_REV_02", "second_expert_label": label})

    @property
    def img(self):
        return self.t["image_metadata"]

    @property
    def farm(self):
        return self.t["farm_registry"]

    def save(self):
        for name, rows in self.t.items():
            F.write_table(self.root / f"{name}.csv", F.TABLES[name], rows)
        return self

    def check(self, **kw):
        self.save()
        return F.check(self.root, self.root.parent / "report", today=TODAY, **kw)


@pytest.fixture
def d(tmp_path):
    return Data(tmp_path)


def codes(report):
    return {e["code"] for e in report["errors"]}


def test_valid_dataset_passes_every_gate(d):
    r = d.check()
    assert not r["errors"] and not r["warnings"], (r["errors"], r["warnings"])
    assert r["usable_with_product_development_permission"] == r["usable_with_deployment_permission"] == 0  # nobody ticked a commercial box
    assert r["training_allowed"] and r["usable_for_training"] == 16  # the 8 test photos are never used for training
    assert r["collections"] == {"cotton/other_disease": 6, "cotton/healthy": 6, "cotton/supported_disease": 6, "groundnut/supported_disease": 6}


def test_new_dataset_is_empty_and_not_ready(tmp_path):
    F.init(tmp_path / "new")
    r = F.check(tmp_path / "new", tmp_path / "report", today=TODAY)
    assert r["photos"] == 0 and not r["errors"] and not r["training_allowed"]
    with pytest.raises(SystemExit):
        F.init(tmp_path / "new")


def test_dataset_cannot_be_created_inside_git():
    with pytest.raises(SystemExit, match="outside Git"):
        F.init(Path(__file__).parent / "never_created")
    assert not (Path(__file__).parent / "never_created").exists()


def _set(table, n, **values):
    return lambda d: d.t[table][n].update(values)


def _corrupt(d):
    (d.root / d.img[0]["image_relative_path"]).write_bytes(b"not an image")


def _small(d):
    _photo(d.root / d.img[0]["image_relative_path"], 1, size=(100, 100))


def _copy_file(target):
    def change(d):
        a, b = d.root / d.img[0]["image_relative_path"], d.root / d.img[target]["image_relative_path"]
        b.write_bytes(a.read_bytes())
        d.img[target]["original_sha256"] = d.img[0]["original_sha256"]
    return change


def _near_copy(d):  # the same picture saved again, in another farm and group
    a, b = d.root / d.img[0]["image_relative_path"], d.root / d.img[23]["image_relative_path"]
    Image.open(a).save(b, quality=60)
    d.img[23]["original_sha256"] = _sha256_file(str(b))


def _adjudicate(**values):
    def change(d):
        row = d.img[0]
        row["second_expert_label"] = TARGET
        d.t["expert_disagreements"].append({
            "plant_id": row["plant_id"], "visit_id": row["visit_id"], "expert_a": "EXP_REV_01", "label_a": MILDEW, "expert_b": "EXP_REV_02",
            "label_b": TARGET, "status": "resolved", "final_label": MILDEW, "adjudicator_id": "EXP_REV_03", "decided_on": "2027-09-05",
            "reason": "powder under the leaf", **values})
    return change


def _lab(result=BUD, **values):
    def change(d):
        d.img[3].update(expert_confirmed_label=BUD, second_expert_label=BUD, lab_test="as in the report", lab_result=BUD)
        d.t["lab_samples"].append({
            "lab_sample_id": "LAB_GJ_001", "plant_id": d.img[3]["plant_id"], "visit_id": d.img[3]["visit_id"], "crop_type": "groundnut",
            "suspected_label": BUD, "sample_part": "test", "collected_on": "2027-08-14", "collector_id": "COL_01", "storage": "test",
            "handed_over_on": "2027-08-15", "handed_over_by": "COL_01", "laboratory_code": "LAB_01", "received_on": "2027-08-16",
            "condition_received": "acceptable", "test_method": "test", "controls_passed": "yes", "result_label": result,
            "reported_on": "2027-08-25", "report_id": "R1", **values})
    return change


I, G = "image_metadata", "farm_registry"
MISTAKES = {
    "corrupt photo": (_corrupt, "unreadable_photo"),
    "small photo": (_small, "photo_too_small"),
    "changed file": (lambda d: _photo(d.root / d.img[0]["image_relative_path"], 777), "file_changed"),
    "missing file": (lambda d: (d.root / d.img[0]["image_relative_path"]).unlink(), "missing_file"),
    "photo without a row": (lambda d: d.img.pop(0), "photo_without_row"),
    "same id twice": (_set(I, 0, image_id="IMG_GJ_0002"), "duplicate_id"),
    "missing value": (_set(I, 0, camera_type=""), "missing_value"),
    "bad date format": (_set(I, 0, collection_date="14-08-2027"), "invalid_value"),
    "stage of the other crop": (_set(I, 0, growth_stage="pegging"), "invalid_value"),
    "future date": (_set(I, 0, collection_date="2028-01-01"), "future_date"),
    "unsupported label": (_set(I, 0, expert_confirmed_label="grey_mildew"), "unsupported_label"),
    "label of the other crop": (_set(I, 3, expert_confirmed_label=MILDEW), "unsupported_label"),
    "guess outside the list": (_set(I, 0, suspected_condition="some spots"), "unsupported_label"),
    "no photo consent": (_set(I, 0, consent_status="pending"), "no_consent"),
    "no farm consent": (_set(G, 0, collection_consent_status="pending"), "no_consent"),
    "consent withdrawn": (_set(G, 0, withdrawal_date="2027-10-01"), "consent_withdrawn"),
    "photo before consent": (_set(G, 0, consent_date="2027-08-20"), "photo_before_consent"),
    "wider permission than the farmer gave": (_set(I, 0, image_permission="training_and_sharing"), "permission_too_wide"),
    "testing-only photo in training": (_set(I, 23, image_permission="testing_only"), "training_not_permitted"),
    "collector did not agree": (_set("collector_registry", 0, agreement_status="pending"), "no_collector_agreement"),
    "unknown farm": (lambda d: d.farm.pop(0), "unknown_farm"),
    "plant of another farm": (_set(I, 0, plant_id="FARM_GJ_002_P001"), "codes_do_not_match"),
    "expert not checked": (_set("expert_registry", 0, credentials_status="pending"), "expert_not_verified"),
    "expert for another crop": (_set("expert_registry", 0, crops="groundnut"), "expert_not_verified"),
    "confirmed without an expert": (_set(I, 0, expert_id=""), "incomplete_expert_label"),
    "label before photo": (_set(I, 0, expert_label_date="2027-08-01"), "label_before_photo"),
    "label while pending": (_set(I, 0, expert_review_status="pending"), "label_without_review"),
    "virus without a laboratory": (_set(I, 3, expert_confirmed_label=BUD, second_expert_label=BUD), "laboratory_result_needed"),
    "laboratory result without a report": (_set(I, 3, expert_confirmed_label=BUD, second_expert_label=BUD, lab_result=BUD), "no_laboratory_report"),
    "report about another plant": (_lab(plant_id="FARM_GJ_002_P004", visit_id="FARM_GJ_002_V1"), "no_laboratory_report"),
    "report names another disease": (_lab(result="GROUNDNUT_STEM_NECROSIS"), "no_laboratory_report"),
    "sample with a missing handover": (_lab(received_on=""), "broken_sample_record"),
    "sample damaged on arrival": (_lab(condition_received="damaged"), "broken_sample_record"),
    "test controls not reported": (_lab(controls_passed="not_stated"), "broken_sample_record"),
    "sample received before it was sent": (_lab(received_on="2027-08-14"), "sample_dates_out_of_order"),
    "sample of an unknown plant": (_lab(plant_id="FARM_GJ_001_P099"), "unknown_reference"),
    "two different laboratory results": (lambda d: (_lab()(d), _lab(lab_sample_id="LAB_GJ_002", result="GROUNDNUT_STEM_NECROSIS")(d)), "laboratory_results_differ"),
    "commercial use the farmer refused": (_set(I, 0, commercial_use="product_development"), "permission_too_wide"),
    "sale when only development was allowed": (lambda d: (_set(G, 0, commercial_use="product_development")(d),
                                                         _set(I, 0, commercial_use="commercial_deployment")(d)), "permission_too_wide"),
    "commercial use without training": (lambda d: (_set(G, 0, commercial_use="product_development")(d),
                                                  _set(I, 0, commercial_use="product_development", image_permission="testing_only")(d)), "permissions_do_not_fit"),
    "commercial answer that is not a step": (_set(G, 0, commercial_use="yes"), "invalid_value"),
    "commercial question left empty": (_set(G, 0, commercial_use=""), "missing_value"),
    "healthy but severe": (_set(I, 1, severity="severe"), "healthy_mismatch"),
    "expert reviewed twice": (_set(I, 0, second_expert_id="EXP_REV_01"), "invalid_second_review"),
    "open disagreement": (_set(I, 0, second_expert_label=TARGET), "disagreement_not_resolved"),
    "decision without a reason": (_adjudicate(reason=""), "incomplete_adjudication"),
    "decision for another label": (_adjudicate(final_label=TARGET), "disagreement_not_resolved"),
    "unknown case not logged": (_set(I, 0, disease_known_status="suspected_unknown"), "unknown_case_not_logged"),
    "phone number": (_set(G, 0, notes="call 98765 43210"), "personal_data"),
    "coordinates": (_set(I, 0, notes="21.52223, 70.45794"), "personal_data"),
    "template row left in": (_set(G, 0, notes="Template example row - replace before collection"), "example_row"),
    "exact copy": (_copy_file(1), "exact_copy"),
    "exact copy across groups": (_copy_file(23), "copy_across_groups"),
    "near copy across groups": (_near_copy, "copy_across_groups"),
    "farm in two groups": (_set(I, 0, dataset_partition="train"), "split_leakage"),
    "related farms in two groups": (_set(G, 0, farm_group_id="FGRP_GJ_006"), "split_leakage"),
}


@pytest.mark.parametrize("name", MISTAKES)
def test_each_mistake_is_caught_and_blocks_training(d, name):
    change, code = MISTAKES[name]
    change(d)
    r = d.check()
    assert code in codes(r), r["errors"]
    assert not r["training_allowed"]


def test_resolved_disagreement_is_accepted(d):
    _adjudicate()(d)
    assert not d.check()["errors"]


def test_virus_with_a_laboratory_result_is_accepted(d):
    _lab()(d)
    assert not d.check()["errors"]


def test_commercial_use_is_counted_apart_from_training(d):
    d.farm[5]["commercial_use"] = "commercial_deployment"
    d.img[23]["commercial_use"] = "commercial_deployment"
    d.img[22]["commercial_use"] = "product_development"
    r = d.check()
    assert not r["errors"] and r["usable_for_training"] == 16
    assert (r["usable_with_product_development_permission"], r["usable_with_deployment_permission"]) == (2, 1)


def test_person_can_clear_a_false_similar_pair(d):
    _near_copy(d)
    d.t["duplicate_decisions"].append({"image_id_a": "IMG_GJ_0024", "image_id_b": "IMG_GJ_0001", "decision": "different_subject",
                                       "decided_by": "COL_01", "decided_on": "2027-09-01"})
    assert not d.check()["errors"]


def test_unreviewed_and_uncertain_photos_are_kept_but_not_used(d):
    d.img[23].update(expert_review_status="pending", **dict.fromkeys(
        ("expert_confirmed_label", "expert_id", "expert_label_date", "expert_confidence", "second_expert_id", "second_expert_label"), ""))
    d.img[22].update(expert_confirmed_label="unknown_unresolved", second_expert_label="unknown_unresolved", disease_known_status="confirmed_unknown")
    d.t["unknown_cases"].append({"unknown_case_id": "UNK_GJ_0001", "image_id": d.img[22]["image_id"], "symptom_description": "odd marks"})
    d.img[21]["expert_confidence"] = "low"
    r = d.check()
    assert not r["errors"]
    status = {s["image_id"]: s for s in r["photo_status"]}
    assert [status[f"IMG_GJ_00{n}"]["usable_for_training"] for n in (22, 23, 24)] == ["no"] * 3
    assert (status["IMG_GJ_0024"]["collection"], status["IMG_GJ_0023"]["collection"]) == ("awaiting_expert", "unknown_or_uncertain")


def test_camera_data_gives_warnings_not_errors(d):
    for n, kw in ((0, {"gps": True}), (1, {"taken": None}), (2, {"taken": "2027:08:01 09:00:00"})):
        path = d.root / d.img[n]["image_relative_path"]
        _photo(path, n + 1, **kw)
        d.img[n]["original_sha256"] = _sha256_file(str(path))
    r = d.check()
    assert not r["errors"] and {w["code"] for w in r["warnings"]} == {"location_in_photo", "no_camera_date", "camera_date_differs"}


def test_photo_from_an_existing_dataset_is_refused(d, tmp_path):
    known = tmp_path / "known"
    known.mkdir()
    (known / "old.jpg").write_bytes((d.root / d.img[5]["image_relative_path"]).read_bytes())
    assert "in_existing_dataset" in codes(d.check(reference_dir=known))


def test_excel_file_with_byte_order_mark_is_read(d):
    d.save()
    path = d.root / "image_metadata.csv"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert not F.check(d.root, d.root.parent / "report", today=TODAY)["errors"]


def test_split_keeps_farm_groups_together_and_is_repeatable(d):
    for r in d.img:
        r["dataset_partition"] = "unassigned"
    d.farm[1]["farm_group_id"] = "FGRP_GJ_001"
    d.save()
    before = (d.root / "image_metadata.csv").read_bytes()
    one, two = F.split(d.root, d.root.parent / "s1"), F.split(d.root, d.root.parent / "s2")
    assert one == two and sorted(one["groups"].values()) == ["test", "test", "train", "train", "validation"]
    assert one["missing_from_test"] == [] and (d.root / "image_metadata.csv").read_bytes() == before
    d.t["image_metadata"] = F.read_table(d.root.parent / "s1" / "image_metadata.proposed_split.csv")[1]
    assert not d.check()["errors"]


def test_split_never_moves_an_assigned_farm_and_needs_enough_farms(d):
    for r in d.img[4:]:
        r["dataset_partition"] = "unassigned"
    d.save()
    assert F.split(d.root, d.root.parent / "s")["groups"]["FGRP_GJ_001"] == "test"
    d.img[:] = d.img[:16]
    d.save()
    with pytest.raises(SystemExit, match="at least 5"):
        F.split(d.root, d.root.parent / "s")


def test_frozen_version_is_never_overwritten_and_changes_show(d):
    d.save()
    F.freeze(d.root, d.root.parent / "report", "1.0.0", today=TODAY)
    assert F.verify(d.root, "1.0.0") == []
    with pytest.raises(SystemExit, match="already exists"):
        F.freeze(d.root, d.root.parent / "report", "1.0.0", today=TODAY)
    _corrupt(d)
    assert F.verify(d.root, "1.0.0") == [d.img[0]["image_relative_path"]]
    with pytest.raises(SystemExit, match="Not frozen"):
        F.freeze(d.root, d.root.parent / "report", "1.0.1", today=TODAY)


def test_audit_tool_does_not_accept_rejected_or_disputed_labels(d):
    for n, status in enumerate(("rejected", "disagreement", "")):
        d.img[n]["expert_review_status"] = status
    d.save()
    assert run_audit(str(d.root), str(d.root.parent / "audit"))["acceptance_counts"] == {
        "excluded_documented": 1, "pending_expert_review": 2, "accepted_for_evaluation": 21}


# ---- expert review

@pytest.fixture
def review(d, tmp_path):
    for r in d.img:
        r.update(expert_review_status="pending", suspected_condition="unknown", notes="SECRET_NOTE", **dict.fromkeys(
            ("expert_confirmed_label", "expert_id", "expert_label_date", "expert_confidence", "second_expert_id", "second_expert_label"), ""))
    d.img[0]["suspected_condition"] = MILDEW
    path = d.root / d.img[0]["image_relative_path"]
    _photo(path, 1, gps=True)
    d.img[0]["original_sha256"] = _sha256_file(str(path))
    d.img[1]["consent_status"] = "pending"
    d.save()
    out = R.blind(d.root, tmp_path / "package", tmp_path / "key", rng=random.Random(1), today=TODAY)
    return tmp_path, out


def _answer(tmp, reviewer, expert, labels, **extra):
    """labels: subject -> label"""
    path = tmp / "package" / reviewer / "review_sheet.csv"
    _, key = F.read_table(tmp / "key" / "case_key.csv")
    subject = {k["case_id"]: k["subject"] for k in key if k["reviewer"] == reviewer}
    GROUNDNUT = {k["subject"] for k in key if k["crop_type"] == "groundnut"}
    _, rows = F.read_table(path)
    for r in rows:
        if subject[r["case_id"]] in labels:
            r.update(expert_id=expert, label=labels[subject[r["case_id"]]], confidence="high", reviewed_on="2027-09-01",
                     **{"crop_seen": subject[r["case_id"]] in GROUNDNUT and "groundnut" or "cotton", "reasoning": "spots", "other_possible_labels": "", **extra})
    F.write_table(path, R.SHEET, rows)


def test_package_hides_the_answer_and_the_source(review):
    tmp, out = review
    assert out == {"reviewer_1_cases": 23, "reviewer_2_cases": 6, "photos_left_out_with_errors": 1}  # no consent, so not sent
    text = "".join(p.read_text(encoding="utf-8") for p in (tmp / "package").rglob("*.csv"))
    assert not any(word in text for word in ("FARM_GJ", "IMG_GJ", "suspected", "SECRET_NOTE", MILDEW, "predict", "EXP_REV"))
    for p in (tmp / "package").rglob("*.jpg"):
        assert p.name.startswith("CASE-") and not Image.open(p).getexif()
    codes_1, codes_2 = ({p.name[:13] for p in (tmp / "package" / r / "photos").iterdir()} for r in ("reviewer_1", "reviewer_2"))
    assert not codes_1 & codes_2
    assert not list((tmp / "package").rglob("*key*"))


def test_pilot_can_ask_both_experts_about_every_plant(review):
    tmp, _ = review
    out = R.blind(tmp / "data", tmp / "p2", tmp / "k2", rng=random.Random(1), today=TODAY, second_share=1)
    assert out["reviewer_1_cases"] == out["reviewer_2_cases"] == 23


def test_key_cannot_sit_next_to_the_package(d, tmp_path):
    with pytest.raises(SystemExit, match="apart"):
        R._package({"a": ({"crop_type": "cotton"}, [])}, tmp_path / "p", tmp_path / "p" / "key", random.Random(1))


def test_compare_reports_disagreement_and_hides_unfinished_predictions(review):
    tmp, _ = review
    _, key = F.read_table(tmp / "key" / "case_key.csv")
    double = [k for k in key if k["reviewer"] == "reviewer_2"]
    cotton = [k["subject"] for k in double if k["crop_type"] == "cotton"]
    truth = {k["subject"]: "COTTON_BACTERIAL_BLIGHT" if k["crop_type"] == "cotton" else BUD for k in key}
    waiting = next(k["subject"] for k in key if k["subject"] not in {x["subject"] for x in double} and k["crop_type"] == "cotton")
    _answer(tmp, "reviewer_1", "EXP_REV_01", {s: v for s, v in truth.items() if s != waiting})
    _answer(tmp, "reviewer_2", "EXP_REV_02", {k["subject"]: truth[k["subject"]] for k in double} | {cotton[0]: MILDEW})
    first = {k["subject"]: k["image_id"] for k in key if k["reviewer"] == "reviewer_1"}
    F.write_table(tmp / "pred.csv", R.PREDICTIONS, [
        {"image_id": i, "model_version": "V1", "predicted_class": "bacterial_blight" if "COTTON" in truth[s] else "rosette_virus"} for s, i in first.items()])
    s = R.compare(tmp / "package", tmp / "key", tmp / "out", tmp / "pred.csv")
    assert s["review_status"] == {"ready_to_confirm": 15, "disagreement": 1, "awaiting_first_review": 1, "awaiting_laboratory": 6}
    assert s["double_reviewed"] == 6 and s["experts_agree"] == 5 and 0 < s["cohen_kappa"] < 1
    assert s["model_agrees"] == {"yes": 15, "disputed_class": 6}
    _, log = F.read_table(tmp / "out" / "expert_disagreements.csv")
    assert [(r["label_a"], r["label_b"], r["status"], r["final_label"], r["reasoning_b"]) for r in log] == [("COTTON_BACTERIAL_BLIGHT", MILDEW, "open", "", "spots")]
    _, shown = F.read_table(tmp / "out" / "model_comparison.csv")
    assert not {first[waiting], first[cotton[0]]} & {r["image_id"] for r in shown}
    _, proposed = F.read_table(tmp / "out" / "proposed_labels.csv")
    assert all(bool(p["expert_confirmed_label"]) == (p["review_status"] == "ready_to_confirm") for p in proposed)


def test_bad_answers_and_one_expert_in_both_sheets(review):
    tmp, _ = review
    subjects = {k["subject"]: "grey mildew" for k in F.read_table(tmp / "key" / "case_key.csv")[1]}
    _answer(tmp, "reviewer_1", "Dr Somebody", subjects)
    s = R.compare(tmp / "package", tmp / "key", tmp / "out")
    assert s["answer_problems"] == 23 and s["review_status"] == {"awaiting_first_review": 23}
    good = dict.fromkeys(subjects, "unknown_unresolved")
    for wrong in ({"reasoning": ""}, {"crop_seen": "wheat"}, {"crop_seen": "other"}, {"other_possible_labels": "some rot"}):
        _answer(tmp, "reviewer_1", "EXP_REV_01", good, **wrong)
        assert R.compare(tmp / "package", tmp / "key", tmp / "out")["answer_problems"] == 23, wrong
    _answer(tmp, "reviewer_1", "EXP_REV_01", good)
    _answer(tmp, "reviewer_2", "EXP_REV_01", good)
    with pytest.raises(SystemExit, match="same expert"):
        R.compare(tmp / "package", tmp / "key", tmp / "out")


@pytest.fixture
def trial(tmp_path, monkeypatch):
    """A made-up stand-in for the public datasets, so this test needs no downloaded photos."""
    n = 0
    for crop, source, classes in (("cotton", "mendeley_sar_cld_2024", ["bacterial_blight", "healthy", "curl_virus"]),
                                  ("groundnut", "groundnut_mendeley_10361", ["rust", "healthy"])):
        rows = []
        for c in classes:
            for _ in range(6):
                n += 1
                rel = f"raw/{c}/SECRET_{n}.jpg"
                _photo(tmp_path / rel, n, gps=True)
                rows.append({"original_image_path": rel.replace("/", "\\"), "crop": crop, "unified_class": c, "original_class": c, "source_dataset": source,
                             "dup_group_id": n, "split": "test", "is_augmented": "False", "license": "CC BY 4.0 (test)"})
        rows += [{**rows[0], "dup_group_id": 900 + i, "original_image_path": "raw/none.jpg", **bad} for i, bad in enumerate(
            ({"source_dataset": "unclear"}, {"license": "CC BY-NC 4.0"}, {"split": "train"}, {"is_augmented": "True"}))]
        table = tmp_path / "ml" / "datasets" / "processed" / crop / "metadata.csv"
        table.parent.mkdir(parents=True)
        F.write_table(table, rows[0], rows)
    monkeypatch.setattr(B, "_labels", lambda names=B._labels(): names)
    monkeypatch.setattr(B, "ROOT", tmp_path)
    assert B.build(tmp_path / "package", tmp_path / "key", random.Random(3)) == {"reviewer_1_cases": 20, "reviewer_2_cases": 20}
    return tmp_path


def test_public_trial_hides_answers_and_credits_the_authors(trial):
    _, manifest = F.read_table(trial / "key" / "licence_and_source_manifest.csv")
    assert len({m["original_sha256"] for m in manifest}) == 20 and {m["licence"] for m in manifest} == {"CC BY 4.0"}
    assert {m["crop"]: [x["crop"] for x in manifest].count(m["crop"]) for m in manifest} == {"cotton": 10, "groundnut": 10}
    orders = []
    for reviewer in ("reviewer_1", "reviewer_2"):
        folder = trial / "package" / reviewer
        assert {p.name for p in folder.iterdir()} == {"photos", "review_sheet.csv", "START_HERE.html", "bud_necrosis_questions.csv"}
        text = "".join(p.read_text(encoding="utf-8") for p in folder.iterdir() if p.is_file())
        assert not any(word in text for word in ("SECRET", "TRIAL_", "raw/", "curl_virus", "bacterial_blight", "published_label", str(trial)))
        assert all(url in text for _, url in B.SOURCES.values()) and "Changes made" in text and "suspected from the photo" in text
        assert "may become a commercial product" in text and "has not been decided or approved" in text
        _, sheet = F.read_table(folder / "review_sheet.csv")
        assert len(sheet) == 20 and not any(r[c] for r in sheet for c in R.SHEET[2:])  # the crop is a question too
        assert not any(Image.open(p).getexif() for p in (folder / "photos").iterdir())
        orders.append([r["case_id"] for r in sheet])
    assert not set(orders[0]) & set(orders[1])


def test_public_trial_can_be_compared_with_the_published_labels(trial):
    _, key = F.read_table(trial / "key" / "case_key.csv")
    unsure = {k["subject"]: "unknown_unresolved" for k in key}
    for n in (1, 2):
        _answer(trial, f"reviewer_{n}", f"EXP_REV_0{n}", unsure | {key[0]["subject"]: "healthy"})
    s = R.compare(trial / "package", trial / "key", trial / "out", trial / "key" / "published_labels.csv")
    assert s["double_reviewed"] == s["experts_agree"] == 20 and s["model_agrees"]["not_comparable"] == 19


@pytest.mark.parametrize("predicted,label,result", [
    ("rust", "GROUNDNUT_RUST", "yes"), ("rust", "GROUNDNUT_EARLY_LEAF_SPOT", "no"), ("leaf_spot_combined", "GROUNDNUT_LATE_LEAF_SPOT", "yes"),
    ("healthy", "healthy", "yes"), ("rust", "healthy", "no"), ("rust", BUD, "disease_not_in_model"),
    ("rosette_virus", BUD, "disputed_class"), ("rust", "unknown_unresolved", "not_comparable"), ("", "healthy", "no_prediction")])
def test_model_match_rules(predicted, label, result):
    assert R._match("groundnut", predicted, label) == result


def test_kappa():
    assert R.kappa([]) is None and R.kappa([("a", "a")]) is None
    assert R.kappa([("a", "a"), ("b", "b")]) == 1 and R.kappa([("a", "b"), ("b", "a")]) == -1


def test_schema_covers_every_kit_column():
    kit = Path(__file__).parents[3] / "docs" / "ai-audit" / "e6-field-validation" / "collection"
    for name, file in (("farm_registry", "FARM_REGISTRY_TEMPLATE.csv"), ("image_metadata", "IMAGE_METADATA_TEMPLATE.csv"), ("unknown_cases", "UNKNOWN_CASES_TEMPLATE.csv")):
        with open(kit / file, encoding="utf-8", newline="") as f:
            columns = next(csv.reader(f))
        assert list(F.TABLES[name])[:len(columns)] == columns
