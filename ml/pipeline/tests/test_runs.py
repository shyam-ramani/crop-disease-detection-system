"""The whole process: order, records, failures, retry, model list, approval, package. All pictures are SYNTHETIC."""

import ast
import json
import os
from pathlib import Path

import numpy as np
import pytest

from ml.inference import CropDiseasePredictor
from ml.pipeline import __main__ as cli
from ml.pipeline import approval, evaluation, handoff, orchestrator, registry, splits, training
from ml.pipeline.common import SERVICE_REGISTRY, file_lock, production_files, sha256_file
from ml.pipeline.orchestrator import STAGES, Pipeline
from ml.pipeline.tests import support as S
from ml.pipeline.tests.test_datasets import _Stop

MODEL = ("cotton-test", "0.0.1")
CONFIRM = "cotton-test 0.0.1"


def fake_training(monkeypatch):
    """A real but untrained model, for tests that are not about training."""
    def train(cfg, prep, learning, roots, classes, crop, out, continue_from=None, on_epoch=None):
        model, start = training.build_model(cfg["architecture"], len(classes))
        training._save({"model_state_dict": model.state_dict(), "class_names": classes, "arch": cfg["architecture"], "crop": crop, "epoch": 0, "config": {}}, out / "best.pt")
        return {"checkpoint_sha256": sha256_file(out / "best.pt"), "weights_sha256": "x", "starting_weights": start}
    monkeypatch.setattr(training, "train", train)


# ---- a complete run

def test_complete_run(finished):
    state = finished.state("run-1")
    done = {k: v["status"] for k, v in state["stages"].items()}
    assert state["status"] == "APPROVAL_PENDING" and list(done) == list(STAGES) and len(STAGES) == 15
    assert [s for s in STAGES if done[s] != "COMPLETED"] == ["human_approval", "deployment_handoff"]
    for name in STAGES[:13]:
        a = state["stages"][name]["attempts"][0]
        assert a["started_at"] <= a["ended_at"] and a["input_sha256"] and a["result_sha256"] == a["files"]["result.json"] and a["error"] is None
    log = finished.storage.events("runs/run-1/log.jsonl")
    assert [e["event"] for e in log][:2] == ["run_created", "stage_started"] and log[-1]["event"] == "approval_pending"
    assert sum(e["event"] == "epoch" for e in log) == 3
    assert registry.overview(finished.storage) == [{"model_id": "cotton-test", "version": "0.0.1", "state": "REVIEW_REQUIRED"}]


def test_model_record_is_complete(finished):
    e = registry.entry(finished.storage, *MODEL)
    for field in ("model_id", "version", "crop", "architecture", "dataset", "run_id", "checkpoint", "preprocessing", "class_mapping", "reports", "registered_at", "weights_sha256",
                  "code", "licence_status", "service_config", "starting_weights"):
        assert e[field], field
    assert e["trained_on_synthetic_photos"] is True and e["commercial_use"] == "NOT_APPROVED" and e["service_compatibility"] == {
        "compatible": True, "reasons": [], "checked_with": "ml.inference.CropDiseasePredictor"}
    assert [h["state"] for h in registry.history(finished.storage, *MODEL)] == ["EXPERIMENTAL", "EVALUATED", "REVIEW_REQUIRED"]


def test_reports_agree_with_the_saved_model(finished):
    """Measure the final file again, from the photos, with the class that the service uses."""
    state, storage = finished.state("run-1"), finished.storage
    made, measured, calibrated = (finished.result(state, s) for s in ("artifact_creation", "evaluation", "calibration"))
    split = splits.load(storage, "synthetic-test", "1", "split-1")
    folder = storage.local_path(made["checkpoint"]).parent
    p = CropDiseasePredictor(folder / "model.pt", folder / "config.json", device="cpu")
    rows = [r for r in split._rows if r["split"] == "test"]
    answers = [p.predict(str(split.roots[r["source_id"]] / r["path"])) for r in rows]
    assert np.mean([a["predicted_class"] == r["class_name"] for a, r in zip(answers, rows)]) == pytest.approx(measured["accuracy"], abs=1e-4)
    assert np.mean([a["confidence"] for a in answers]) == pytest.approx(calibrated["test_after"]["confidence"]["mean"], abs=2e-4)
    assert calibrated["fitted_on"] == "val" and p.temperature == calibrated["temperature"]


