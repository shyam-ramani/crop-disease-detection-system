"""The list of candidates and their states. It is separate from the service's own model list, which this code never writes.

The program can go no further than CANDIDATE_READY. A training permit, APPROVED, REJECTED, DEPLOYED and ROLLED_BACK need a named person.
DEPLOYED and ROLLED_BACK only write down what people did, and only if the service's list really shows it.
"""

import re

from ml.cloud import engine, evaluate, x3
from ml.pipeline import approval, datasets, validation
from ml.pipeline.common import (CROPS, SERVICE_REGISTRY, PipelineError, check_keys, check_name, code_version, file_lock, now, production_classes, read_json,
                                sha256_data, sha256_file)

NEXT = {None: {"CREATED"}, "CREATED": {"DATA_VALIDATED", "REJECTED"}, "DATA_VALIDATED": {"TRAINING", "REJECTED"},
        "TRAINING": {"TRAINING_FAILED", "EVALUATION_PENDING"}, "TRAINING_FAILED": {"TRAINING", "REJECTED"},
        "EVALUATION_PENDING": {"EVALUATION_FAILED", "CANDIDATE_READY", "REJECTED"}, "EVALUATION_FAILED": {"REJECTED"}, "CANDIDATE_READY": {"APPROVED", "REJECTED"},
        "APPROVED": {"DEPLOYED", "REJECTED"}, "REJECTED": set(), "DEPLOYED": {"ROLLED_BACK"}, "ROLLED_BACK": set()}
STATES = tuple(s for s in NEXT if s)
BY_PERSON = {"APPROVED", "REJECTED", "DEPLOYED", "ROLLED_BACK"}
PERMIT = {"candidate_sha256", "decision", "approver_id", "provider", "max_hours", "max_cost", "currency", "statement"}


def key(candidate_id: str, version: str) -> str:
    return f"candidates/{check_name(candidate_id, 'candidate_id')}/{check_name(version, 'version')}"


def history(storage, candidate_id: str, version: str) -> list:
    return storage.events(f"{key(candidate_id, version)}/history.jsonl")


def state(storage, candidate_id: str, version: str):
    events = history(storage, candidate_id, version)
    return events[-1]["state"] if events else None


def move(storage, candidate_id: str, version: str, new: str, by: str = "pipeline", **details) -> dict:
    if by == "pipeline" and new in BY_PERSON:
        raise PipelineError("person_required", f"Only a person can set {new}.")
    place = key(candidate_id, version)
    with file_lock(str(storage.local_path(f"{place}/state.lock"))):
        old = state(storage, candidate_id, version)
        if new not in NEXT[old]:
            raise PipelineError("invalid_transition", f"{old} cannot become {new}.")
        return storage.append_event(f"{place}/history.jsonl", {"state": new, "previous_state": old, "by": by, **details})


def _unchanged(data: dict, what: str) -> dict:
    if sha256_data({k: v for k, v in data.items() if k != "record_sha256"}) != data.get("record_sha256"):
        raise PipelineError("damaged_record", f"{what} was changed.")
    return data


def _save(storage, name: str, data: dict) -> dict:
    data = {**data, "record_sha256": sha256_data(data)}
    storage.put_json(name, data)
    return data


def candidate(storage, candidate_id: str, version: str) -> dict:
    return _unchanged(storage.get_json(f"{key(candidate_id, version)}/candidate.json"), "The candidate record")


def entry(storage, candidate_id: str, version: str) -> dict:
    """The record of the trained and measured model, only if its files are unchanged."""
    data = _unchanged(storage.get_json(f"{key(candidate_id, version)}/entry.json"), "The entry")
    for item in (data["checkpoint"], data["training"], data["evaluation"]):
        path = storage.local_path(item["path"])
        if not path.is_file() or sha256_file(path) != item["sha256"]:
            raise PipelineError("artifact_changed", f"{item['path']} is missing or does not match its checksum.")
    return data


def _confirm(candidate_id, version, confirmation):
    if confirmation != f"{candidate_id} {version}":
        raise PipelineError("not_confirmed", f"Type '{candidate_id} {version}' to confirm.")


