"""The complete way of a candidate: gates, permit, job, evaluation, decision, deployment record. Also the remote plan."""

import copy
import json
import os
import shutil
import subprocess
import sys
import tarfile

import numpy as np
import pytest

from ml.cloud import engine, evaluate, jobs, providers, registry
from ml.cloud.__main__ import main
from ml.cloud.tests.helpers import (APPROVERS, CLASSES, RECIPE, SOURCE, WHO, events, gates, permitted, reader, ready, request, store, test_photos, tiny, training_photos,
                                    validated)
from ml.pipeline import approval
from ml.pipeline.common import SERVICE_REGISTRY, PipelineError, production_files, read_json, sha256_file
from ml.pipeline.tests.support import HAVE_MODELS

NEW_PLACE = {**SOURCE, "source_id": "new-place"}
TESTS = {"id": "tests", "version": "1"}


def code(work):
    with pytest.raises(PipelineError) as e:
        work()
    return e.value.code


@pytest.fixture
def small(monkeypatch):
    from ml.pipeline import evaluation, training
    monkeypatch.setattr(engine, "build_model", tiny)
    real = training.build_model
    monkeypatch.setattr(evaluation, "build_model", lambda arch, n, *a: tiny(arch, n) if n == len(CLASSES) else real(arch, n, *a))


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "photos"


def trained(tmp_path, folder, **changes):
    recipe = {**RECIPE, "fine_tune_epochs": 12, "head_lr": 0.01, "fine_tune_lr": 0.01, "augmentation": "none"}  # enough for the tiny network to learn the colours
    storage, job, _ = ready(tmp_path, training_photos(folder, (3, 1)), folder, **{"recipe": recipe, **changes})
    jobs.run(job)
    jobs.collect(storage, *WHO, job)
    return storage


def with_tests(tmp_path, folder):
    _, report = validated(tmp_path, test_photos(folder), folder, dataset_id="tests", purpose="evaluation", sources=[SOURCE, NEW_PLACE])
    assert report["status"] in ("VALIDATED", "REQUIRES_REVIEW"), report["findings"]
    assert report["status"] == "VALIDATED", [f for f in report["findings"] if f["severity"] != "warning"]


def approve_form(storage, **changes):
    form = registry.approval_form(storage, *WHO)
    form.update(decision="APPROVE", approver_id="boss", statement="test", **changes)
    for r in form["reviews"].values():
        r.update(result="ACCEPTED", reviewer_id="rev", evidence="test")
    return form


# ---- before training

def test_gates_must_be_agreed_and_complete_before_training(tmp_path, folder):
    storage, _ = validated(tmp_path, training_photos(folder, (1, 0)), folder)
    open_gate, short = gates(), gates()
    open_gate["gates"][0]["threshold"] = None
    short["gates"] = [{**short["gates"][0], "id": "acc", "metric": "summary.unseen_accuracy"}]
    for bad in (open_gate, short):
        assert code(lambda: registry.create(storage, request(gates=bad))) == "gates_not_agreed"


def test_shipped_gates_template_blocks_until_people_agree():
    assert code(lambda: evaluate.check_gates(read_json(registry.SERVICE_REGISTRY.parents[1] / "ml/cloud/templates/gates.json"))) == "gates_not_agreed"


def test_no_training_without_checked_data_or_permit(tmp_path, folder):
    photos = training_photos(folder, (1, 0))
    storage, report = validated(tmp_path, photos[:-1], folder)
    assert "class_without_training_photos" in str(report["findings"])
    registry.create(storage, request())
    assert code(lambda: registry.confirm_data(storage, *WHO)) == "dataset_not_validated"
    assert code(lambda: permitted(storage)) == "invalid_transition"
    assert code(lambda: jobs.prepare(storage, *WHO, tmp_path / "j")) == "no_permit"


def test_permit_needs_the_right_person_and_is_used_once(tmp_path, folder):
    storage, _ = validated(tmp_path, training_photos(folder, (1, 0)), folder)
    registry.create(storage, request())
    registry.confirm_data(storage, *WHO)
    assert code(lambda: permitted(storage, approver_id="rev")) == "not_authorised" and code(lambda: permitted(storage, decision="OPEN")) == "approval_missing"
    assert code(lambda: permitted(storage, max_hours=1000)) == "approval_missing" and code(lambda: permitted(storage, candidate_sha256="x")) == "wrong_model"
    permitted(storage)
    jobs.prepare(storage, *WHO, tmp_path / "j")
    jobs.failed(storage, *WHO, "test")
    assert code(lambda: jobs.prepare(storage, *WHO, tmp_path / "k")) == "no_permit"
    permitted(storage)
    jobs.prepare(storage, *WHO, tmp_path / "k")
    assert registry.state(storage, *WHO) == "TRAINING"