def test_temperature_does_not_depend_on_test_photos(finished, monkeypatch):
    rng, given = np.random.default_rng(0), {}
    for part, strength in (("val", 2.0), ("test", 6.0)):  # two parts that need clearly different temperatures
        z = rng.normal(size=(1500, 10)) * 2
        given[part] = (z * strength, np.array([rng.choice(10, p=q) for q in evaluation.softmax(z)]))
    monkeypatch.setattr(finished, "_saved", lambda state, part: given[part])
    out = finished._calibration({"evaluation": evaluation.config()}, None, None)
    assert out["temperature"] == pytest.approx(2.0, rel=0.1) and out["test_before"]["temperature"] == 1.0 and out["test_after"]["temperature"] == out["temperature"]


def test_test_photo_use_is_recorded(finished):
    split = splits.load(finished.storage, "synthetic-test", "1", "split-1")
    uses = finished.storage.events(f"{split._place}/test_use.jsonl")
    assert [u["purpose"] for u in uses] == ["evaluation", "error_analysis", "baseline_comparison"] and {u["run_id"] for u in uses} == {"run-1"}


@pytest.mark.skipif(not S.HAVE_MODELS, reason="BLOCKED: the V1 and V2 files are not on this computer")
def test_comparison_with_v1_and_v2(finished):
    out = finished.result(finished.state("run-1"), "baseline_comparison")
    assert set(out["baselines"]) == {"V1", "V2"} and out["decision"].startswith("none")
    for name, b in out["baselines"].items():
        assert b["comparison"] == "COMPATIBLE" and b["automatic_selection"] is False and b["baseline_result"]["images"] == b["candidate_result"]["images"]
        assert sum(b["same_photos"].values()) == b["images"] and b["baseline_result"]["cost"]["checkpoint_mb"] > 10 and set(b["baseline_result"]["per_class"]) == set(S.CLASSES)
    assert "only" in out["baselines"]["V2"]["part_measured"]


def test_a_finished_run_is_not_repeated(finished, monkeypatch):
    monkeypatch.setattr(training, "train", lambda *a, **k: pytest.fail("training ran again"))
    before = finished.state("run-1")
    assert finished.run("run-1")["stages"] == before["stages"]


# ---- failures

@pytest.mark.parametrize("stage, target", [("training", (training, "train")), ("evaluation", (evaluation, "logits_for")), ("baseline_comparison", (orchestrator.comparison, "compare")),
                                           ("artifact_creation", (handoff, "service_compatibility")), ("registry_registration", (registry, "register"))])
def test_failed_stage_and_retry(ready, monkeypatch, stage, target):
    if stage != "training":
        fake_training(monkeypatch)
    ready.create(S.plan(baselines=["V1"] if S.HAVE_MODELS and stage == "baseline_comparison" else []))
    if stage == "baseline_comparison" and not S.HAVE_MODELS:
        pytest.skip("BLOCKED: the V1 file is not on this computer")
    with monkeypatch.context() as m:
        def fail(*a, **k):
            raise RuntimeError("planned failure")
        m.setattr(*target, fail)
        state = ready.run("run-1")
    position = STAGES.index(stage)
    assert state["status"] == "FAILED" and "planned failure" in state["stages"][stage]["attempts"][0]["error"]
    assert all(state["stages"][s]["status"] == "PENDING" for s in STAGES[position + 1:]) and registry.overview(ready.storage) == []
    first = state["stages"][stage]["attempts"][0]["folder"]
    trace = ready.storage.local_path(f"{first}/error.txt").read_text(encoding="utf-8")
    assert "planned failure" in trace
    with _Stop("retry_needed"):
        ready.run("run-1")
    fake_training(monkeypatch)
    again = ready.run("run-1", retry=True)
    assert again["status"] == "APPROVAL_PENDING" and [a["number"] for a in again["stages"][stage]["attempts"]] == [1, 2]
    assert again["stages"][stage]["attempts"][0]["error"] and ready.storage.local_path(f"{first}/error.txt").read_text(encoding="utf-8") == trace
    assert all(len(again["stages"][s]["attempts"]) == 1 for s in STAGES[:position]), "finished stages were not repeated"


