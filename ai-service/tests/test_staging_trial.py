"""The internal staging trial (ml/evaluation/staging_trial.py) stays apart from the service farmers use.

Untrained model bundles are used unless a test needs the trained models, so failures can be caused safely.
"""

import csv
import hashlib
import inspect
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
import synthetic

from app.core.config import Settings
from app.main import app

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(os.path.join(_REPO, "ml", "evaluation"))

import staging_trial as trial  # noqa: E402

PHOTO = synthetic.png(synthetic.textured_image())


@pytest.fixture
def make(v1_bundle, v2_bundle):
    """Build an evaluator on private untrained bundles."""
    def _make(version):
        return trial.StagingEvaluator(
            version, models_dir=str(v1_bundle[0]), registry_path=str(v1_bundle[1]), artifacts_dir=v2_bundle)
    return _make


def _hashes(*folders):
    out = {}
    for folder in folders:
        for root, _, names in os.walk(folder):
            for name in names:
                path = os.path.join(root, name)
                with open(path, "rb") as f:
                    out[path] = hashlib.sha256(f.read()).hexdigest()
    return out


@pytest.mark.parametrize("version, model", [("v1", "cotton_efficientnet_b0@1.0.0"), ("v2", "cotton_e3a")])
def test_the_chosen_version_is_used_and_recorded(make, version, model):
    evaluator = make(version)
    result = evaluator.predict(PHOTO, "cotton")
    assert result["version"] == evaluator.describe()["version"] == version
    assert model in result["model"] and result["run_id"] == evaluator.run_id
    assert type(evaluator.manager).__name__ == {"v1": "ModelManager", "v2": "ReliabilityManager"}[version]
    assert ("ood_score" in result) == (version == "v2")


def test_a_version_must_be_chosen(capsys):
    assert inspect.signature(trial.StagingEvaluator).parameters["version"].default is inspect.Parameter.empty
    with pytest.raises(SystemExit):
        trial.main([])
    assert "--version" in capsys.readouterr().err


@pytest.mark.parametrize("version", ["v3", "V2", "", None, "default", "latest", "../v2"])
def test_unknown_versions_are_refused(make, version):
    with pytest.raises(trial.StagingError, match="Unknown model version"):
        make(version)


@pytest.mark.parametrize("version, damaged, other", [("v1", "models", "v2"), ("v2", "artifacts", "v1")])
@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_missing_or_changed_models_stop_the_run_without_fallback(make, v1_bundle, v2_bundle, version, damaged, other, damage):
    path = {"models": os.path.join(v1_bundle[0], "groundnut_efficientnet_b0_best.pt"),
            "artifacts": os.path.join(v2_bundle, "checkpoints", "groundnut_efficientnet_b0_e4_best.pt")}[damaged]
    if damage == "missing":
        os.remove(path)
    else:
        with open(path, "ab") as f:
            f.write(b"x")
    with pytest.raises(trial.StagingError, match=f"{version.upper()} cannot be evaluated"):
        make(version)
    # The other version still works, so a silent fallback would have been possible.
    assert make(other).predict(PHOTO, "groundnut")["version"] == other


@pytest.mark.parametrize("version", trial.VERSIONS)
def test_a_run_changes_no_registry_configuration_or_weight(make, v1_bundle, v2_bundle, tmp_path, version):
    folders = (v1_bundle[0], v2_bundle, os.path.dirname(v1_bundle[1]))
    before = _hashes(*folders)
    evaluator = make(version)
    weights = _state(evaluator)
    results = [evaluator.predict(PHOTO, crop) for crop in trial.CROPS]
    target = trial.save(evaluator, results, {}, str(tmp_path / "runs"))
    after = {p: h for p, h in _hashes(*folders).items() if not p.startswith(target)}
    assert after == before and _state(evaluator) == weights


def _state(evaluator):
    m = evaluator.manager
    models = [p.model for p in m.predictors.values()] if evaluator.version == "v1" else [m.gate_model, *m.disease_models.values()]
    return [hashlib.sha256(t.numpy().tobytes()).hexdigest() for model in models for t in model.state_dict().values()]


def test_a_model_file_that_changes_during_a_run_makes_the_run_invalid(make, v2_bundle, tmp_path):
    evaluator = make("v2")
    with open(os.path.join(v2_bundle, "configs", "groundnut_e4_config.json"), "a") as f:
        f.write(" ")
    with pytest.raises(trial.StagingError, match="changed during the run: groundnut_e4_config.json"):
        trial.save(evaluator, [], {}, str(tmp_path / "runs"))
    assert not (tmp_path / "runs").exists()