def test_the_starter_cannot_permit_the_own_training(tmp_path, folder):
    storage, _ = validated(tmp_path, training_photos(folder, (1, 0)), folder)
    registry.create(storage, request(started_by="Test Approver"))
    registry.confirm_data(storage, *WHO)
    assert code(lambda: permitted(storage)) == "same_person"


def test_evaluation_data_can_never_train(tmp_path, folder):
    with_tests(tmp_path, folder)
    assert code(lambda: registry.create(store(tmp_path), request(dataset=TESTS))) == "test_photos_in_training"


def test_locked_list_needs_its_plan_and_all_photos(tmp_path, folder):
    storage, _ = validated(tmp_path, training_photos(folder, (1, 0)), folder, locked_plan="v3_shared_x3")
    assert code(lambda: registry.create(storage, request())) == "plan_needed"
    c = registry.create(storage, request(recipe={"plan": "v3_shared_x3", "experiment": "X3-A"}))
    assert c["recipe"]["batch_size"] == 32 and c["plan"]["sha256"]
    photos = training_photos(folder, (1, 0))
    copy_ = {**photos[0], "photo_id": "copy"}
    validated(tmp_path, [*photos, copy_], folder, dataset_id="other", locked_plan="v3_shared_x3")
    registry.create(storage, request(version="a2", dataset={"id": "other", "version": "1"}, recipe={"plan": "v3_shared_x3", "experiment": "X3-A"}))
    assert code(lambda: registry.confirm_data(storage, "test-model", "a2")) == "locked_list_not_complete"


# ---- states

def test_every_forbidden_step_is_refused(tmp_path, monkeypatch):
    storage = store(tmp_path)
    for old, allowed in registry.NEXT.items():
        monkeypatch.setattr(registry, "state", lambda *a, s=old: s)
        for new in set(registry.STATES) - allowed:
            assert code(lambda: registry.move(storage, *WHO, new, by="boss")) == "invalid_transition"
    for new in ("APPROVED", "REJECTED", "DEPLOYED", "ROLLED_BACK"):
        assert code(lambda: registry.move(storage, *WHO, new)) == "person_required"
    assert set(registry.STATES) == {"CREATED", "DATA_VALIDATED", "TRAINING", "TRAINING_FAILED", "EVALUATION_PENDING", "EVALUATION_FAILED", "CANDIDATE_READY",
                                    "APPROVED", "REJECTED", "DEPLOYED", "ROLLED_BACK"}
    assert [s for s, following in registry.NEXT.items() if "DEPLOYED" in following] == ["APPROVED"]


# ---- job

def test_job_folder_is_sealed_and_holds_no_people(tmp_path, folder):
    storage, job, _ = ready(tmp_path, training_photos(folder, (1, 0)), folder)
    text = (job / "job.json").read_text() + (job / "photos.json").read_text()
    assert not any(p["name"] in text for p in APPROVERS["approvers"]) and "Test Submitter" not in text
    data = read_json(job / "job.json")
    data["permit"]["max_hours"] = 40
    (job / "job.json").write_text(json.dumps(data))
    assert code(lambda: jobs.run(job)) == "job_changed"


def test_result_of_another_job_is_refused(tmp_path, folder, small):
    storage, job, _ = ready(tmp_path, training_photos(folder, (1, 0)), folder)
    assert code(lambda: jobs.collect(storage, *WHO, job)) == "job_not_finished"
    jobs.run(job)
    (job / "out/model.pt").write_bytes(b"other")
    assert code(lambda: jobs.collect(storage, *WHO, job)) == "artifact_changed"


