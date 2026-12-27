"""A SYNTHETIC world for the tests: invented farms, plants, reviewers and readings. Every code carries _SYN_ and nothing here was ever observed."""

import copy
import functools
import json
from datetime import datetime, timedelta, timezone

from ml.experiments.e6_field_collection.field_dataset import TABLES as PHOTO_TABLES, write_table
from ml.field_validation.collection import dataset as D
from ml.field_validation.common import REAL, SYNTHETIC
from ml.field_validation.expert_review import identity, materials
from ml.field_validation.reports.readiness import Inspection
from ml.field_validation.schemas import TABLES
from ml.pipeline.common import read_json

NOW = datetime(2028, 1, 15, 6, 30, tzinfo=timezone.utc)
DISTRICTS = ("Rajkot", "Amreli", "Junagadh")


@functools.cache
def _project_materials() -> dict:
    return materials.everything()


class FakeLogin:
    """Stands in for the login system that does not exist yet. FOR TESTS ONLY."""

    def __init__(self):
        self.signed = {}

    def sign(self, record: dict, person: str, *may, is_person=True) -> dict:
        reference = f"FAKE-LOGIN-{len(self.signed) + 1}"
        self.signed[reference] = (identity.digest(record), identity.Confirmation(person, is_person, frozenset(may)))
        record["approval_reference"] = reference
        return record

    def confirm(self, reference, digest):
        found = self.signed.get(reference)
        return found[1] if found and found[0] == digest else None


def agreed_policy(login, **changes) -> dict:
    """The proposals taken as agreed, only so that the tests can go on. 365 days is a test value."""
    data = read_json(D.TEMPLATES / "review_policy.json")
    for name, rule in data["rules"].items():
        rule["agreed"] = changes.get(name, rule["proposal"] or 365)
    data.update(status="POLICY_APPROVED", approved_by="LEAD_TEST", approved_on="2027-05-01")
    return login.sign(data, "LEAD_TEST", "review_policy")


def reviewer(number: int, **changes) -> dict:
    return {**dict.fromkeys(TABLES["reviewers"], ""), "reviewer_id": f"EXP_REV_{number:02d}", "role": "plant_pathologist", "qualification": "invented degree", "crops": "cotton;groundnut",
            "credentials_status": "verified", "credentials_checked_on": "2027-05-02", "conflict_of_interest": "none", **changes}