def test_interrupted_training_goes_on(ready, monkeypatch):
    ready.create(S.plan(training={"architecture": "resnet18"}, baselines=[]))
    real, calls = training.train, []

    def cut(*a, on_epoch, **k):
        calls.append(k["continue_from"])

        def stop(e):
            on_epoch(e)
            if e["epoch"] == 2 and len(calls) == 1:
                raise KeyboardInterrupt
        return real(*a, on_epoch=stop, **k)
    monkeypatch.setattr(training, "train", cut)
    with pytest.raises(KeyboardInterrupt):
        ready.run("run-1")
    state = ready.state("run-1")
    assert state["status"] == state["stages"]["training"]["status"] == "INTERRUPTED"
    done = ready.run("run-1")
    assert done["status"] == "APPROVAL_PENDING" and calls[0] is None and calls[1].name == "last.pt"
    result = ready.result(done, "training")
    assert result["continued"] is True and result["epochs"] == 3
    e = registry.entry(ready.storage, *MODEL)
    assert e["service_compatibility"]["compatible"] is False and "EfficientNet-B0 only" in e["service_compatibility"]["reasons"][0]


def test_power_cut_is_noticed(ready, monkeypatch):
    fake_training(monkeypatch)
    ready.create(S.plan(baselines=[]))
    with monkeypatch.context() as m:
        m.setattr(Pipeline, "_finish", lambda *a, **k: (_ for _ in ()).throw(SystemExit()))
        with pytest.raises(SystemExit):
            ready.run("run-1")
    assert ready.state("run-1")["stages"]["dataset_registration"]["status"] == "RUNNING"
    state = ready.run("run-1")
    assert state["status"] == "APPROVAL_PENDING" and [a["error"] is None for a in state["stages"]["dataset_registration"]["attempts"]] == [False, True]


def test_two_programs_cannot_work_on_one_run(ready):
    ready.create(S.plan())
    with file_lock(str(ready.storage.local_path("runs/run-1/run.lock"))):
        with _Stop("locked"):
            ready.run("run-1")


def test_rejected_and_unreviewed_data_stop_the_run(tmp_path, pictures):
    storage, _ = S.registered(tmp_path, pictures, source={**S.REAL, "licence_statements": []})
    p = Pipeline(storage)
    p.create(S.plan())
    state = p.run("run-1")
    assert state["status"] == "BLOCKED" and state["stages"]["dataset_validation"]["status"] == "BLOCKED" and state["stages"]["training"]["attempts"] == []
    assert "license_status_unknown" in state["stages"]["dataset_validation"]["attempts"][0]["error"]
    S.name_people(storage)
    orchestrator.validation.review(storage, "synthetic-test", "1", "tester-data", ["license_status_unknown"], "TEST", "synthetic-test 1")
    p.storage.append_event("datasets/synthetic-test/1/events.jsonl", {"status": "REJECTED", "report": orchestrator.datasets.status(storage, "synthetic-test", "1")["report"]})
    state = p.run("run-1")
    assert state["status"] == "FAILED" and state["stages"]["dataset_validation"]["attempts"][-1]["code"] == "dataset_rejected"


def test_missing_class_stops_before_training(tmp_path, monkeypatch):
    root = S.make_folders(tmp_path / "data", per_class=8, classes=S.CLASSES[:9])
    storage, report = S.checked(tmp_path, root, expected_classes=S.CLASSES[:9])
    assert report["status"] == "VALIDATED"
    p = Pipeline(storage)
    p.create(S.plan())
    state = p.run("run-1")
    assert state["status"] == "FAILED" and state["stages"]["training"]["attempts"][0]["code"] == "classes_incomplete"


def test_changed_photo_stops_the_run(tmp_path):
    root = S.make_folders(tmp_path / "data", per_class=8)
    storage, _ = S.checked(tmp_path, root)
    S.picture(9).save(root / "healthy" / "SYNTHETIC_000.png")
    p = Pipeline(storage)
    p.create(S.plan())
    assert p.run("run-1")["stages"]["preprocessing"]["attempts"][0]["code"] == "photos_changed"


def test_changed_results_and_plans_are_refused(finished_copy):
    path = finished_copy._path(finished_copy.state("run-1"), "evaluation", "result.json")
    path.write_text(path.read_text(encoding="utf-8").replace('"accuracy"', '"Accuracy"', 1), encoding="utf-8")
    with _Stop("artifact_changed"):
        finished_copy.run("run-1")
    with _Stop("artifact_changed"):
        registry.entry(finished_copy.storage, *MODEL)
    plan = finished_copy.storage.local_path("runs/run-1/plan.json")
    plan.write_text(plan.read_text(encoding="utf-8").replace('"threshold": 0.0', '"threshold": -1'), encoding="utf-8")
    with _Stop("plan_changed"):
        finished_copy.run("run-1")


