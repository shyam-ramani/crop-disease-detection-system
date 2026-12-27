"""Sensor histories: what was really measured, for how long, and what is not known.

A reading describes one moment. Time counts only between two usable readings that are close enough together, and how close is an agreed
setting without a default. There are no limits for diseases here, and no function turns a history into a risk.
"""

import math
from collections import defaultdict
from datetime import datetime, timedelta

from ml.field_validation.common import Problems, day, items, moment, service_module
from ml.field_validation.validation.observations import confirmed
from ml.pipeline.common import PipelineError

PARAMETERS = service_module("environmental_intelligence/parameters.py").PARAMETERS  # units and physical limits, not agricultural ones


def _number(text: str):
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def check(dataset) -> Problems:
    """What tables.py cannot see in a single cell: units, physical limits, calibration, the order of times, and double readings."""
    problems, seen, fields = Problems(), {}, {}
    for r in dataset["environment_readings"]:
        where = f"environment_readings:{r['reading_id']}"
        measure, value, measured, received = PARAMETERS.get(r["parameter"], {}).get(r["measurement_type"]), _number(r["value"]), moment(r["measured_at"]), moment(r["received_at"])
        if not r["field_id"].startswith(r["farm_id"] + "_F") or fields.setdefault(r["environment_series_id"], r["field_id"]) != r["field_id"]:
            problems.add("codes_do_not_match", where, "farm, field and series do not belong together")
        if not r["value"]:
            problems.add("missing_reading", where, "the sensor gave no value")
        elif measure is None or r["unit"] != measure.unit:
            problems.add("invalid_reading", where, f"{r['parameter']}, {r['measurement_type']} and {r['unit']} are not a known combination")
        elif value is None or value < measure.lowest or (measure.highest is not None and value > measure.highest):
            problems.add("invalid_reading", where, f"{r['value']} {r['unit']} is not possible")
        elif (measure.check_below is not None and value < measure.check_below) or (measure.check_above is not None and value > measure.check_above):
            problems.add("unusual_reading", where, f"{r['value']} {r['unit']} is unusual; check the sensor")
        if r["calibration_status"] != "CALIBRATED" or not r["calibration_ref"] or (measure and measure.raw):
            problems.add("not_calibrated", where, "a raw signal, or no valid calibration record")
        if measured and received and received < measured:
            problems.add("invalid_timestamp", where, "received before it was measured")
        key = (r["sensor_id"], r["parameter"], r["measurement_type"], measured)
        if measured and key in seen:
            problems.add("duplicate_reading", where, f"same sensor and moment as {seen[key]}")
        seen.setdefault(key, r["reading_id"])
    return problems


def usable(dataset, problems: list) -> list:
    """The readings without any problem of their own or of their series, whichever check found it. The others stay in the table, but in no history."""
    bad = {p["where"] for p in problems}
    return [{**r, "value": float(r["value"]), "at": moment(r["measured_at"])} for r in dataset["environment_readings"]
            if r["reading_id"] and not {f"environment_readings:{r['reading_id']}", f"environment_series:{r['environment_series_id']}"} & bad]


def _hours(spans: list) -> float:
    return round(sum((b - a).total_seconds() for a, b in spans) / 3600, 2)


def _spans(points: list, wanted, max_gap: timedelta) -> list:
    """Joined stretches between neighbouring readings that are close enough and both `wanted`."""
    out = []
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t1 - t0 <= max_gap and wanted(v0) and wanted(v1):
            if out and out[-1][1] == t0:
                out[-1] = (out[-1][0], t1)
            else:
                out.append((t0, t1))
    return out


def _both(a: list, b: list) -> list:
    return [(max(x[0], y[0]), min(x[1], y[1])) for x in a for y in b if max(x[0], y[0]) < min(x[1], y[1])]


def exposure(readings: list, conditions: list, start: datetime, end: datetime, max_gap: timedelta) -> dict:
    """How long all conditions together were measured between start and end. Everything else is unknown or not fulfilled.

    Conditions carry parameter, measurement_type, unit and holds(value). One sensor for each parameter; two would need a rule for which one counts.
    """
    if not start < end or max_gap <= timedelta(0):
        raise PipelineError("invalid_period", "The period and the largest gap must be longer than zero.")
    held, known, counts = None, None, {}
    for c in conditions:
        mine = [r for r in readings if (r["parameter"], r["measurement_type"], r["unit"]) == (c.parameter, c.measurement_type, c.unit) and start <= r["at"] <= end]
        if len({r["sensor_id"] for r in mine}) > 1:
            raise PipelineError("several_sensors", f"More than one sensor measured {c.parameter}. Choose one before the analysis.")
        points = sorted((r["at"], r["value"]) for r in mine)
        counts[c.parameter] = len(points)
        a, b = _spans(points, c.holds, max_gap), _spans(points, lambda v: True, max_gap)
        held, known = (a, b) if held is None else (_both(held, a), _both(known, b))
    total = _hours([(start, end)])
    return {"readings": counts, "hours_in_period": total, "hours_known": _hours(known), "hours_unknown": round(total - _hours(known), 2),
            "hours_held": _hours(held), "longest_hours_held": max((_hours([s]) for s in held), default=0.0)}


