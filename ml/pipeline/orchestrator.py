"""Run the stages in order and write down everything: status, start, end, input, output, failure and retry.

A finished stage is not repeated. A failed stage stops the run. The run ends at "approval pending"; people do the rest.
"""

import json
import traceback

import numpy as np

from ml.pipeline import comparison, datasets, evaluation, handoff, preprocessing, registry, splits, training, validation
from ml.pipeline.common import (
    ROOT, PipelineError, check_keys, check_name, class_mapping, code_version, file_lock, now, production_files, read_json, sha256_data, sha256_file,
)

STAGES = ("dataset_registration", "dataset_validation", "quality_analysis", "provenance_check", "leakage_check", "preprocessing", "training", "evaluation",
          "calibration", "error_analysis", "baseline_comparison", "artifact_creation", "registry_registration", "human_approval", "deployment_handoff")
_BY_PEOPLE = ("human_approval", "deployment_handoff")
DEFAULT_GATES = ROOT / "ml" / "pipeline" / "templates" / "gates.json"


class Blocked(PipelineError):
    """Nothing is broken, but a person must act before the run can go on."""


class Pipeline:
    def __init__(self, storage) -> None:
        self.storage = storage

    # ---- plan

    def create(self, plan: dict, gates: dict = None) -> dict:
        """Check and save the plan. It is fixed from now on, including the limits the model must meet."""
        check_keys(plan, {"run_id", "started_by", "dataset", "model"}, {"split", "preprocessing", "training", "evaluation", "baselines", "purpose"}, "run plan")
        run_id = check_name(plan["run_id"], "run_id")
        if not isinstance(plan["started_by"], str) or not plan["started_by"].strip():
            raise PipelineError("invalid_config", "started_by must name the person who starts the run.")
        check_keys(plan["dataset"], {"dataset_id", "version"}, set(), "dataset")
        check_keys(plan["model"], {"model_id", "version"}, set(), "model")
        registry.key(plan["model"]["model_id"], plan["model"]["version"])
        baselines = plan.get("baselines", ["V1", "V2"])
        if not isinstance(baselines, list) or set(baselines) - {"V1", "V2"}:
            raise PipelineError("unknown_baseline", "Baselines are 'V1' and 'V2'.")
        gates = gates or read_json(DEFAULT_GATES)
        comparison.check_gates(gates)
        full = {"run_id": run_id, "started_by": plan["started_by"].strip(), "purpose": plan.get("purpose", ""), "dataset": plan["dataset"], "model": plan["model"],
                "split": splits.config(plan.get("split")), "preprocessing": preprocessing.config(plan.get("preprocessing")),
                "training": training.config(plan.get("training")), "evaluation": evaluation.config(plan.get("evaluation")),
                "baselines": baselines, "gates": gates, "created_at": now()}
        if self.storage.exists(registry.key(**plan["model"])):
            raise PipelineError("already_exists", "This model version is already in the registry.")
        self.storage.put_json(f"runs/{run_id}/plan.json", full)
        state = {"run_id": run_id, "status": "CREATED", "plan_sha256": sha256_data(full), "stages": {s: {"status": "PENDING", "attempts": []} for s in STAGES}}
        self._save(state)
        self._log(run_id, event="run_created")
        return state

    def state(self, run_id: str) -> dict:
        return self.storage.get_json(f"runs/{check_name(run_id, 'run_id')}/state.json")

    def _save(self, state):
        self.storage.set_state(f"runs/{state['run_id']}/state.json", state)

    def _log(self, run_id, **event):
        self.storage.append_event(f"runs/{run_id}/log.jsonl", event)

    # ---- run

    def run(self, run_id: str, retry: bool = False) -> dict:
        """Start or continue a run. A failed stage runs again only with retry=True."""
        with file_lock(str(self.storage.local_path(f"runs/{check_name(run_id, 'run_id')}/run.lock"))):
            state, plan = self.state(run_id), self.storage.get_json(f"runs/{run_id}/plan.json")
            if sha256_data(plan) != state["plan_sha256"]:
                raise PipelineError("plan_changed", "The plan was changed after the run was created. Create a new run.")
            for name in STAGES:  # a stage that still says RUNNING was cut off, because we hold the lock now
                if state["stages"][name]["status"] == "RUNNING":
                    self._finish(state, name, "INTERRUPTED", error="The program stopped before this stage ended.")
            before = production_files()
            for name in STAGES:
                stage = state["stages"][name]
                if stage["status"] == "COMPLETED":
                    self._check_outputs(name, stage)
                    continue
                if name in _BY_PEOPLE:
                    break
                if stage["status"] == "FAILED" and not retry:
                    raise PipelineError("retry_needed", f"The stage '{name}' failed: {stage['attempts'][-1]['error']} Use retry to run it again.")
                if not self._attempt(state, plan, name):
                    break
            else:
                name = None
            if production_files() != before:
                state["status"] = "FAILED"
                self._save(state)
                self._log(run_id, event="production_files_changed")
                raise PipelineError("production_files_changed", "A V1 or V2 file changed during the run. Look at this before anything else.")
            if name == "human_approval" and state["stages"][name]["status"] == "PENDING":
                state["status"] = "APPROVAL_PENDING"
                self._log(run_id, event="approval_pending")
            self._save(state)
            return state

    def _attempt(self, state, plan, name) -> bool:
        stage, run_id = state["stages"][name], state["run_id"]
        number = 1 + (stage["attempts"][-1]["number"] if stage["attempts"] else 0)
        place = f"runs/{run_id}/{STAGES.index(name) + 1:02d}_{name}/attempt_"
        while self.storage.exists(f"{place}{number}"):  # old attempts stay as they are, also one that a crash left without a record
            number += 1
        folder = f"{place}{number}"
        self.storage.local_path(folder).mkdir(parents=True)
        done = {s: state["stages"][s]["attempts"][-1]["result_sha256"] for s in STAGES[:STAGES.index(name)]}
        stage["attempts"].append({"number": number, "folder": folder, "started_at": now(), "ended_at": None, "input_sha256": sha256_data([state["plan_sha256"], done]),
                                  "result_sha256": None, "files": {}, "error": None})
        stage["status"] = state["status"] = "RUNNING"
        self._save(state)
        self._log(run_id, event="stage_started", stage=name, attempt=number)
        try:
            result = getattr(self, f"_{name}")(plan, state, folder)
            stage["attempts"][-1]["result_sha256"] = self.storage.put_json(f"{folder}/result.json", result)
        except Blocked as exc:
            self._finish(state, name, "BLOCKED", error=str(exc), code=exc.code)
            return False
        except KeyboardInterrupt:
            self._finish(state, name, "INTERRUPTED", error="Stopped by a person.")
            raise
        except Exception as exc:
            self.storage.put_text(f"{folder}/error.txt", traceback.format_exc())
            self._finish(state, name, "FAILED", error=f"{type(exc).__name__}: {exc}", code=getattr(exc, "code", "unexpected_error"))
            return False
        root = self.storage.local_path(folder)
        stage["attempts"][-1]["files"] = {p.relative_to(root).as_posix(): sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()}
        self._finish(state, name, "COMPLETED")
        return True

    def _finish(self, state, name, status, error=None, code=None):
        attempt = state["stages"][name]["attempts"][-1]
        attempt.update(ended_at=now(), error=error)
        if code:
            attempt["code"] = code
        state["stages"][name]["status"] = status
        state["status"] = "RUNNING" if status == "COMPLETED" else status
        self._save(state)
        self._log(state["run_id"], event="stage_ended", stage=name, attempt=attempt["number"], status=status, error=error)

    def _check_outputs(self, name, stage):
        attempt = stage["attempts"][-1]
        for file, digest in attempt["files"].items():
            path = self.storage.local_path(f"{attempt['folder']}/{file}")
            if not path.is_file() or sha256_file(path) != digest:
                raise PipelineError("artifact_changed", f"The result '{file}' of the finished stage '{name}' is missing or changed.")

    def result(self, state, name) -> dict:
        return self.storage.get_json(f"{self._folder(state, name)}/result.json")

    def _folder(self, state, name) -> str:
        return state["stages"][name]["attempts"][-1]["folder"]

    def _path(self, state, name, file):
        return self.storage.local_path(f"{self._folder(state, name)}/{file}")

    # ---- stages 1 to 5: data

    def _dataset_registration(self, plan, state, folder):
        record, _ = datasets.load(self.storage, **plan["dataset"])
        return {k: record[k] for k in ("dataset_id", "version", "name", "crop", "content_sha256", "image_count", "submitted_by", "created_at")}

    def _dataset_validation(self, plan, state, folder):
        d, status = plan["dataset"], datasets.status(self.storage, plan["dataset"]["dataset_id"], plan["dataset"]["version"])
        if status["status"] in ("REGISTERED", "VALIDATING"):
            validation.validate(self.storage, **d)
            status = datasets.status(self.storage, **d)
        report, _ = validation.latest(self.storage, **d)
        if status["status"] == "REJECTED":
            raise PipelineError("dataset_rejected", f"The dataset is rejected: {[f['code'] for f in report['findings'] if f['severity'] == 'error']}")
        if status["status"] == "REQUIRES_REVIEW":
            raise Blocked("dataset_review_needed", f"A person must decide on: {[f['code'] for f in report['findings'] if f['severity'] == 'review']}")
        return {"status": status["status"], "review": status.get("review"), "report": status["report"],
                **{k: report[k] for k in ("listed_files", "readable_images", "usable_images", "excluded_images", "class_counts")}}

    def _quality_analysis(self, plan, state, folder):
        report, _ = validation.latest(self.storage, **plan["dataset"])
        return {**{k: report[k] for k in ("sizes", "formats", "findings", "not_checked")}, "note": "Warnings are rules of thumb. No photo was removed because of them."}

    def _provenance_check(self, plan, state, folder):
        record, _ = datasets.load(self.storage, **plan["dataset"])
        return {"commercial_use": "NOT_APPROVED", "sources": [{k: s[k] for k in ("source_id", "origin", "collection", "licence_statements", "licence_status", "synthetic")}
                                                               for s in record["sources"]]}

    def _split(self, plan):
        return splits.load(self.storage, plan["dataset"]["dataset_id"], plan["dataset"]["version"], plan["split"]["split_version"])

    def _leakage_check(self, plan, state, folder):
        d = plan["dataset"]
        manifest = splits.freeze(self.storage, d["dataset_id"], d["version"], plan["split"])
        split = self._split(plan)
        return {**manifest, "test_already_used_by_runs": split.test_use()}

    # ---- stages 6 to 11: model

    def _preprocessing(self, plan, state, folder):
        """Check that every photo is still the registered one, and fix the classes and the photo preparation."""
        split = self._split(plan)
        changed = datasets.verify_files(self.storage, **plan["dataset"], wanted=split.file_ids)
        if changed:
            raise PipelineError("photos_changed", f"{len(changed)} photos changed since registration, for example {changed[:3]}")
        mapping = class_mapping(self.result(state, "dataset_registration")["crop"])
        return {"photo_preparation": preprocessing.describe(plan["preprocessing"], plan["training"]["augmentation"]), "class_mapping": mapping,
                "classes_in_dataset": split.classes, "photos_checked": len(split.file_ids)}

    def _training(self, plan, state, folder):
        split = self._split(plan)
        earlier = [self.storage.local_path(f"{a['folder']}/last.pt") for a in state["stages"]["training"]["attempts"][:-1]]
        old = next((p for p in reversed(earlier) if p.is_file()), None)
        mapping = self.result(state, "preprocessing")["class_mapping"]
        if split.classes != mapping["class_names"]:
            raise PipelineError("classes_incomplete", "Training needs photos for every class of the project's list: "
                                                      f"missing {sorted(set(mapping['class_names']) - set(split.classes))}")
        out = training.train(plan["training"], plan["preprocessing"], split.learning(), split.roots, mapping["class_names"], mapping["crop"],
                             self.storage.local_path(folder), continue_from=old,
                             on_epoch=lambda e: self._log(plan["run_id"], event="epoch", **e))
        return {**out, "code": code_version(), "config": plan["training"]}

    def _evaluation(self, plan, state, folder):
        """The raw model on the test photos. Results for the tuning photos are saved for the next stage."""
        split, cfg = self._split(plan), plan["evaluation"]
        device = training.pick_device(plan["training"]["device"])
        model, classes, _ = evaluation.load_model(self._path(state, "training", "best.pt"), device)
        rows = {"val": split.learning()["val"], "test": split.test(plan["run_id"], "evaluation")}
        for part, r in rows.items():
            np.savez(self.storage.local_path(f"{folder}/{part}.npz"), y=[classes.index(x["class_name"]) for x in r],
                     logits=evaluation.logits_for(model, r, split.roots, classes, plan["preprocessing"], plan["training"]["batch_size"], device))
        saved = np.load(self.storage.local_path(f"{folder}/test.npz"))
        return {"part": "test", "split_version": plan["split"]["split_version"], "split_csv_sha256": split.manifest["split_csv_sha256"],
                "test_used_by_runs": split.test_use(), **evaluation.classification(saved["logits"], saved["y"], classes, cfg, [r["group_id"] for r in rows["test"]]),
                "cost": evaluation.cost(model, plan["preprocessing"], self._path(state, "training", "best.pt"))}

    def _saved(self, state, part):
        data = np.load(self._path(state, "evaluation", f"{part}.npz"))
        return data["logits"], data["y"]

    def _calibration(self, plan, state, folder):
        cfg = plan["evaluation"]
        temperature = evaluation.fit_temperature(*self._saved(state, "val"))
        test = self._saved(state, "test")
        return {"method": "temperature scaling", "fitted_on": "val", "temperature": temperature,
                "val_after": evaluation.confidence_measures(*self._saved(state, "val"), temperature, cfg),
                "test_before": evaluation.confidence_measures(*test, 1.0, cfg), "test_after": evaluation.confidence_measures(*test, temperature, cfg),
                "note": "A good fit here does not show that the confidence is right for field photos."}

    def _error_analysis(self, plan, state, folder):
        split, cfg = self._split(plan), plan["evaluation"]
        record, _ = datasets.load(self.storage, **plan["dataset"])
        classes, temperature = self.result(state, "preprocessing")["class_mapping"]["class_names"], self.result(state, "calibration")["temperature"]
        logits, y = self._saved(state, "test")
        allowed = {s["source_id"] for s in record["sources"] if s["image_references_permitted"]}
        out = evaluation.errors(split.test(plan["run_id"], "error_analysis"), logits, y, classes, temperature, cfg, allowed)
        extra = {}
        model, *_ = evaluation.load_model(self._path(state, "training", "best.pt"))
        for s in cfg["extra_sets"]:
            root = ROOT / s["folder"]
            files = [root / p for p, problem in datasets.walk(root, datasets.DEFAULT_LIMITS) if not problem]
            photos = [p for p in files if validation.inspect_image((str(p), sha256_file(p), datasets.DEFAULT_LIMITS["max_pixels"]))["usable"]]
            extra[s["kind"]] = {**evaluation.extra_set(model, s["name"], s["kind"], photos, plan["preprocessing"], temperature, cfg["confidence_threshold"]),
                                "unreadable_files": len(files) - len(photos)}
        out["extra_sets"] = {k: extra.get(k, "NOT_MEASURED") for k in ("other_or_unknown_plants", "poor_photos")}
        return out

    def _baseline_comparison(self, plan, state, folder):
        split = self._split(plan)
        rows = split.test(plan["run_id"], "baseline_comparison")
        mapping, measured, calibrated = self.result(state, "preprocessing")["class_mapping"], self.result(state, "evaluation"), self.result(state, "calibration")
        candidate = {"class_names": mapping["class_names"], "logits": self._saved(state, "test")[0], "temperature": calibrated["temperature"], "cost": measured["cost"]}
        found = {b: comparison.compare(b, mapping["crop"], candidate, rows, split.roots, plan["evaluation"]) for b in plan["baselines"]}
        gates = comparison.evaluate_gates(comparison.check_gates(plan["gates"]), {
            "test": measured, "calibration": calibrated["test_after"], "baselines": found, "cost": measured["cost"], "extra": self.result(state, "error_analysis")["extra_sets"]})
        self.storage.put_json(f"{folder}/gates.json", {"gates": gates})
        return {"baselines": found, "gates": {g["id"]: g["status"] for g in gates}, "decision": "none: people decide"}

    # ---- stages 12 and 13: model file and list

    def _artifact_creation(self, plan, state, folder):
        mapping, temperature = self.result(state, "preprocessing")["class_mapping"], self.result(state, "calibration")["temperature"]
        place = f"{folder}/model"
        digest = self.storage.put_file(f"{place}/model.pt", self._path(state, "training", "best.pt"))
        if digest != self.result(state, "training")["checkpoint_sha256"]:
            raise PipelineError("artifact_changed", "The checkpoint changed after training.")
        try:
            service = handoff.service_config(mapping["crop"], plan["training"]["architecture"], mapping["class_names"], temperature,
                                             plan["evaluation"]["confidence_threshold"], plan["preprocessing"])
            self.storage.put_json(f"{place}/config.json", service)
            fits = handoff.service_compatibility(self.storage.local_path(f"{place}/model.pt"), self.storage.local_path(f"{place}/config.json"), plan["preprocessing"])
        except PipelineError as exc:
            service, fits = None, {"compatible": False, "reasons": [str(exc)], "checked_with": "settings"}
        return {"checkpoint": f"{place}/model.pt", "checkpoint_sha256": digest, "service_config": service, "service_compatibility": fits}

    def _registry_registration(self, plan, state, folder):
        made, trained, data = self.result(state, "artifact_creation"), self.result(state, "training"), self.result(state, "dataset_registration")
        sources = self.result(state, "provenance_check")["sources"]
        reports = {"evaluation": "evaluation", "calibration": "calibration", "error_analysis": "error_analysis", "comparison": "baseline_comparison"}
        entry = registry.register(self.storage, **plan["model"], checkpoint=made["checkpoint"], reports={
            **{k: f"{self._folder(state, s)}/result.json" for k, s in reports.items()}, "gates": f"{self._folder(state, 'baseline_comparison')}/gates.json"},
            facts={"crop": data["crop"], "architecture": plan["training"]["architecture"], "run_id": plan["run_id"], "started_by": plan["started_by"],
                   "dataset": {**{k: data[k] for k in ("dataset_id", "version", "content_sha256")}, "split_version": plan["split"]["split_version"]},
                   "licence_status": {s["source_id"]: s["licence_status"] for s in sources}, "trained_on_synthetic_photos": any(s["synthetic"] is True for s in sources),
                   "class_mapping": self.result(state, "preprocessing")["class_mapping"], "preprocessing": plan["preprocessing"],
                   "service_config": made["service_config"], "service_compatibility": made["service_compatibility"],
                   "weights_sha256": trained["weights_sha256"], "starting_weights": trained["starting_weights"], "code": trained["code"]})
        return {**plan["model"], "record_sha256": entry["record_sha256"], "state": registry.state(self.storage, **plan["model"]), "deployed": False}

    # ---- stages 14 and 15: only after a person acted

    def _by_person(self, run_id, name, new_status, action):
        with file_lock(str(self.storage.local_path(f"runs/{check_name(run_id, 'run_id')}/run.lock"))):
            state = self.state(run_id)
            if any(state["stages"][s]["status"] != "COMPLETED" for s in STAGES[:STAGES.index(name)]) or state["stages"][name]["status"] == "COMPLETED":
                raise PipelineError("wrong_order", f"The run is not ready for '{name}'.")
            started, out = now(), action()
            folder = f"runs/{run_id}/{STAGES.index(name) + 1:02d}_{name}/attempt_1"
            digest = self.storage.put_json(f"{folder}/result.json", out)
            state["stages"][name] = {"status": "COMPLETED", "attempts": [{"number": 1, "folder": folder, "started_at": started, "ended_at": now(), "result_sha256": digest,
                                                                          "files": {"result.json": digest}, "error": None}]}
            state["status"] = new_status(out)
            self._save(state)
            self._log(run_id, event="stage_ended", stage=name, status="COMPLETED", by=out.get("by") or out.get("prepared_by"))
            return out

    def _same_model(self, run_id, model_id, version):
        if self.storage.get_json(f"runs/{run_id}/plan.json")["model"] != {"model_id": model_id, "version": version}:
            raise PipelineError("wrong_model", "This model does not belong to the run.")

    def decide(self, run_id: str, form: dict, confirmation: str) -> dict:
        self._same_model(run_id, form.get("model_id"), form.get("version"))
        return self._by_person(run_id, "human_approval", lambda out: out["state"], lambda: registry.decide(self.storage, form, confirmation))

    def hand_over(self, run_id: str, person_id: str) -> dict:
        model = self.storage.get_json(f"runs/{check_name(run_id, 'run_id')}/plan.json")["model"]
        return self._by_person(run_id, "deployment_handoff", lambda out: "HANDOFF_READY", lambda: handoff.create(self.storage, **model, person_id=person_id))


def pretty(data) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)