@pytest.mark.parametrize("changes, code", [({"model": {"version": "v1"}}, "reserved_version"), ({"model": {"version": "1.0.0"}}, "reserved_version"), ({"model": {"version": "../v1"}}, "invalid_name"),
                                           ({"run_id": "../x"}, "invalid_name"), ({"deploy": True}, "invalid_config"), ({"baselines": ["V3"]}, "unknown_baseline"),
                                           ({"training": {"output_dir": "ml/models"}}, "invalid_config"), ({"started_by": ""}, "invalid_config")])
def test_wrong_plans(ready, changes, code):
    with _Stop(code):
        ready.create(S.plan(**changes))
    assert not ready.storage.exists("runs")


def test_names_are_used_once(finished_copy):
    with _Stop("already_exists"):
        finished_copy.create(S.plan("run-2"))
    with _Stop("already_exists"):
        finished_copy.create(S.plan("run-1", model={"version": "0.0.2"}))


# ---- protection of V1 and V2

def test_a_change_of_a_production_file_is_an_alarm(ready, monkeypatch):
    fake_training(monkeypatch)
    ready.create(S.plan(baselines=[]))
    answers = iter([{"a": "1"}, {"a": "2"}])
    monkeypatch.setattr(orchestrator, "production_files", lambda: next(answers))
    with _Stop("production_files_changed"):
        ready.run("run-1")
    assert ready.state("run-1")["status"] == "FAILED"


def test_production_files_are_watched_and_unchanged(finished):
    files = production_files()
    assert "ai-service/model_registry.json" in files
    if S.HAVE_MODELS:
        live = json.loads(SERVICE_REGISTRY.read_text(encoding="utf-8"))["models"]
        for crop in live:
            assert files[f"ml/models/{live[crop]['checkpoint']}"] == live[crop]["checkpoint_sha256"]
        assert sum(f.startswith("ml/experiments/e5b2/inference_artifacts/checkpoints/") for f in files) == 3


def test_the_code_has_no_way_to_deploy_or_download():
    """Only storage, the lock, the form file and the training folder are opened for writing."""
    folder, found = Path(orchestrator.__file__).parent, []
    for file in folder.glob("*.py"):
        text = file.read_text(encoding="utf-8")
        for word in ("requests", "urllib", "http.client", "socket", "boto", "docker", "load_state_dict_from_url", "extractall", "eval(", "exec(", "pickle"):
            assert word not in text.replace(".eval()", ""), (file.name, word)
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open":
                mode = next((a.value for a in node.args[1:2] if isinstance(a, ast.Constant)), "r")
                if set(mode) & set("wax+"):
                    found.append((file.name, mode))
    assert sorted(found) == [("__main__.py", "x"), ("common.py", "a+b"), ("storage.py", "ab"), ("storage.py", "wb"), ("training.py", "w")]


# ---- model list

def test_versions_and_states(finished_copy):
    s = finished_copy.storage
    e = registry.entry(s, *MODEL)
    facts = {k: v for k, v in e.items() if k not in ("model_id", "version", "registered_at", "checkpoint", "reports", "record_sha256", "commercial_use")}
    reports = {k: v["path"] for k, v in e["reports"].items()}
    with _Stop("already_exists"):
        registry.register(s, *MODEL, e["checkpoint"]["path"], facts, reports)
    with _Stop("reports_missing"):
        registry.register(s, "cotton-test", "0.0.2", e["checkpoint"]["path"], facts, {k: v for k, v in reports.items() if k != "calibration"})
    for new in ("EXPERIMENTAL", "EVALUATED", "DEPLOYMENT_ELIGIBLE", "DEPLOYED"):
        with _Stop("invalid_transition"):
            registry._move(s, *MODEL, new, by="somebody")
    for new in ("APPROVED", "DEPLOYMENT_ELIGIBLE", "DEPLOYED", "REJECTED"):
        with _Stop("person_required"):
            registry._move(s, *MODEL, new, by="pipeline")
    assert registry.state(s, *MODEL) == "REVIEW_REQUIRED"
    assert registry.withdraw(s, *MODEL, "tester-approve", "TEST")["state"] == "WITHDRAWN"
    with _Stop("invalid_transition"):
        registry.withdraw(s, *MODEL, "tester-approve", "TEST")