def test_stopped_job_goes_on_with_a_new_permit(tmp_path, folder, small, monkeypatch):
    storage, job, _ = ready(tmp_path, training_photos(folder, (2, 1)), folder)
    source = reader(folder)
    read, n = source.read, []

    def stop(photo):
        n.append(1)
        if len(n) == 60:
            raise KeyboardInterrupt
        return read(photo)
    source.read = stop
    with pytest.raises(KeyboardInterrupt):
        jobs.run(job, source)
    assert events(job)[-1]["status"] == "KILLED"
    jobs.failed(storage, *WHO, "stopped")
    permitted(storage)
    second = tmp_path / "second"
    jobs.prepare(storage, *WHO, second, {"device": "cpu", "min_free_gb": 0}, job)
    r = jobs.run(second)
    assert r["status"] == "FINISHED" and sum(e["event"] == "epoch" for e in events(second)) < 3
    assert jobs.collect(storage, *WHO, second)["state"] == "EVALUATION_PENDING"


# ---- evaluation and decision

@pytest.mark.skipif(not HAVE_MODELS, reason="needs the V1 model files")
def test_from_training_to_rollback(tmp_path, folder, small, monkeypatch):
    before = production_files()
    monkeypatch.setattr(evaluate, "SURE", 0.5)  # the tiny network is rarely surer
    storage = trained(tmp_path, folder)
    with_tests(tmp_path, folder)
    r = jobs.measure(storage, *WHO, TESTS, {"device": "cpu", "threads": 2})
    assert r["passed"] and registry.state(storage, *WHO) == "CANDIDATE_READY", r["gates"]
    s, v1 = r["summary"], r["baselines"]["V1"]
    assert v1["comparison"] == "COMPATIBLE" and set(r["candidate"]) >= {"familiar", "unseen", "unknown", "wrong_crop", "other_plants"} and 0 <= s["unseen_macro_f1"] <= 1
    assert r["candidate"]["unseen"]["cotton"]["confusion"] and "ece" in r["candidate"]["unseen"]["cotton"] and len(v1["recall_difference_per_class"]) == 16 and v1["wrong_names"]["unseen | asked as cotton"]["groups"] == 20
    assert code(lambda: jobs.measure(storage, *WHO, TESTS)) == "invalid_transition"  # one measurement only

    # The present service cannot use this model, so a complete approval is still refused
    form = approve_form(storage)
    assert code(lambda: registry.decide(storage, form, "test-model a1")) == "not_servable"
    assert code(lambda: registry.record_deployment(storage, *WHO, "ops", "T-1", "test-model a1")) == "not_approved"

    # From here on: a pretended service that could use it
    monkeypatch.setattr(registry, "service_compatibility", lambda *a: {"compatible": True, "reasons": []})
    unfinished = copy.deepcopy(form)
    unfinished["reviews"]["calibration"]["result"] = "OPEN"
    assert code(lambda: registry.decide(storage, unfinished, "test-model a1")) == "review_missing"
    assert code(lambda: registry.decide(storage, {**form, "approver_id": "ops"}, "test-model a1")) == "not_authorised"
    assert code(lambda: registry.decide(storage, form, "yes")) == "not_confirmed"
    done = registry.decide(storage, form, "test-model a1")
    assert done["state"] == "APPROVED" and done["by"] == "boss" and done["time"]

    # An approval deploys nothing, and a claim of a deployment is compared with the service's list
    assert code(lambda: registry.record_deployment(storage, *WHO, "ops", "T-1", "test-model a1")) == "not_in_service"
    live = read_json(SERVICE_REGISTRY)
    live["models"]["cotton"]["checkpoint_sha256"] = registry.entry(storage, *WHO)["checkpoint"]["sha256"]
    (tmp_path / "live.json").write_text(json.dumps(live))
    monkeypatch.setattr(registry, "SERVICE_REGISTRY", tmp_path / "live.json")
    assert code(lambda: registry.record_deployment(storage, *WHO, "boss", "T-1", "test-model a1")) == "not_authorised"
    assert registry.record_deployment(storage, *WHO, "ops", "T-1", "test-model a1")["state"] == "DEPLOYED"
    assert code(lambda: registry.record_rollback(storage, *WHO, "ops", "test", "test-model a1")) == "not_rolled_back"
    monkeypatch.setattr(registry, "SERVICE_REGISTRY", SERVICE_REGISTRY)
    assert registry.record_rollback(storage, *WHO, "ops", "test", "test-model a1")["state"] == "ROLLED_BACK"
    assert production_files() == before

    storage.local_path("candidates/test-model/a1/model.pt").write_bytes(b"changed")
    assert code(lambda: registry.entry(storage, *WHO)) == "artifact_changed"


