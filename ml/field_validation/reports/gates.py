"""Five gates that must all be complete before people may release a model. Today every gate is blocked.

An item is complete only if a person signed it through a login system, its measured facts are true and its agreed limits are met. A signature
does not repair missing data, and good numbers do not replace a signature. No function here approves, releases or deploys anything.
"""

from datetime import datetime

from ml.field_validation.common import INDIA, day
from ml.field_validation.expert_review.identity import refusal
from ml.pipeline.common import PipelineError, check_keys, sha256_data

GATES = {
    "gate_1_permissions": ("Research and data permissions", {
        "collection_permission": "The institution allows the collection in the named districts",
        "farmer_consent": "Every farm has a valid signed consent",
        "image_use_permission": "Every photo may be used for this test",
        "training_use_permission": "It is settled whether photos may be used for training, and for which ones",
        "licence_review": "A qualified person settled the open licence questions of the older photo sets"}),
    "gate_2_experts": ("Expert validation", {
        "reviewer_qualification": "Qualified reviewers are named and their credentials were checked",
        "disease_label_review": "Every label used in the test has valid expert approvals",
        "knowledge_base_review": "Every knowledge base entry in the scope of the release is approved",
        "disagreement_resolution": "Every disagreement is settled by a person who had not reviewed the case",
        "geographic_scope_approval": "Experts approved the districts for which the results may be used"}),
    "gate_3_model": ("Model evaluation", {
        "independent_test_data": "The test photos were not used to train or tune the model",
        "leakage_review": "No plant, visit, farm or near copy is in more than one part",
        "per_class_performance": "Each class meets its agreed limit",
        "calibration": "The confidence meets its agreed limit",
        "wrong_crop_rejection": "Photos of the wrong crop meet the agreed limit",
        "unknown_disease_behaviour": "Unknown diseases meet the agreed limit",
        "robustness": "Phones, light, backgrounds, stages and severity meet the agreed limits"}),
    "gate_4_field": ("Field validation", {
        "independent_farms": "Enough unrelated farms, as agreed",
        "crop_coverage": "Both crops, or a release for one crop only",
        "disease_coverage": "Enough plants for every class in the scope, as agreed",
        "geographic_coverage": "Enough districts, as agreed",
        "seasonal_limitations": "The seasons that were covered, and those that were not, are written down",
        "statistical_analysis": "The analysis followed the plan that was fixed before the test"}),
    "gate_5_project": ("Project approval", {
        "authorised_approver": "A named person has the right to approve",
        "documented_decision": "The decision and its reasons are written down",
        "approved_model_version": "The approved file is exactly the file that was tested",
        "approved_use_case": "What the model may be used for",
        "approved_geographic_scope": "Where it may be used",
        "release_limitations": "What users must be told"}),
}
MEASURED = {"farmer_consent", "image_use_permission", "reviewer_qualification", "disease_label_review", "knowledge_base_review", "disagreement_resolution",
            "independent_test_data", "leakage_review", "approved_model_version"}
LIMITED = {"per_class_performance", "calibration", "wrong_crop_rejection", "unknown_disease_behaviour", "robustness", "independent_farms", "crop_coverage",
           "disease_coverage", "geographic_coverage"}
NEEDS_FIELD_DATA = {"farmer_consent", "image_use_permission", "disease_label_review", "disagreement_resolution", *GATES["gate_3_model"][1], *GATES["gate_4_field"][1],
                    "documented_decision", "approved_model_version"}  # the other items can and should be settled before the first visit
SUBJECT = ("model_version", "checkpoint_sha256", "crop", "use_case", "geographic_scope", "limitations")
_SIGNATURE = ("evidence", "confirmed_by", "confirmed_on", "approval_reference")
_ITEMS = [i for _, items in GATES.values() for i in items]


def form() -> dict:
    """An empty form. It holds no limit and no approval."""
    return {"note": "People fill this in. Limits are agreed by the project lead and a qualified expert before the final test. An empty field keeps its gate closed.",
            "subject": dict.fromkeys(SUBJECT),
            "limits": {"agreed_on": None, "project_lead": {"id": None, "approval_reference": None}, "expert": {"id": None, "approval_reference": None},
                       "list": [{"item": i, "metric": None, "rule": None, "limit": None, "reason": None} for i in _ITEMS if i in LIMITED]},
            "items": {i: dict.fromkeys(_SIGNATURE) for i in _ITEMS}}


def to_sign(data: dict, item: str, results: dict) -> dict:
    """Exactly what a person signs for one item. Another subject or another text ends the approval, and from gate 3 on also another result file."""
    late = any(item in GATES[g][1] for g in ("gate_3_model", "gate_4_field", "gate_5_project"))
    return {"item": item, "subject": data["subject"], "results_sha256": sha256_data(results) if late else None, **data["items"][item]}


def _value(results: dict, path: str):
    """A number inside the results, for example cotton.per_class.rust.right_name.interval_95.0"""
    for step in path.split("."):
        results = results.get(step) if isinstance(results, dict) else results[int(step)] if isinstance(results, list) and step.isdigit() and int(step) < len(results) else None
    return results if type(results) in (int, float) else None