def test_changed_model_file_or_entry(finished_copy):
    s = finished_copy.storage
    e = registry.entry(s, *MODEL)
    form = S.filled_form(e)
    with open(s.local_path(e["checkpoint"]["path"]), "ab") as f:
        f.write(b"x")
    with _Stop("artifact_changed"):
        finished_copy.decide("run-1", form, CONFIRM)
    path = s.local_path("registry/cotton-test/0.0.1/entry.json")
    path.write_text(path.read_text(encoding="utf-8").replace("NOT_APPROVED", "APPROVED"), encoding="utf-8")
    with _Stop("damaged_record"):
        registry.entry(s, *MODEL)


# ---- approval

def test_nobody_can_approve_at_first(finished_copy):
    s = finished_copy.storage
    s.local_path("approvers.json").unlink()
    with _Stop("no_approvers"):
        finished_copy.decide("run-1", S.filled_form(registry.entry(s, *MODEL)), CONFIRM)
    assert not (orchestrator.ROOT / "ml/pipeline/templates/approvers.json").exists()


@pytest.mark.parametrize("review", sorted(approval.REVIEWS))
def test_each_review_is_needed(finished_copy, review):
    form = S.filled_form(registry.entry(finished_copy.storage, *MODEL))
    for change, code in (({"result": "OPEN"}, "review_missing"), ({"evidence": ""}, "review_missing"), ({"reviewer_id": "tester-approve"}, "not_authorised"), ({"reviewer_id": "tester-starter"}, "same_person")):
        bad = {**form, "reviews": {**form["reviews"], review: {**form["reviews"][review], **change}}}
        with _Stop(code):
            finished_copy.decide("run-1", bad, CONFIRM)
    with _Stop("invalid_config"):
        finished_copy.decide("run-1", {**form, "reviews": {k: v for k, v in form["reviews"].items() if k != review}}, CONFIRM)
    assert registry.state(finished_copy.storage, *MODEL) == "REVIEW_REQUIRED" and finished_copy.state("run-1")["status"] == "APPROVAL_PENDING"


def test_the_approval_itself(finished_copy):
    s = finished_copy.storage
    e = registry.entry(s, *MODEL)
    form = S.filled_form(e)
    for change, confirm, code in (
            (approval.template(e), CONFIRM, "approval_missing"), ({"decision": "approve"}, CONFIRM, "approval_missing"), ({"statement": " "}, CONFIRM, "approval_missing"),
            ({"approver_id": "nobody"}, CONFIRM, "not_authorised"), ({"approver_id": "tester-review"}, CONFIRM, "not_authorised"), ({"approver_id": "tester-starter"}, CONFIRM, "same_person"),
            ({"checkpoint_sha256": "0" * 64}, CONFIRM, "wrong_model"), ({}, "yes", "not_confirmed"), ({}, "", "not_confirmed")):
        with _Stop(code):
            finished_copy.decide("run-1", {**form, **change}, confirm)
    with _Stop("wrong_order"):
        finished_copy.hand_over("run-1", "tester-release")
    with _Stop("not_approved"):
        handoff.create(s, *MODEL, person_id="tester-release")
    assert finished_copy.decide("run-1", form, CONFIRM)["by"] == "tester-approve" and registry.state(s, *MODEL) == "APPROVED"
    with _Stop("wrong_order"):
        finished_copy.decide("run-1", form, CONFIRM)


@pytest.mark.parametrize("limit, status", [(S.gates(1.01), "FAIL"), (None, "NOT_CONFIGURED"), (S.gates(metric="extra.poor_photos.accepted_share"), "NOT_MEASURED")])
def test_limits_block_approval(ready, monkeypatch, limit, status):
    fake_training(monkeypatch)
    ready.create(S.plan(baselines=[]), limit)
    ready.run("run-1")
    S.name_people(ready.storage)
    assert set(ready.result(ready.state("run-1"), "baseline_comparison")["gates"].values()) == {status}
    with _Stop("limits_not_met"):
        ready.decide("run-1", S.filled_form(registry.entry(ready.storage, *MODEL)), CONFIRM)


