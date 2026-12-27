"""Who may decide, and what a complete approval looks like.

`approvers.json` in the workspace names the people. The project lead writes it by hand; it does not exist at first, so nobody can approve.
Limit: a local file cannot prove who is typing. Member 2's login system must do that before this is used by several people.
"""

from ml.pipeline.common import PipelineError, check_keys

ROLES = ("data_reviewer", "reviewer", "release_approver", "release_manager")
REVIEWS = {
    "dataset_provenance": "Where the photos come from, and who took them",
    "licence_status": "Whether the licences allow this use",
    "data_leakage": "Related photos are in one part only; the limits are understood",
    "evaluation": "The overall results and the agreed limits",
    "per_class_performance": "Each disease alone, also those with few photos",
    "calibration": "Whether the confidence fits the results",
    "error_analysis": "What the model confuses, and how certain it is when wrong",
    "model_compatibility": "Classes, photo preparation and file format fit the service",
}
_FILE = "approvers.json"


def people(storage) -> dict:
    if not storage.exists(_FILE):
        raise PipelineError("no_approvers", "No approvers are named. The project lead must create approvers.json first.")
    out = {}
    for p in check_keys(storage.get_json(_FILE), {"approvers"}, {"note"}, _FILE)["approvers"]:
        check_keys(p, {"id", "name", "roles"}, {"note"}, "approver")
        if p["id"] in out or not str(p["name"]).strip() or set(p["roles"]) - set(ROLES):
            raise PipelineError("invalid_config", f"approvers.json: the entry '{p['id']}' is not valid.")
        out[p["id"]] = p
    return out


def authorised(storage, person_id: str, role: str, not_the_same_as: str = None) -> dict:
    person = people(storage).get(person_id)
    if person is None or role not in person["roles"]:
        raise PipelineError("not_authorised", f"'{person_id}' does not have the role '{role}'.")
    if not_the_same_as and not_the_same_as.strip().lower() in (person["id"].lower(), person["name"].strip().lower()):
        raise PipelineError("same_person", "The person who submitted or started the work cannot also approve it.")
    return person


def template(entry: dict) -> dict:
    """An empty form. Every answer is open, so the form approves nothing until people fill it in."""
    return {"model_id": entry["model_id"], "version": entry["version"], "checkpoint_sha256": entry["checkpoint"]["sha256"],
            "record_sha256": entry["record_sha256"], "decision": "OPEN", "approver_id": "", "statement": "",
            "reviews": {name: {"question": text, "result": "OPEN", "reviewer_id": "", "evidence": ""} for name, text in REVIEWS.items()}}


def check(storage, entry: dict, form: dict, gates: list, started_by: str) -> dict:
    """Return the approver if the form is complete. The first missing point stops the approval."""
    check_keys(form, {"model_id", "version", "checkpoint_sha256", "record_sha256", "decision", "approver_id", "statement", "reviews"}, set(), "approval form")
    same = (form["model_id"], form["version"], form["checkpoint_sha256"], form["record_sha256"])
    if same != (entry["model_id"], entry["version"], entry["checkpoint"]["sha256"], entry["record_sha256"]):
        raise PipelineError("wrong_model", "The form belongs to another model, version or file.")
    if form["decision"] not in ("APPROVE", "REJECT"):
        raise PipelineError("approval_missing", "decision must be APPROVE or REJECT.")
    approver = authorised(storage, form["approver_id"], "release_approver", not_the_same_as=started_by)
    if not str(form["statement"]).strip():
        raise PipelineError("approval_missing", "The approver must write a statement.")
    if form["decision"] == "REJECT":
        return approver
    reviews = check_keys(form["reviews"], set(REVIEWS), set(), "reviews")
    for name, r in reviews.items():
        check_keys(r, {"result", "reviewer_id", "evidence"}, {"question"}, f"review '{name}'")
        if r["result"] != "ACCEPTED" or not str(r["evidence"]).strip():
            raise PipelineError("review_missing", f"The review '{name}' is not accepted, or names no evidence.")
        authorised(storage, r["reviewer_id"], "reviewer", not_the_same_as=started_by)
    blocked = {g["id"]: g["status"] for g in gates if g["status"] != "PASS"}
    if blocked or not gates:
        raise PipelineError("limits_not_met", f"These limits are missed, not measured or not agreed: {blocked}")
    if not entry["service_compatibility"]["compatible"]:
        raise PipelineError("not_servable", f"The service cannot use this model: {entry['service_compatibility']['reasons']}")
    return approver