def _limits(data: dict, results: dict, login) -> tuple:
    """(reasons that concern every limit, {item: reasons}). A limit that was agreed after the test is no limit."""
    check_keys(data, {"agreed_on", "project_lead", "expert", "list"}, set(), "limits")
    general, single, agreed = [], {}, day(data["agreed_on"] or "")
    if agreed is None:
        general.append("LIMITS_NOT_AGREED")
    signed = sha256_data([data["agreed_on"], data["list"]])
    for role in ("project_lead", "expert"):
        who = check_keys(data[role], {"id", "approval_reference"}, set(), role)
        if not who["id"] or refusal(login, {"signs": signed, "id": who["id"], "approval_reference": who["approval_reference"]}, who["id"], f"limits_{role}"):
            general.append(f"LIMITS_NOT_SIGNED_BY_{role.upper()}")
    if data["project_lead"]["id"] and data["project_lead"]["id"] == data["expert"]["id"]:
        general.append("LIMITS_SIGNED_BY_ONE_PERSON")
    tested = day(results.get("evaluated_on") or "")
    if results and tested is None:
        general.append("DATE_OF_THE_TEST_UNKNOWN")
    elif agreed and tested and agreed >= tested:
        general.append("LIMITS_AGREED_AFTER_THE_TEST")
    for g in data["list"]:
        check_keys(g, {"item", "metric", "rule", "limit", "reason"}, set(), "limit")
        reasons = single.setdefault(g["item"], [])
        if g["item"] not in LIMITED or g["rule"] not in ("at_least", "at_most", None):
            raise PipelineError("invalid_limit", f"The limit for '{g['item']}' is not valid.")
        if not g["metric"] or g["rule"] is None or type(g["limit"]) not in (int, float) or not g["reason"]:
            reasons.append("LIMIT_NOT_AGREED")
            continue
        value = _value(results, g["metric"])
        if value is None:
            reasons.append(f"NOT_MEASURED:{g['metric']}")
        elif value < g["limit"] if g["rule"] == "at_least" else value > g["limit"]:
            reasons.append(f"LIMIT_MISSED:{g['metric']}")
    return general, single


def evaluate(data: dict, facts: dict, results: dict, login, now: datetime) -> dict:
    """`facts` comes from readiness.py: real_data, and for each measured item (True, False or None, text). `results` is the saved evaluation."""
    check_keys(data, {"subject", "limits", "items"}, {"note"}, "gate form")
    subject = check_keys(data["subject"], set(SUBJECT), set(), "subject")
    check_keys(data["items"], set(_ITEMS), set(), "items")
    general, single = _limits(data["limits"], results, login)
    today, dates, signers, gates = now.astimezone(INDIA).date(), {}, {}, {}
    for gate, (title, items) in GATES.items():
        found = {}
        for item, question in items.items():
            s, reasons = check_keys(data["items"][item], set(_SIGNATURE), set(), item), []
            if item in NEEDS_FIELD_DATA and not facts.get("real_data"):
                reasons.append("NO_REAL_FIELD_DATA")
            on = day(s["confirmed_on"] or "")
            if not s["evidence"] or not s["confirmed_by"] or on is None or on > today:
                reasons.append("NOT_CONFIRMED")
            else:
                why = refusal(login, to_sign(data, item, results), s["confirmed_by"], gate)
                reasons += [why] if why else []
                dates[item] = on
                signers.setdefault(gate, set()).add(s["confirmed_by"])
            if item in MEASURED:
                ok, text = facts.get(item) or (None, "")
                reasons += [] if ok else [f"{'NOT_MEASURED' if ok is None else 'NOT_TRUE'}{': ' + text if text else ''}"]
            if item in LIMITED:
                reasons += general + single.get(item, ["LIMIT_NOT_AGREED"])
            found[item] = {"question": question, "status": "INCOMPLETE" if reasons else "COMPLETE", "reasons": reasons}
        gates[gate] = {"title": title, "items": found}
    last = gates["gate_5_project"]["items"]
    extra = [r for r, there in (("SUBJECT_NOT_NAMED", any(not subject[k] for k in SUBJECT)),
                                ("SAME_PERSON_AS_THE_EVALUATION", bool(signers.get("gate_3_model", set()) & signers.get("gate_5_project", set()))),
                                ("DECIDED_BEFORE_THE_EVIDENCE", any(dates[i] < max((d for k, d in dates.items() if k not in last), default=dates[i]) for i in last if i in dates))) if there]
    if extra:
        last["documented_decision"].update(status="INCOMPLETE", reasons=last["documented_decision"]["reasons"] + extra)
    for g in gates.values():
        g["status"] = "COMPLETE" if all(i["status"] == "COMPLETE" for i in g["items"].values()) else "BLOCKED"
    done = all(g["status"] == "COMPLETE" for g in gates.values())
    may_collect = gates["gate_1_permissions"]["items"]["collection_permission"]["status"] == "COMPLETE"
    return {"gates": gates, "field_collection": "PERMISSION_ON_RECORD" if may_collect else "BLOCKED", "production_release": "APPROVED_BY_PEOPLE" if done else "BLOCKED",
            "deployment": "NEVER_DONE_BY_THIS_PROGRAM"}
