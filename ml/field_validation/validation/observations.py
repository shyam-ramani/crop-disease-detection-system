"""Check observations against each other, the photo tables, the consent table and the review records."""

from ml.experiments.e6_field_collection.field_dataset import SCHEMA
from ml.field_validation.common import INDIA, Problems, items, moment
from ml.field_validation.expert_review.records import APPROVED, CONFLICT

CONFIRMED = ("expert_confirmed", "laboratory_confirmed")
UNNAMED = ("unknown", "mixed", "other", "unknown_unresolved", "unusable_photo")  # labels that name no single condition


def verification(decision: dict) -> str:
    """What the review records allow an observation to say about itself."""
    return {APPROVED: "verified", CONFLICT: "conflicting", "REJECTED": "rejected"}.get(decision["state"], "in_review") if decision["reviewed"] else "not_reviewed"


def confirmed(o: dict, decision: dict) -> bool:
    """Is this label proven? The row must say so, and valid approvals must name the same condition on the same crop."""
    return o["label_certainty"] in CONFIRMED and (decision["label"], decision["crop"]) == (o["condition_label"], o["crop"])


def case_type(o: dict) -> str:
    """The five kinds of cases of the field protocol. It repeats the row and proves nothing."""
    if o["condition_label"] in ("unknown", "unknown_unresolved"):
        return "unknown_disease"
    if o["label_certainty"] == "uncertain" or o["condition_label"] in UNNAMED:
        return "uncertain"
    if o["condition_label"] == "healthy":
        return "healthy"
    return "suspected" if o["label_certainty"] == "suspected" else "confirmed"


def _codes(problems, where, o) -> None:
    for column, mark in (("field_id", "_F"), ("plant_id", "_P"), ("visit_id", "_V")):
        if o[column] and not o[column].startswith(o["farm_id"] + mark):
            problems.add("codes_do_not_match", where, f"{column} does not start with {o['farm_id']}")


def _farm(problems, where, o, farm, day_column) -> None:
    if farm is None:
        problems.add("missing_consent", where, f"{o['farm_id']} is not in farm_registry.csv, so its consent cannot be checked")
        return
    if farm["withdrawal_date"] or farm["collection_consent_status"] == "withdrawn":
        problems.add("consent_withdrawn", where, "the farmer withdrew; follow the withdrawal steps")
    elif farm["collection_consent_status"] != "verified":
        problems.add("missing_consent", where, f"consent of {o['farm_id']} is '{farm['collection_consent_status']}'")
    elif not farm["consent_date"] or o[day_column] < farm["consent_date"]:
        problems.add("missing_consent", where, "the visit was before the consent")
    if o.get("consent_ref", farm["consent_record_id"]) != farm["consent_record_id"]:
        problems.add("missing_consent", where, f"consent_ref is not the form of {o['farm_id']}")
    for column in ("farm_group_id", "district"):
        if o.get(column, farm[column]) != farm[column]:
            problems.add("differs_from_farm_table", where, f"{column}: '{o[column]}' here, '{farm[column]}' there")


def _photos(problems, where, o, images, used) -> None:
    if o["image_ids"] and not (o["capture_device"] and o["capture_method"]):
        problems.add("missing_metadata", where, "photos need capture_device and capture_method")
    for image_id in items(o["image_ids"]):
        image = images.get(image_id)
        if image_id in used:
            problems.add("duplicate_observation", where, f"{image_id} already belongs to {used[image_id]}")
        used.setdefault(image_id, o["observation_id"])
        if image is None:
            problems.add("unknown_photo", where, f"{image_id} is not in image_metadata.csv")
            continue
        for ours, theirs in (("plant_id", "plant_id"), ("visit_id", "visit_id"), ("crop", "crop_type"), ("observed_on", "collection_date"), ("growth_stage", "growth_stage")):
            if o[ours] != image[theirs]:
                problems.add("differs_from_photo_table", where, f"{image_id}: {ours} is '{o[ours]}' here, '{image[theirs]}' there")


def _proves(sample, o) -> bool:
    """A laboratory result counts only for this plant and visit, and with a complete record from the field to the report."""
    return bool(sample) and (sample["plant_id"], sample["visit_id"], sample["result_label"]) == (o["plant_id"], o["visit_id"], o["condition_label"]) and all(
        sample[k] for k in ("collected_on", "handed_over_on", "handed_over_by", "received_on", "laboratory_code", "test_method", "report_id", "reported_on")) and (
        sample["condition_received"], sample["controls_passed"]) == ("acceptable", "yes")