def create(storage, request: dict) -> dict:
    """Fix data, recipe and gates before anything is trained."""
    r = check_keys(request, {"candidate_id", "version", "dataset", "recipe", "gates", "started_by"}, {"note"}, "candidate")
    place, data = key(r["candidate_id"], r["version"]), check_keys(r["dataset"], {"id", "version"}, set(), "dataset")
    if not str(r["started_by"]).strip():
        raise PipelineError("invalid_config", "started_by must name a person.")
    record, _ = datasets.load(storage, data["id"], data["version"])
    if record["purpose"] != "training":
        raise PipelineError("test_photos_in_training", "This dataset is for evaluation. It may never be used for training.")
    given = r["recipe"]
    if "plan" in given:
        check_keys(given, {"plan", "experiment"}, {"seed"}, "recipe")
        if given["plan"] != "v3_shared_x3":
            raise PipelineError("unknown_plan", "The only known plan is v3_shared_x3.")
        settings, plan = x3.settings(given["experiment"], given.get("seed")), {**given, "sha256": sha256_file(x3.plan_file())}
    else:
        settings, plan = given, None
    if record["locked_plan"] and (plan or {}).get("plan") != record["locked_plan"]:
        raise PipelineError("plan_needed", f"This dataset may only be used with the locked plan {record['locked_plan']}.")
    new = {"model_id": r["candidate_id"], "version": r["version"], "created_at": now(), "started_by": r["started_by"].strip(), "note": r.get("note", ""),
           "dataset": {**data, "content_sha256": record["content_sha256"], "files_csv_sha256": record["files_csv_sha256"], "connection": record["connection"],
                       "sources": {s["source_id"]: s["licence_status"] for s in record["sources"]}},
           "classes": record["classes"], "plan": plan, "recipe": engine.recipe(settings), "preparation": x3.PREPROCESSING, "gates": evaluate.check_gates(r["gates"]),
           "code": code_version(), "commercial_use": "NOT_APPROVED"}
    new = _save(storage, f"{place}/candidate.json", new)
    move(storage, r["candidate_id"], r["version"], "CREATED")
    return new


def usable_photos(storage, dataset: dict) -> tuple:
    """(report name, usable rows) of a dataset that passed the checks, or whose open points a person accepted."""
    current = datasets.status(storage, dataset["id"], dataset["version"])
    if current["status"] != "VALIDATED":
        raise PipelineError("dataset_not_validated", f"The dataset {dataset['id']} {dataset['version']} has the status {current['status']}.")
    record, _ = datasets.load(storage, dataset["id"], dataset["version"])
    _, rows = validation.latest(storage, dataset["id"], dataset["version"])
    use = [r for r in rows if r["usable"] == "True"]
    if record["locked_plan"] and len(use) != len(rows):
        raise PipelineError("locked_list_not_complete", f"{len(rows) - len(use)} photos of the locked list are in quarantine. The plan needs a new decision by the project lead.")
    return current["report"], use


def confirm_data(storage, candidate_id: str, version: str) -> dict:
    c = candidate(storage, candidate_id, version)
    report, rows = usable_photos(storage, c["dataset"])
    locked, _ = datasets.load(storage, c["dataset"]["id"], c["dataset"]["version"])
    empty = set(c["classes"]) - {r["label"] for r in rows if r["part"] == "train"}
    if empty and not locked["locked_plan"]:  # the folds of a locked plan leave out whole collections on purpose; the data review names these classes
        raise PipelineError("class_without_photos", f"No usable training photos for {sorted(empty)}.")
    return move(storage, candidate_id, version, "DATA_VALIDATED", report=report, report_sha256=sha256_file(storage.local_path(f"{report}/report.json")))


def permit_form(storage, candidate_id: str, version: str) -> dict:
    """An open form. It permits nothing until a person fills it in."""
    return {"candidate_sha256": candidate(storage, candidate_id, version)["record_sha256"], "decision": "OPEN", "approver_id": "", "provider": "local",
            "max_hours": None, "max_cost": None, "currency": "USD", "statement": ""}


def permit(storage, candidate_id: str, version: str, form: dict, confirmation: str) -> dict:
    """Save the permission of a person to train this candidate, with a time and cost limit. This starts nothing."""
    c = candidate(storage, candidate_id, version)
    check_keys(form, PERMIT, set(), "training permit")
    if form["candidate_sha256"] != c["record_sha256"]:
        raise PipelineError("wrong_model", "The permit belongs to another candidate.")
    good = form["decision"] == "PERMIT" and str(form["statement"]).strip() and re.fullmatch(r"[a-z0-9-]{1,40}", str(form["provider"]))
    if not good or any(type(form[k]) not in (int, float) or form[k] < 0 for k in ("max_hours", "max_cost")) or not 0 < form["max_hours"] <= 48:
        raise PipelineError("approval_missing", "The permit needs decision PERMIT, a provider, max_hours (up to 48), max_cost and a statement.")
    person = approval.authorised(storage, form["approver_id"], "release_approver", not_the_same_as=c["started_by"])
    _confirm(candidate_id, version, confirmation)
    if state(storage, candidate_id, version) not in ("DATA_VALIDATED", "TRAINING_FAILED"):
        raise PipelineError("invalid_transition", "A permit is possible in the states DATA_VALIDATED and TRAINING_FAILED.")
    place = key(candidate_id, version)
    name = f"{place}/permits/{1 + len(storage.children(f'{place}/permits')):03d}/permit.json"
    return _save(storage, name, {**form, "approver_id": person["id"], "permitted_at": now()})


def last_permit(storage, candidate_id: str, version: str) -> dict:
    place = f"{key(candidate_id, version)}/permits"
    numbers = storage.children(place)
    used = {e.get("permit_sha256") for e in history(storage, candidate_id, version)}
    if numbers:
        found = _unchanged(storage.get_json(f"{place}/{numbers[-1]}/permit.json"), "The permit")
        if found["record_sha256"] not in used:
            return found
    raise PipelineError("no_permit", "A person must permit this training first. Every start needs its own permit.")