class World:
    """Three farms with two plants each, one photo and one visit for each plant. Change `rows`, then ask for the inspection."""

    def __init__(self, folder, crop="cotton", label="COTTON_RUST", farms=3, plants=2):
        self.folder, self.login, self.crop = folder, FakeLogin(), crop
        D.init(folder, SYNTHETIC)
        self.policy = agreed_policy(self.login)
        self.rows = {t: [] for t in (*TABLES, *PHOTO_TABLES)}
        self.rows["reviewers"] = [reviewer(1), reviewer(2)]
        for f in range(1, farms + 1):
            farm = f"FARM_SYN_{f:03d}"
            self.rows["farm_registry"].append(dict.fromkeys(PHOTO_TABLES["farm_registry"], "") | {
                "farm_id": farm, "district": DISTRICTS[(f - 1) % 3], "taluka": "invented", "village_code": "VIL_001", "crop_types": crop, "collection_consent_status": "verified",
                "collection_start_date": "2027-07-01", "collector_id": "COL_01", "farm_group_id": f"FGRP_SYN_{f:03d}", "consent_record_id": f"CONSENT_SYN_{f:03d}",
                "consent_form_version": "test", "consent_date": "2027-06-01", "image_permission": "testing_only", "commercial_use": "none"})
            for p in range(1, plants + 1):
                n = (f - 1) * plants + p
                self.rows["image_metadata"].append(dict.fromkeys(PHOTO_TABLES["image_metadata"], "") | {
                    "image_id": f"IMG_SYN_{n:04d}", "farm_id": farm, "image_relative_path": f"raw/{farm}/SYNTHETIC_{n}.jpg", "crop_type": crop, "plant_part": "leaf", "suspected_condition": label,
                    "expert_review_status": "pending", "collection_date": "2027-08-10", "growth_stage": "flowering", "camera_type": f"phone-{f % 2}", "consent_status": "verified",
                    "collector_id": "COL_01", "original_sha256": f"{n:064x}", "dataset_partition": "test", "plant_id": f"{farm}_P{p:03d}", "visit_id": f"{farm}_V1", "severity": "mild", "photo_view": "leaf_upper",
                    "image_permission": "testing_only", "image_quality_status": "usable", "lighting_condition": "shade", "commercial_use": "none"})
                self.rows["observations"].append(dict.fromkeys(TABLES["observations"], "") | {
                    "observation_id": f"OBS_SYN_{n:04d}", "crop": crop, "condition_label": label, "label_certainty": "suspected", "observed_on": "2027-08-10", "observed_time": "09:30",
                    "region": "Gujarat", "district": DISTRICTS[(f - 1) % 3], "farm_id": farm, "farm_group_id": f"FGRP_SYN_{f:03d}", "field_id": f"{farm}_F01", "plant_id": f"{farm}_P{p:03d}",
                    "visit_id": f"{farm}_V1", "growth_stage": "flowering", "image_ids": f"IMG_SYN_{n:04d}", "capture_device": f"phone-{f % 2}", "capture_method": "phone_camera",
                    "observer_role": "trained_collector", "expert_verification": "not_reviewed", "sensor_calibration": "no_sensor", "data_origin": SYNTHETIC,
                    "consent_ref": f"CONSENT_SYN_{f:03d}", "dataset_version": "unreleased", "provenance_ref": "invented-sheet-1"})

    def save(self):
        for name, rows in self.rows.items():
            write_table(self.folder / f"{name}.csv", {**TABLES, **PHOTO_TABLES}[name], rows)
        (self.folder / "review_policy.json").write_text(json.dumps(self.policy), encoding="utf-8")
        return self

    def inspect(self, login=None, now=NOW) -> Inspection:
        self.save()
        return Inspection(self.folder, login or self.login, now)

    def codes(self) -> set:
        return self.inspect().problems.codes()

    def material(self, subject_type, subject_id) -> dict:
        own = materials.observations(self.rows["observations"], self.rows["image_metadata"])
        return {**_project_materials(), **own}[subject_type, subject_id]

    def review(self, person: int, subject_id: str, decision="APPROVED", subject_type="kb_entry", category="disease_identity", sign=True, **changes) -> dict:
        m = self.material(subject_type, subject_id)
        r = {**dict.fromkeys(TABLES["expert_reviews"], ""), "review_id": f"REV_SYN_{len(self.rows['expert_reviews']) + 1:04d}", "reviewer_id": f"EXP_REV_{person:02d}",
             "reviewed_at": f"2027-09-01T10:00:{len(self.rows['expert_reviews']) % 60:02d}+05:30", "review_kind": "independent", "category": category, "subject_type": subject_type, "subject_id": subject_id,
             "crop": m["crop"], "geographic_scope": "Gujarat", "evidence_reviewed": "invented evidence", "decision": decision, "explanation": "invented reason", "certainty": "high",
             "conflict_of_interest": "none", "material_version": m["version"] or "photos", "material_sha256": m["sha256"], **changes}
        if sign:
            self.login.sign(r, r["reviewer_id"], "expert_review")
        self.rows["expert_reviews"].append(r)
        return r

    def label(self, observation: dict, *people, label=None, **changes) -> None:
        """Reviews of the photos of one observation, one for each person."""
        for person in people:
            self.review(person, observation["observation_id"], subject_type="observation", condition_label=label or observation["condition_label"], **changes)

    def confirm_all(self) -> "World":
        """Two signed reviews for every observation, and rows that say so."""
        for o in self.rows["observations"]:
            self.label(o, 1, 2)
            o.update(label_certainty="expert_confirmed", expert_verification="verified")
        return self

    def reading(self, at: datetime, value, parameter="relative_humidity", kind="RELATIVE_HUMIDITY", unit="percent", farm=1, **changes) -> dict:
        r = {**dict.fromkeys(TABLES["environment_readings"], ""), "reading_id": f"RDG_SYN_{len(self.rows['environment_readings']) + 1:05d}", "environment_series_id": f"ENV_SYN_{farm:03d}",
             "farm_id": f"FARM_SYN_{farm:03d}", "field_id": f"FARM_SYN_{farm:03d}_F01", "sensor_id": f"SEN_SYN_{farm:02d}", "parameter": parameter, "measurement_type": kind, "unit": unit,
             "value": str(value), "measured_at": at.isoformat(), "received_at": (at + timedelta(minutes=1)).isoformat(), "calibration_status": "CALIBRATED", "calibration_ref": "invented-certificate",
             "data_origin": SYNTHETIC, **changes}
        self.rows["environment_readings"].append(r)
        return r


def as_real(world: World) -> World:
    """The same invented rows dressed up as field data, to test that they are refused. Nothing leaves the temporary folder of the test."""
    other = copy.copy(world)
    text = json.dumps(world.rows).replace("_SYN_", "_GJ_").replace(SYNTHETIC, REAL)
    other.rows = json.loads(text)
    world.save()
    (world.folder / D.MANIFEST).write_text(json.dumps({"schema_version": "test", "data_origin": REAL}), encoding="utf-8")
    return other


def case(n: int, truth="rust", crop="groundnut", label=None, confidence=0.95, status="ACCEPTED", farm=None, asked=None, condition=None, **changes) -> dict:
    """One invented result for the evaluation tests, in the form of analysis/cases.py."""
    from ml.field_validation.analysis.cases import CLASS_MAP, agrees

    asked, label, entries = asked or crop, truth if label is None else label, CLASS_MAP.get(crop, {}).get(truth, {}).get("disease_ids", [])
    out = {"photo_id": f"SYNTHETIC_{n}__{asked}", "observation_id": f"OBS_SYN_{n:04d}", "crop": crop, "asked_crop": asked, "condition": condition or (entries[0] if entries else truth),
           "entries": entries, "truth": truth if entries or truth == "healthy" else "", "not_judged": "" if entries or truth == "healthy" else "NOT_A_MODEL_CLASS", "verified": True, "experts_undecided": False,
           "plant": True, "poor": False, "farm_group": f"FGRP_SYN_{n if farm is None else farm:03d}", "farm_id": f"FARM_SYN_{n if farm is None else farm:03d}", "plant_id": f"PLANT_SYN_{n}",
           "visit_id": "V1", "district": "Rajkot", "month": "2027-08", "part": "test", "device": "phone-1", "lighting": "shade", "background": "dark_soil", "growth_stage": "flowering", "severity": "mild",
           "status": status, "shown": status == "ACCEPTED", "label": label, "confidence": confidence, "warned": False}
    out.update(changes)
    out["right"] = out["verified"] and asked == crop and agrees(crop, out["truth"], label)
    return out