def _label(problems, where, o, decision, sample) -> None:
    found, label, certainty = verification(decision), o["condition_label"], o["label_certainty"]
    if o["expert_verification"] != found:
        problems.add("verification_differs", where, f"the row says '{o['expert_verification']}', the review records show '{found}'")
    if found == "verified" and (decision["label"], decision["crop"]) != (label, o["crop"]):
        problems.add("label_not_verified", where, f"the experts agreed on {decision['label']} on {decision['crop']}")
    if certainty not in CONFIRMED:
        return
    if label == "unknown":
        problems.add("label_not_verified", where, "'unknown' cannot be confirmed; an expert uses unknown_unresolved")
    if found != "verified":
        problems.add("label_not_verified", where, f"no valid expert approval: {', '.join(decision['blocked_by'])}")
    if certainty == "expert_confirmed" and label in SCHEMA["lab_required"]:
        problems.add("laboratory_needed", where, f"{label} cannot be confirmed without a laboratory")
    if certainty == "laboratory_confirmed" and not _proves(sample, o):
        problems.add("label_not_verified", where, "no complete laboratory record of this plant and visit gives this result")


def _histories(readings: list) -> dict:
    """{sensor history: (its fields, the states of its sensors)}"""
    out = {}
    for r in readings:
        fields, states = out.setdefault(r["environment_series_id"], (set(), set()))
        fields.add(r["field_id"])
        states.add(r["calibration_status"])
    return out


def _sensors(problems, where, row, histories) -> None:
    """The sensor history that a row names must exist, stand in the same field, and be in the state that the row claims."""
    name = row["environment_series_id"]
    fields, states = histories.get(name, ((), set()))
    if name and row["field_id"] not in fields:
        problems.add("sensor_state_differs", where, f"{name} has no reading from this field")
    shown = "no_sensor" if not name else "not_calibrated" if states & {"UNCALIBRATED", "EXPIRED"} else "calibrated" if states == {"CALIBRATED"} else "unknown"
    claimed = row.get("sensor_calibration")  # surveys do not have this column, and an empty cell is already reported as missing
    if claimed and claimed != shown:
        problems.add("sensor_state_differs", where, f"the row says '{claimed}', the readings show '{shown}'")


def _first_readings(readings: list) -> dict:
    """{(sensor history, farm): day of its first reading}. A sensor in a farmer's field needs the farmer's consent like a photo."""
    out = {}
    for r in readings:
        if at := moment(r["measured_at"]):
            key, on = (r["environment_series_id"], r["farm_id"]), at.astimezone(INDIA).date().isoformat()
            out[key] = min(on, out.get(key, on))
    return out


def check(dataset, decisions: dict) -> Problems:
    """The tables on their own are checked by tables.py. This looks at what only shows when they are put side by side."""
    problems, photos = Problems(), dataset.photos
    farms, images = {f["farm_id"]: f for f in photos["farm_registry"]}, {i["image_id"]: i for i in photos["image_metadata"]}
    samples, plants, seen, used = {s["lab_sample_id"]: s for s in photos["lab_samples"]}, {}, {}, {}
    histories = _histories(dataset["environment_readings"])
    for o in dataset["observations"]:
        where, visit = f"observations:{o['observation_id']}", (o["plant_id"], o["visit_id"])
        if visit in seen:
            problems.add("duplicate_observation", where, f"same plant and visit as {seen[visit]}")
        seen.setdefault(visit, o["observation_id"])
        if plants.setdefault(o["plant_id"], (o["crop"], o["field_id"])) != (o["crop"], o["field_id"]):
            problems.add("plant_changed", where, f"{o['plant_id']} has another crop or field in another row")
        _codes(problems, where, o)
        _farm(problems, where, o, farms.get(o["farm_id"]), "observed_on")
        _photos(problems, where, o, images, used)
        _label(problems, where, o, decisions["observation", o["observation_id"]], samples.get(o["lab_sample_id"]))
        _sensors(problems, where, o, histories)
    rows = {o["observation_id"]: o for o in dataset["observations"]}
    surveys = set()
    for s in dataset["field_surveys"]:
        where, key = f"field_surveys:{s['survey_id']}", (s["field_id"], s["visit_id"], s["condition_label"])
        if key in surveys:
            problems.add("duplicate_observation", where, "this condition was already counted in this field on this visit")
        surveys.add(key)
        _codes(problems, where, {**s, "plant_id": ""})
        _farm(problems, where, s, farms.get(s["farm_id"]), "surveyed_on")
        _sensors(problems, where, s, histories)
        inspected, affected = (int(s[c]) if s[c].isdigit() else None for c in ("plants_inspected", "plants_affected"))
        proof = [rows.get(i) for i in items(s["confirming_observations"])]
        if None not in (inspected, affected) and affected > inspected:
            problems.add("invalid_value", where, "more affected than inspected plants")
        if None in proof or any((p["field_id"], p["visit_id"], p["condition_label"]) != key for p in proof if p):
            problems.add("differs_from_observation", where, "a confirming observation is missing, or shows another field, visit or condition")
        if proof and affected == 0:
            problems.add("invalid_value", where, "a survey without affected plants cannot have confirming observations")
    for (series, farm), first in _first_readings(dataset["environment_readings"]).items():
        _farm(problems, f"environment_series:{series}", {"farm_id": farm, "first_reading_on": first}, farms.get(farm), "first_reading_on")
    return problems