def service_compatibility(classes: list, architecture: str) -> dict:
    """Can the present service use the model? It loads one model per crop and prepares photos in the way of V1."""
    crops = {c.split("/")[0] for c in classes}
    reasons = [f"The model was trained with the photo preparation {x3.PREPROCESSING}; the service uses another one."]
    if len(crops) > 1:
        reasons.append("One shared model for two crops; the service expects one model per crop.")
    for crop in sorted(crops & set(CROPS)):
        if [c.split("/")[1] for c in classes if c.startswith(crop + "/")] != production_classes(crop):
            reasons.append(f"The {crop} classes differ from the service's class list.")
    return {"compatible": not reasons, "reasons": reasons, "architecture": architecture}


def add_entry(storage, candidate_id: str, version: str, files: dict) -> dict:
    """`files` names the stored model, training result and evaluation."""
    c = candidate(storage, candidate_id, version)
    refs = {k: {"path": v, "sha256": sha256_file(storage.local_path(v))} for k, v in files.items()}
    return _save(storage, f"{key(candidate_id, version)}/entry.json", {
        "model_id": candidate_id, "version": version, "registered_at": now(), "candidate_sha256": c["record_sha256"], "started_by": c["started_by"], "dataset": c["dataset"],
        **refs, "service_compatibility": service_compatibility(c["classes"], c["recipe"]["architecture"]), "commercial_use": "NOT_APPROVED"})


def live_models() -> dict:
    """What the service's own list names right now."""
    return {crop: {"version": m["model_version"], "checkpoint_sha256": m["checkpoint_sha256"]} for crop, m in read_json(SERVICE_REGISTRY)["models"].items()}


def approval_form(storage, candidate_id: str, version: str) -> dict:
    return approval.template(entry(storage, candidate_id, version))


def decide(storage, form: dict, confirmation: str) -> dict:
    """Write down the human decision. An approval deploys nothing."""
    candidate_id, version = form.get("model_id"), form.get("version")
    e, c = entry(storage, candidate_id, version), candidate(storage, candidate_id, version)
    _confirm(candidate_id, version, confirmation)
    if state(storage, candidate_id, version) != "CANDIDATE_READY":
        raise PipelineError("invalid_transition", "Only a candidate in the state CANDIDATE_READY can be decided.")
    now_possible = {**e, "service_compatibility": service_compatibility(c["classes"], c["recipe"]["architecture"])}
    person = approval.check(storage, now_possible, form, storage.get_json(e["evaluation"]["path"])["gates"], e["started_by"])
    storage.put_json(f"{key(candidate_id, version)}/decision.json", form)
    new = "APPROVED" if form["decision"] == "APPROVE" else "REJECTED"
    return move(storage, candidate_id, version, new, by=person["id"], form_sha256=sha256_data(form), service_before=live_models())


def reject(storage, candidate_id: str, version: str, person_id: str, reason: str) -> dict:
    person = approval.authorised(storage, person_id, "release_approver")
    if not str(reason).strip():
        raise PipelineError("reason_missing", "Give the reason.")
    return move(storage, candidate_id, version, "REJECTED", by=person["id"], reason=reason.strip())


def record_deployment(storage, candidate_id: str, version: str, person_id: str, reference: str, confirmation: str) -> dict:
    """Write down that a person put this approved model into the service. This function changes nothing there."""
    e = entry(storage, candidate_id, version)
    _confirm(candidate_id, version, confirmation)
    if state(storage, candidate_id, version) != "APPROVED":
        raise PipelineError("not_approved", "Only an approved candidate can be deployed.")
    person = approval.authorised(storage, person_id, "release_manager")
    if not str(reference).strip():
        raise PipelineError("reference_missing", "Name the change or ticket that deployed the model.")
    live = live_models()
    if e["checkpoint"]["sha256"] not in {m["checkpoint_sha256"] for m in live.values()}:
        raise PipelineError("not_in_service", "The service's model list does not contain this model, so it is not deployed.")
    return move(storage, candidate_id, version, "DEPLOYED", by=person["id"], reference=reference.strip(), service_now=live)


def record_rollback(storage, candidate_id: str, version: str, person_id: str, reason: str, confirmation: str) -> dict:
    """Write down that a person took the model out again and that the models from before the deployment are back."""
    _confirm(candidate_id, version, confirmation)
    person = approval.authorised(storage, person_id, "release_manager")
    if not str(reason).strip():
        raise PipelineError("reason_missing", "Give the reason.")
    approved = [e for e in history(storage, candidate_id, version) if e["state"] == "APPROVED"]
    if state(storage, candidate_id, version) != "DEPLOYED" or live_models() != approved[-1]["service_before"]:
        raise PipelineError("not_rolled_back", "The service's model list is not back to the models from before the approval.")
    return move(storage, candidate_id, version, "ROLLED_BACK", by=person["id"], reason=reason.strip())


def overview(storage) -> list:
    return [{"candidate_id": c, "version": v, "state": state(storage, c, v)} for c in storage.children("candidates") for v in storage.children(f"candidates/{c}")]
