"""Shared fixtures. See README.md section "Testing" for the two test tiers."""

import os
import shutil
import sys

import pytest
from fastapi.testclient import TestClient

_TESTS = os.path.dirname(os.path.abspath(__file__))
_AI_SERVICE_ROOT = os.path.dirname(_TESTS)
for _path in (os.path.dirname(_AI_SERVICE_ROOT), _AI_SERVICE_ROOT, _TESTS):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import pytest_storage
import synthetic
from app.core.config import Settings, settings
from app.core.metrics import metrics
from app.main import app
from app.services.crop_identity_shadow import CropIdentityCheck, CropIdentityShadow
from app.services.model_manager import ModelManager
from app.services.quality import load_quality_config
from app.services.reliability_manager import ReliabilityManager

_DEFAULTS = Settings()
_GATE = "crop_gate_e5b2_calibrated_v2_config.json"


def _missing_trained_weights() -> list:
    registry = synthetic.read_json(_DEFAULTS.model_registry_path)["models"].values()
    paths = [os.path.join(_DEFAULTS.models_dir, e[k]) for e in registry for k in ("checkpoint", "config")]
    for name in (_GATE, "cotton_e3a_config.json", "groundnut_e4_config.json"):
        cfg = synthetic.read_json(os.path.join(_DEFAULTS.reliability_artifacts_dir, "configs", name))
        paths.append(os.path.join(_DEFAULTS.reliability_artifacts_dir, *cfg["checkpoint_relpath"].split("\\")))
    return [os.path.basename(p) for p in paths if not os.path.isfile(p)]


def pytest_configure(config):
    pytest_storage.use("pytest-ai-service")
    config.addinivalue_line("markers", "trained_weights: needs the gitignored trained checkpoints")


def pytest_collection_modifyitems(items):
    missing = _missing_trained_weights()
    # Set AI_REQUIRE_TRAINED_WEIGHTS=1 before a release so missing weights fail instead of skip.
    if not missing or os.getenv("AI_REQUIRE_TRAINED_WEIGHTS") == "1":
        return
    skip = pytest.mark.skip(reason=f"BLOCKED: trained weights not in this checkout: {', '.join(missing)}")
    for item in items:
        if "trained_weights" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _isolated_app_state():
    """Every test starts without managers or counters left over from the previous one."""
    metrics.reset()
    yield
    for name in ("model_manager", "reliability_manager", "quality_config", "knowledge_base", "analysis_models", "advisory_service",
                 "crop_identity_shadow"):
        if hasattr(app.state, name):
            if name == "crop_identity_shadow" and app.state.crop_identity_shadow is not None:
                app.state.crop_identity_shadow.close()
            delattr(app.state, name)


@pytest.fixture(scope="session")
def _v1_template(tmp_path_factory):
    return synthetic.build_v1_bundle(str(tmp_path_factory.mktemp("v1")), _DEFAULTS.model_registry_path)


@pytest.fixture(scope="session")
def _v2_template(tmp_path_factory):
    return synthetic.build_v2_bundle(str(tmp_path_factory.mktemp("v2")), _DEFAULTS.reliability_artifacts_dir)


@pytest.fixture
def v1_bundle(_v1_template, tmp_path):
    """Private (models_dir, registry_path) copy that a test may damage."""
    models_dir, registry = _v1_template
    return (
        shutil.copytree(models_dir, tmp_path / "v1_models"),
        shutil.copy2(registry, tmp_path / "registry.json"),
    )


@pytest.fixture
def v2_bundle(_v2_template, tmp_path):
    """Private artifacts directory copy that a test may damage."""
    return str(shutil.copytree(_v2_template, tmp_path / "v2_artifacts"))


@pytest.fixture
def synthetic_settings(monkeypatch, v1_bundle, v2_bundle):
    """Point the service at private untrained bundles, V2 disabled. For startup and damage tests."""
    monkeypatch.setattr(settings, "device", "cpu")
    monkeypatch.setattr(settings, "models_dir", str(v1_bundle[0]))
    monkeypatch.setattr(settings, "model_registry_path", str(v1_bundle[1]))
    monkeypatch.setattr(settings, "reliability_artifacts_dir", v2_bundle)
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", False)
    return settings


@pytest.fixture(scope="session")
def _shared_managers(_v1_template, _v2_template):
    v1 = ModelManager("cpu", *map(str, _v1_template))
    v2 = ReliabilityManager(_v2_template, _DEFAULTS.reliability_gate_config_relpath, "cpu")
    v1.load_all()
    v2.load_all()
    assert not v1.errors and v2.ready
    return v1, v2, load_quality_config(_v2_template)


@pytest.fixture(scope="session")
def shadow_check(_v2_template):
    return CropIdentityCheck(_v2_template, _DEFAULTS.reliability_gate_config_relpath)


@pytest.fixture
def v1_client(_shared_managers, monkeypatch, shadow_check):
    """Service with already-loaded untrained models, reset to known outputs. V2 disabled.

    Run the suite with ENABLE_CROP_IDENTITY_SHADOW=true to repeat every test with the crop identity shadow on.
    """
    v1, v2, quality = _shared_managers
    for predictor in v1.predictors.values():
        synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0))
    app.state.model_manager, app.state.reliability_manager, app.state.quality_config = v1, None, quality
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", False)
    if settings.enable_crop_identity_shadow:
        app.state.crop_identity_shadow = CropIdentityShadow(shadow_check)
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def v2_client(v1_client, _shared_managers, monkeypatch):
    """v1_client with V2 enabled: the gate answers cotton_leaf and OOD accepts."""
    v2 = _shared_managers[1]
    gate_names = v2.gate_cfg["class_names"]
    synthetic.set_logits(
        v2.gate_model, synthetic.one_hot_logits(len(gate_names), gate_names.index("cotton_leaf"), 10.0)
    )
    for model in v2.disease_models.values():
        synthetic.set_logits(model, synthetic.one_hot_logits(model.classifier[-1].out_features, 0))
    app.state.reliability_manager = v2
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
    return v1_client


@pytest.fixture
def trained_client(monkeypatch):
    """Real trained V1 and V2 weights on CPU."""
    monkeypatch.setattr(settings, "device", "cpu")
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@pytest.fixture(scope="session")
def leaf_bytes():
    """Committed CC BY 4.0 leaf photos (see tests/fixtures/README.md)."""
    def _read(name: str) -> bytes:
        with open(os.path.join(_TESTS, "fixtures", f"{name}_leaf.jpg"), "rb") as f:
            return f.read()

    return {name: _read(name) for name in ("cotton", "groundnut", "other_crop")}