def against_reference(pairs: list) -> dict:
    """How far a sensor is from a calibrated reference at the same moments. No limit is applied, because nobody has agreed on one."""
    if len(pairs) < 2:
        raise PipelineError("too_few_pairs", "At least two pairs are needed.")
    d = [s - r for s, r in pairs]
    mean = sum(d) / len(d)
    spread = math.sqrt(sum((x - mean) ** 2 for x in d) / (len(d) - 1))
    return {"pairs": len(d), "mean_difference": round(mean, 3), "spread": round(spread, 3), "largest_difference": round(max(map(abs, d)), 3),
            "limits_of_agreement_95": [round(mean - 1.96 * spread, 3), round(mean + 1.96 * spread, 3)]}


def rule_evidence(rule, dataset, usable: list, decisions: dict, plan: dict) -> dict:
    """Compare the measured time in a rule's conditions between fields with and without the confirmed disease.

    `plan` must be agreed before anybody looks at the data: window_days, max_gap_minutes, minimum_farm_groups, agreed_by, agreed_on.
    The result describes the sample. It never gives a duration, a limit or a risk level.
    """
    numbers, agreed = ("window_days", "max_gap_minutes", "minimum_farm_groups"), day(str(plan.get("agreed_on")))
    out = {"rule_id": rule.rule_id, "disease_id": rule.disease_id, "status": "NOT_EVALUABLE", "reasons": [], "open_conditions": [c for c, _ in rule.open_conditions],
           "fields": [], "left_out": {}, "limit_or_risk_level": "NEVER_DERIVED_HERE"}
    if any(type(plan.get(k)) not in (int, float) or plan[k] <= 0 for k in numbers) or not plan.get("agreed_by") or agreed is None:
        out["reasons"].append("PLAN_NOT_AGREED")
        return out
    left, window, gap = defaultdict(int), timedelta(days=plan["window_days"]), timedelta(minutes=plan["max_gap_minutes"])
    for s in dataset["field_surveys"]:
        if s["condition_label"] != rule.disease_id:
            continue
        proof = [o for o in dataset["observations"] if o["observation_id"] in items(s["confirming_observations"])]
        present = int(s["plants_affected"]) > 0
        seen = any((o["field_id"], o["visit_id"], o["condition_label"]) == (s["field_id"], s["visit_id"], rule.disease_id) for o in dataset["observations"])
        if day(s["surveyed_on"]) <= agreed:
            left["SURVEY_NOT_AFTER_THE_PLAN"] += 1
        elif s["selection_method"] == "convenience":
            left["PLANTS_CHOSEN_BY_CONVENIENCE"] += 1
        elif present and not any(o["condition_label"] == rule.disease_id and confirmed(o, decisions["observation", o["observation_id"]]) for o in proof):
            left["DISEASE_NOT_CONFIRMED_BY_EXPERTS"] += 1
        elif seen and not present:
            left["DISEASE_SEEN_OUTSIDE_THE_COUNT"] += 1  # the counted plants were fine, but the field is not free of the disease
        else:
            end = moment(f"{s['surveyed_on']}T00:00:00+05:30")  # only readings before the day of the survey: later weather cannot explain it
            mine = [r for r in usable if r["environment_series_id"] == s["environment_series_id"] and r["field_id"] == s["field_id"]]
            found = exposure(mine, rule.conditions, end - window, end, gap)
            if not found["hours_known"]:
                left["NO_USABLE_HISTORY_BEFORE_THE_SURVEY"] += 1
            else:
                out["fields"].append({"survey_id": s["survey_id"], "farm_group_id": s["farm_group_id"], "disease_confirmed": present, **found})
    out["left_out"] = dict(left)
    groups = {p: {f["farm_group_id"] for f in out["fields"] if f["disease_confirmed"] is p} for p in (True, False)}
    if not groups[True] or not groups[False]:
        out["reasons"].append("FIELDS_WITH_AND_WITHOUT_THE_DISEASE_ARE_NEEDED")
    if len(groups[True] | groups[False]) < plan["minimum_farm_groups"]:
        out["reasons"].append("TOO_FEW_FARM_GROUPS")
    if not out["reasons"]:
        out["status"] = "DESCRIBED_ONLY"
        out["hours_held"] = {name: sorted(f["hours_held"] for f in out["fields"] if f["disease_confirmed"] is p) for name, p in (("with_disease", True), ("without_disease", False))}
    return out