@pytest.mark.skipif(not HAVE_MODELS, reason="needs the V1 model files")
def test_a_missed_gate_ends_the_way_even_with_a_filled_in_form(tmp_path, folder, small):
    storage = trained(tmp_path, folder, gates=gates(**{"summary.unseen_macro_f1": 0.999}))
    with_tests(tmp_path, folder)
    r = jobs.measure(storage, *WHO, TESTS, {"device": "cpu", "threads": 2})
    assert not r["passed"] and registry.state(storage, *WHO) == "EVALUATION_FAILED"
    assert code(lambda: registry.decide(storage, approve_form(storage), "test-model a1")) == "invalid_transition"
    assert registry.reject(storage, *WHO, "boss", "too weak")["state"] == "REJECTED"


@pytest.mark.skipif(not HAVE_MODELS, reason="needs the V1 model files")
def test_a_model_that_knows_nothing_fails_without_opening_the_tests(tmp_path, folder, small, monkeypatch):
    storage = trained(tmp_path, folder)
    with_tests(tmp_path, folder)
    monkeypatch.setattr(evaluate.engine, "outputs", lambda model, r, rows, *a: np.array([-np.eye(16)[CLASSES.index(x["label"])] for x in rows]))
    monkeypatch.setattr(evaluate, "_logits", None)
    r = jobs.measure(storage, *WHO, TESTS, {"device": "cpu"})
    assert not r["passed"] and "not opened" in r["reason"] and registry.state(storage, *WHO) == "EVALUATION_FAILED"


def row(i, **changes):
    return {"photo_id": str(i), "sha256": f"{i:064x}", "source_id": "a", "group_id": "g", "part": "train", "label": CLASSES[0], "augmented": "0",
            "dhash": str(int(np.random.default_rng(i).integers(0, 2**63))), **changes}


def test_tests_must_be_independent():
    learned = [row(1), row(2)]
    ok = row(3, part="unseen_test", source_id="b")
    assert evaluate.independent([ok], learned) == ([ok], 0)
    assert evaluate.independent([ok, row(4, part="familiar_test", dhash=learned[0]["dhash"])], learned) == ([ok], 1)
    assert code(lambda: evaluate.independent([{**ok, "source_id": "a"}], learned)) == "leakage"
    assert code(lambda: evaluate.independent([{**ok, "sha256": learned[0]["sha256"]}], learned)) == "leakage"
    assert code(lambda: evaluate.independent([{**ok, "augmented": "1"}], learned)) == "test_photos_not_independent"
    assert code(lambda: evaluate.independent([ok, ok], learned)) == "test_photos_not_independent"


def test_model_with_other_photo_preparation_is_refused(tmp_path, folder, small, monkeypatch):
    storage = trained(tmp_path, folder)
    path = storage.local_path("candidates/test-model/a1/model.pt")
    assert evaluate.load_candidate(path, sha256_file(path), CLASSES, "cpu")
    assert code(lambda: evaluate.load_candidate(path, "0" * 64, CLASSES, "cpu")) == "artifact_changed"
    monkeypatch.setattr(evaluate.x3, "fingerprint", lambda: "other")
    assert code(lambda: evaluate.load_candidate(path, sha256_file(path), CLASSES, "cpu")) == "preprocessing_differs"


# ---- remote plan

def remote_job(connection=None, **permit):
    return {"permit": {"provider": "runpod", "max_hours": 2, "max_cost": 5, "currency": "USD", **permit}, "connection": connection or {"provider": "s3", "bucket": "b"},
            "options": {"cache_gb": 30}, "recipe": RECIPE, "job_sha256": "x"}


def test_remote_plan_is_only_a_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "very-secret-value")
    plan = providers.write_plan(remote_job(), tmp_path, "runpod", price_per_hour=0.27)
    text = "".join((tmp_path / f).read_text(encoding="utf-8") for f in ("plan.json", "run.sh"))
    assert plan["status"] == "PLAN_ONLY" and plan["cost"]["at_most"] == 0.68 and "very-secret-value" not in text and "AWS_SECRET_ACCESS_KEY" in text
    if shutil.which("bash"):
        assert subprocess.run(["bash", "-n", "run.sh"], cwd=tmp_path).returncode == 0
    assert "timeout" in text and code(lambda: providers.RunPod().start()) == "not_enabled"
    with tarfile.open(tmp_path / "program.tar.gz") as t:
        names = t.getnames()
    assert "ml/cloud/engine.py" in names and all(n.endswith(".py") or n.startswith("ml/requirements") for n in names)
    again = providers.bundle(tmp_path / "again.tar.gz")
    assert again["sha256"] == plan["bundle"]["sha256"]