def test_results_are_kept_apart_and_say_which_version_made_them(make, v2_bundle, tmp_path):
    folders, ids = [], set()
    for version in ("v1", "v2", "v2"):
        evaluator = make(version)
        folders.append(trial.save(evaluator, [evaluator.predict(PHOTO, "cotton")], {}, str(tmp_path / "runs")))
        ids.add(evaluator.run_id)
        run = synthetic.read_json(os.path.join(folders[-1], "run.json"))
        with open(os.path.join(folders[-1], "predictions.csv"), encoding="utf-8") as f:
            row = next(csv.DictReader(f))
        assert run["version"] == row["version"] == version and run["run_id"] == row["run_id"] == evaluator.run_id
        assert run["models"]["cotton"]["preprocessing"] and run["files_sha256"]
    assert len(ids) == len(set(folders)) == 3
    with pytest.raises(FileExistsError):  # a finished run is never overwritten
        trial.save(evaluator, [], {}, str(tmp_path / "runs"))
    for folder in (v2_bundle, os.path.join(_REPO, "ai-service")):
        with pytest.raises(trial.StagingError, match="may not be written"):
            trial.save(evaluator, [], {}, folder)


def test_run_ids_are_unique():
    assert len({trial.new_run_id("v2") for _ in range(2000)}) == 2000


def test_v2_stays_off_and_the_service_still_answers_with_v1(make, v1_client, monkeypatch):
    monkeypatch.delenv("ENABLE_V2_RELIABILITY_PIPELINE", raising=False)
    upload = {"file": ("x.png", PHOTO, "image/png")}
    volatile = {"prediction_id", "inference_time_ms"}
    before = {k: v for k, v in v1_client.post("/predict/cotton", files=upload).json().items() if k not in volatile}
    make("v2").predict(PHOTO, "cotton")
    response = v1_client.post("/predict/cotton", files=upload).json()

    assert {k: v for k, v in response.items() if k not in volatile} == before
    assert (response["model_name"], response["model_version"]) == ("cotton_efficientnet_b0", "1.0.0")
    assert not re.search(r"staging|run_id|hidden_|e3a|v2", str({k: v for k, v in response.items() if k not in volatile}))
    assert Settings().enable_v2_reliability_pipeline is False and app.state.reliability_manager is None
    assert v1_client.post("/v2/predict/cotton", files=upload).json()["error_code"] == "V2_DISABLED"


def test_the_service_has_no_staging_code_or_address():
    assert not [r.path for r in app.routes if "stag" in getattr(r, "path", "") or "trial" in getattr(r, "path", "")]
    for root, _, names in os.walk(os.path.join(_REPO, "ai-service", "app")):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                assert "staging_trial" not in f.read(), name


def test_settings_cannot_redirect_a_run_to_other_models(monkeypatch):
    """The trial must not follow service settings, or a changed environment could swap the tested model."""
    for name in ("AI_MODELS_DIR", "AI_MODEL_REGISTRY_PATH", "RELIABILITY_ARTIFACTS_DIR"):
        monkeypatch.setenv(name, "elsewhere")
    defaults = {k: p.default for k, p in inspect.signature(trial.StagingEvaluator).parameters.items()}
    for key, parts in (("models_dir", ("ml", "models")), ("registry_path", ("ai-service", "model_registry.json")),
                       ("artifacts_dir", ("ml", "experiments", "e5b2", "inference_artifacts"))):
        # Not samefile: a fresh checkout has no model folder.
        assert os.path.normcase(os.path.realpath(defaults[key])) == os.path.normcase(os.path.realpath(os.path.join(_REPO, *parts)))


@pytest.mark.trained_weights
@pytest.mark.parametrize("version", trial.VERSIONS)
def test_runs_at_the_same_time_give_the_same_answers(leaf_bytes, version):
    evaluator = trial.StagingEvaluator(version)
    jobs = [(photo, crop) for photo in leaf_bytes.values() for crop in trial.CROPS]

    def answer(job):
        return {k: v for k, v in evaluator.predict(*job).items() if not k.endswith("_ms")}

    weights, alone = _state(evaluator), [answer(job) for job in jobs]
    with ThreadPoolExecutor(6) as pool:
        together = list(pool.map(answer, jobs * 4))
    assert together == alone * 4 and _state(evaluator) == weights


@pytest.mark.trained_weights
def test_a_trial_result_equals_the_answer_of_the_service(trained_client, leaf_bytes):
    evaluators = {v: trial.StagingEvaluator(v) for v in trial.VERSIONS}
    for name, photo in leaf_bytes.items():
        for crop in trial.CROPS:
            v1 = trained_client.post(f"/predict/{crop}", files={"file": ("x.jpg", photo, "image/jpeg")}).json()
            v2 = trained_client.post(f"/v2/predict/{crop}", files={"file": ("x.jpg", photo, "image/jpeg")}).json()
            mine = {v: e.predict(photo, crop) for v, e in evaluators.items()}
            assert (mine["v1"]["label"], mine["v1"]["confidence"], mine["v1"]["status"]) == (
                v1["predicted_class"], v1["confidence"], v1["prediction_status"]), (name, crop)
            assert (mine["v2"]["stage"], mine["v2"]["status"], mine["v2"].get("label")) == (
                v2["gate_status"], v2["prediction_status"], (v2["disease_prediction"] or {}).get("predicted_class")), (name, crop)
            if v2["ood_metrics"]:
                assert mine["v2"]["ood_score"] == pytest.approx(v2["ood_metrics"]["combined_score"], abs=2e-3)
