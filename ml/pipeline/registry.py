"""List of all models made by the pipeline. It is separate from the service's own list, which this code never writes.

A version is written once. Its state is the last line of a history that can only grow. The program itself can go no further than
REVIEW_REQUIRED; every later state needs a named person.
"""

from ml.pipeline import approval
from ml.pipeline.common import PipelineError, check_name, class_mapping, file_lock, now, sha256_data, sha256_file

STATES = ("EXPERIMENTAL", "EVALUATED", "REVIEW_REQUIRED", "APPROVED", "DEPLOYMENT_ELIGIBLE", "DEPLOYED", "REJECTED", "WITHDRAWN")
_NEXT = {None: {"EXPERIMENTAL"}, "EXPERIMENTAL": {"EVALUATED", "WITHDRAWN"}, "EVALUATED": {"REVIEW_REQUIRED", "WITHDRAWN"},
         "REVIEW_REQUIRED": {"APPROVED", "REJECTED", "WITHDRAWN"}, "APPROVED": {"DEPLOYMENT_ELIGIBLE", "WITHDRAWN"},
         "DEPLOYMENT_ELIGIBLE": {"DEPLOYED", "WITHDRAWN"}, "DEPLOYED": {"WITHDRAWN"}, "REJECTED": set(), "WITHDRAWN": set()}
_BY_PROGRAM = {"EXPERIMENTAL", "EVALUATED", "REVIEW_REQUIRED"}
_RESERVED = {"v1", "v2", "1.0.0", "e3", "e3-a", "e3a", "e4", "e5", "e5b2", "e7"}  # names that already mean something else in this project
REPORTS = ("evaluation", "calibration", "error_analysis", "comparison", "gates")


def key(model_id: str, version: str) -> str:
    check_name(model_id, "model_id")
    if check_name(version, "version") in _RESERVED:
        raise PipelineError("reserved_version", f"'{version}' is a name of an existing project model.")
    return f"registry/{model_id}/{version}"


def register(storage, model_id: str, version: str, checkpoint: str, facts: dict, reports: dict) -> dict:
    """Write the entry of a new version and take it to REVIEW_REQUIRED. `checkpoint` and `reports` are storage keys."""
    place = key(model_id, version)
    if set(reports) != set(REPORTS):
        raise PipelineError("reports_missing", f"These reports are needed: {REPORTS}")

    def reference(name):
        return {"path": name, "sha256": sha256_file(storage.local_path(name))}
    if storage.exists(f"{place}/entry.json"):  # accepted only for the same model of the same run, after a crash in this function
        old = entry(storage, model_id, version)
        if (old["run_id"], old["checkpoint"]) != (facts["run_id"], reference(checkpoint)) or state(storage, model_id, version) == "REVIEW_REQUIRED":
            raise PipelineError("already_exists", f"{model_id} {version} exists. A version is never replaced.")
        return _to_review(storage, old)
    new = {"model_id": model_id, "version": version, "registered_at": now(), "checkpoint": reference(checkpoint),
             "reports": {k: reference(v) for k, v in reports.items()}, "commercial_use": "NOT_APPROVED", **facts}
    new["record_sha256"] = sha256_data(new)
    storage.put_json(f"{place}/entry.json", new)
    return _to_review(storage, new)


def _to_review(storage, data: dict) -> dict:
    steps = ("EXPERIMENTAL", "EVALUATED", "REVIEW_REQUIRED")
    reached = state(storage, data["model_id"], data["version"])
    for step in steps[steps.index(reached) + 1 if reached in steps else 0:]:
        _move(storage, data["model_id"], data["version"], step, by="pipeline")
    return data