def test_remote_plan_limits(tmp_path):
    go = lambda job, provider="runpod", price=0.27: code(lambda: providers.write_plan(job, tmp_path, provider, price_per_hour=price))  # noqa: E731
    assert go(remote_job(), "remote-vm") == "not_permitted" and go(remote_job({"provider": "project"})) == "photos_not_reachable"
    assert go(remote_job(max_cost=0.1)) == "cost_limit"
    (tmp_path / "program.tar.gz").unlink()
    assert go(remote_job(), price=None) == "invalid_config"


def test_the_bundle_alone_can_train(tmp_path, folder):
    """Unpack the bundle in an empty folder and run a job there, as a rented machine would. Uses the real network with random start weights."""
    recipe = {**RECIPE, "head_epochs": 1, "fine_tune_epochs": 0}
    storage, job, _ = ready(tmp_path, training_photos(folder, (1, 0)), folder, recipe=recipe, options={"threads": 2})
    providers.bundle(tmp_path / "p.tar.gz")
    with tarfile.open(tmp_path / "p.tar.gz") as t:
        t.extractall(tmp_path / "code", filter="data")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": ""}
    done = subprocess.run([sys.executable, "-m", "ml.cloud", "run-job", str(job)], cwd=tmp_path / "code", env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-1500:]
    assert json.loads(done.stdout)["status"] == "FINISHED" and jobs.collect(storage, *WHO, job)["state"] == "EVALUATION_PENDING"


class Bucket:
    def __init__(self):
        self.files = {}

    def put_object(self, Bucket, Key, Body, IfNoneMatch, Metadata):
        if Key in self.files:
            e = Exception()
            e.response = {"ResponseMetadata": {"HTTPStatusCode": 412}}
            raise e
        self.files[Key] = Body

    def get_object(self, Bucket, Key):
        import io
        return {"Body": io.BytesIO(self.files[Key])}


def test_model_storage(tmp_path):
    (tmp_path / "m").write_bytes(b"model")
    s = providers.S3Artifacts({"provider": "s3", "bucket": "b", "prefix": "models"}, Bucket())
    digest = s.put(tmp_path / "m", "a1/model.pt")
    s.get("a1/model.pt", digest, tmp_path / "copy")
    assert (tmp_path / "copy").read_bytes() == b"model" and code(lambda: s.put(tmp_path / "m", "a1/model.pt")) == "already_exists"
    assert code(lambda: s.get("a1/model.pt", "0" * 64, tmp_path / "x")) == "artifact_changed" and code(lambda: s.put(tmp_path / "m", "../x")) == "unsafe_path"


# ---- commands

def test_commands(tmp_path, folder, capsys, monkeypatch):
    photos = training_photos(folder, (1, 0))
    from ml.cloud.tests.helpers import declare
    for name, content in (("d.json", declare(folder)), ("p.json", photos), ("c.json", request())):
        (tmp_path / name).write_text(json.dumps(content))
    assert main(["register", str(tmp_path / "d.json"), str(tmp_path / "p.json")]) == 0 and main(["validate", "synthetic", "1"]) == 0
    assert main(["create", str(tmp_path / "c.json")]) == 0 and main(["confirm-data", *WHO]) == 0 and main(["list"]) == 0
    assert "DATA_VALIDATED" in capsys.readouterr().out
    assert main(["permit-form", *WHO]) == 0
    form = {**json.loads(capsys.readouterr().out), "decision": "PERMIT"}
    (tmp_path / "f.json").write_text(json.dumps(form), encoding="utf-16")  # as Windows PowerShell writes it
    assert main(["permit", *WHO, "--form", str(tmp_path / "f.json"), "--confirm", "test-model a1"]) == 1 and "approval_missing" in capsys.readouterr().err
    assert main(["permit", *WHO, "--form", "missing.json", "--confirm", "x"]) == 1 and "file_not_readable" in capsys.readouterr().err
    assert main(["prepare-job", *WHO, "--folder", str(tmp_path / "j")]) == 1 and "no_permit" in capsys.readouterr().err
    (tmp_path / "s.json").write_text('{"provider": "project"}')
    assert main(["register-x3", "1", "--submitted-by", "Test", "--connection", str(tmp_path / "s.json")]) == 1
    assert "plan_not_approved" in capsys.readouterr().err