def test_model_that_the_service_cannot_load_is_not_approved(ready, monkeypatch):
    fake_training(monkeypatch)
    ready.create(S.plan(training={"architecture": "resnet18"}, baselines=[]), S.gates())
    ready.run("run-1")
    S.name_people(ready.storage)
    with _Stop("not_servable"):
        ready.decide("run-1", S.filled_form(registry.entry(ready.storage, *MODEL)), CONFIRM)


def test_rejection_is_final(finished_copy):
    s = finished_copy.storage
    form = {**approval.template(registry.entry(s, *MODEL)), "decision": "REJECT", "approver_id": "tester-approve", "statement": "TEST ONLY"}
    finished_copy.decide("run-1", form, CONFIRM)
    assert registry.state(s, *MODEL) == finished_copy.state("run-1")["status"] == "REJECTED"
    with _Stop("not_approved"):
        finished_copy.hand_over("run-1", "tester-release")


# ---- package for Member 2

def test_package_after_approval(finished_copy):
    s, before = finished_copy.storage, production_files()
    finished_copy.decide("run-1", S.filled_form(registry.entry(s, *MODEL)), CONFIRM)
    with _Stop("not_authorised"):
        finished_copy.hand_over("run-1", "tester-approve")
    m = finished_copy.hand_over("run-1", "tester-release")
    folder = s.local_path("handoff/cotton-test/0.0.1")
    assert m["deploys_anything"] is False and handoff.verify(folder) == [] and registry.state(s, *MODEL) == "DEPLOYMENT_ELIGIBLE"
    new, old = (json.loads((folder / f"{n}_registry_entry.json").read_text(encoding="utf-8"))["cotton"] for n in ("proposed", "rollback"))
    live = json.loads(SERVICE_REGISTRY.read_text(encoding="utf-8"))["models"]["cotton"]
    assert old == live and set(new) == set(live) and new["checkpoint_sha256"] == sha256_file(folder / new["checkpoint"]) and new["class_names"] == live["class_names"]
    config = json.loads((folder / new["config"]).read_text(encoding="utf-8"))
    for field in ("arch", "class_names", "temperature", "low_confidence_threshold", "preprocessing"):  # the fields that the service compares at start
        assert config[field] == new[field]
    with _Stop("not_confirmed"):
        registry.record_deployment(s, *MODEL, "tester-release", "TEST", "")
    with _Stop("not_authorised"):
        registry.record_deployment(s, *MODEL, "tester-approve", "TEST", CONFIRM)
    assert registry.record_deployment(s, *MODEL, "tester-release", "TEST", CONFIRM)["state"] == "DEPLOYED"
    assert production_files() == before, "writing down a deployment changes no service file"
    (folder / new["checkpoint"]).write_bytes(b"changed")
    assert handoff.verify(folder) == [new["checkpoint"]]


# ---- command line

def test_command_line(tmp_path, pictures, capsys):
    w = ["--workspace", str(tmp_path / "w")]
    (tmp_path / "d.json").write_text(json.dumps(S.declaration(pictures)), encoding="utf-8")
    assert cli.main([*w, "register", str(tmp_path / "d.json")]) == 0 and cli.main([*w, "validate", "synthetic-test", "1"]) == 0
    assert cli.main([*w, "split-preview", "synthetic-test", "1"]) == 0 and cli.main([*w, "models"]) == 0
    capsys.readouterr()
    assert cli.main([*w, "validate", "synthetic-test", "9"]) == 1 and "Stopped (" in capsys.readouterr().err
    assert cli.main(["--workspace", str(orchestrator.ROOT / "ml" / "models"), "models"]) == 1


def test_command_line_decisions_need_a_person(finished_copy, tmp_path, capsys, monkeypatch):
    w = ["--workspace", str(finished_copy.storage.root)]
    form = tmp_path / "form.json"
    assert cli.main([*w, "approval-form", *MODEL, str(form)]) == 0
    assert {r["result"] for r in json.loads(form.read_text(encoding="utf-8"))["reviews"].values()} == {"OPEN"}
    form.write_text(json.dumps(S.filled_form(registry.entry(finished_copy.storage, *MODEL))), encoding="utf-8")
    monkeypatch.setattr("sys.stdin", open(os.devnull))
    assert cli.main([*w, "decide", "run-1", str(form)]) == 1 and "person_required" in capsys.readouterr().err
    assert registry.state(finished_copy.storage, *MODEL) == "REVIEW_REQUIRED"