def entry(storage, model_id: str, version: str) -> dict:
    """The entry, only if it and every file it points to are unchanged."""
    data = storage.get_json(f"{key(model_id, version)}/entry.json")
    if sha256_data({k: v for k, v in data.items() if k != "record_sha256"}) != data.get("record_sha256"):
        raise PipelineError("damaged_record", f"The entry of {model_id} {version} was changed.")
    for item in (data["checkpoint"], *data["reports"].values()):
        path = storage.local_path(item["path"])
        if not path.is_file() or sha256_file(path) != item["sha256"]:
            raise PipelineError("artifact_changed", f"{item['path']} is missing or does not match its checksum.")
    return data


def history(storage, model_id: str, version: str) -> list:
    return storage.events(f"{key(model_id, version)}/history.jsonl")


def state(storage, model_id: str, version: str):
    events = history(storage, model_id, version)
    return events[-1]["state"] if events else None


def _move(storage, model_id: str, version: str, new: str, by: str, **details) -> dict:
    if by == "pipeline" and new not in _BY_PROGRAM:
        raise PipelineError("person_required", f"Only a person can set {new}.")
    place = key(model_id, version)
    with file_lock(str(storage.local_path(f"{place}/state.lock"))):
        old = state(storage, model_id, version)
        if new not in _NEXT[old]:
            raise PipelineError("invalid_transition", f"{old} cannot become {new}.")
        return storage.append_event(f"{place}/history.jsonl", {"state": new, "previous_state": old, "by": by, **details})


def _confirm(model_id, version, confirmation):
    if confirmation != f"{model_id} {version}":
        raise PipelineError("not_confirmed", f"Type '{model_id} {version}' to confirm.")


def decide(storage, form: dict, confirmation: str) -> dict:
    """Record the human decision. Approval changes no file of the service and deploys nothing."""
    e = entry(storage, form.get("model_id"), form.get("version"))
    _confirm(e["model_id"], e["version"], confirmation)
    if state(storage, e["model_id"], e["version"]) != "REVIEW_REQUIRED":
        raise PipelineError("invalid_transition", "Only a model in the state REVIEW_REQUIRED can be decided.")
    if e["class_mapping"]["version"] != class_mapping(e["crop"])["version"]:
        raise PipelineError("class_mapping_changed", "The project's class list changed after training.")
    gates = storage.get_json(e["reports"]["gates"]["path"])["gates"]
    person = approval.check(storage, e, form, gates, e["started_by"])
    new = "APPROVED" if form["decision"] == "APPROVE" else "REJECTED"
    form_key = f"{key(e['model_id'], e['version'])}/decision.json"
    if storage.exists(form_key):  # a crash after saving the form: accept only the very same form again
        if storage.get_json(form_key) != form:
            raise PipelineError("already_exists", "Another decision form is already saved for this version.")
    else:
        storage.put_json(form_key, form)
    return _move(storage, e["model_id"], e["version"], new, by=person["id"], form_sha256=sha256_data(form))


def mark_eligible(storage, model_id: str, version: str, by: str, handoff: str) -> dict:
    return _move(storage, model_id, version, "DEPLOYMENT_ELIGIBLE", by=by, handoff=handoff)


def record_deployment(storage, model_id: str, version: str, person_id: str, reference: str, confirmation: str) -> dict:
    """Write down that a person deployed this version elsewhere. This function changes nothing in the service."""
    entry(storage, model_id, version)
    _confirm(model_id, version, confirmation)
    person = approval.authorised(storage, person_id, "release_manager")
    if not str(reference).strip():
        raise PipelineError("reference_missing", "Name the change or ticket that deployed the model.")
    return _move(storage, model_id, version, "DEPLOYED", by=person["id"], reference=reference.strip())


def withdraw(storage, model_id: str, version: str, person_id: str, reason: str) -> dict:
    person = approval.authorised(storage, person_id, "release_approver")
    if not str(reason).strip():
        raise PipelineError("reason_missing", "Give the reason.")
    return _move(storage, model_id, version, "WITHDRAWN", by=person["id"], reason=reason.strip())


def overview(storage) -> list:
    return [{"model_id": m, "version": v, "state": state(storage, m, v)} for m in storage.children("registry") for v in storage.children(f"registry/{m}")]
