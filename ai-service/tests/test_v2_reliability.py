"""V2 reliability pipeline: every gate outcome, failure handling and lifecycle.

Tests marked trained_weights use the real checkpoints; the rest run from a clean checkout.
"""

import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
import synthetic
import torch
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter

from app.core.config import Settings, settings
from app.main import app
from app.services.quality import compute_224_quality_metrics_numpy


def _post(client, crop, data, name="leaf.jpg"):
    return client.post(f"/v2/predict/{crop}", files={"file": (name, data, "image/jpeg")})


def _assert_rejected(response, gate_status, expert_review):
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["gate_status"] == gate_status
    assert body["disease_prediction"] is None
    assert body["requires_expert_review"] is expert_review
    assert body["rejection_reason"]
    return body


def _set_gate(rm, class_name, value=10.0):
    names = rm.gate_cfg["class_names"]
    synthetic.set_logits(rm.gate_model, synthetic.one_hot_logits(len(names), names.index(class_name), value))


@pytest.fixture
def leaf():
    return synthetic.png(synthetic.textured_image())


# --- Flag and startup behaviour ---


def test_v2_disabled_by_default_and_v1_unaffected(v1_client, leaf, monkeypatch):
    monkeypatch.delenv("ENABLE_V2_RELIABILITY_PIPELINE", raising=False)
    assert Settings().enable_v2_reliability_pipeline is False

    health = v1_client.get("/v2/health")
    assert health.status_code == 200
    assert health.json()["enabled"] is False
    assert health.json()["ready"] is False

    rejected = _post(v1_client, "cotton", leaf)
    assert rejected.status_code == 404
    assert rejected.json()["error_code"] == "V2_DISABLED"
    assert v1_client.post("/predict/cotton", files={"file": ("l.png", leaf, "image/png")}).status_code == 200


def test_v2_corrupted_checkpoint_fails_closed_while_v1_keeps_working(synthetic_settings, leaf, monkeypatch):
    checkpoint = os.path.join(
        settings.reliability_artifacts_dir, "checkpoints", "mobilenet_v3_small_gate_weighted_best.pt"
    )
    with open(checkpoint, "wb") as f:
        f.write(b"corrupted_ckpt")
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)

    with TestClient(app) as client:
        assert client.get("/v2/health").json()["enabled"] is True
        assert client.get("/v2/health").json()["ready"] is False
        response = _post(client, "cotton", leaf)
        assert response.status_code == 503
        assert response.json()["error_code"] == "MODEL_UNAVAILABLE"
        assert client.post("/predict/cotton", files={"file": ("l.png", leaf, "image/png")}).status_code == 200


# --- Pipeline outcomes, untrained weights with controlled logits ---


@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_accepted_leaf_returns_full_prediction(v2_client, leaf, crop):
    _set_gate(app.state.reliability_manager, f"{crop}_leaf")
    body = _post(v2_client, crop, leaf).json()
    assert body["success"] is True
    assert body["gate_status"] == "ACCEPTED"
    assert body["detected_crop"] == f"{crop}_leaf"
    assert body["ood_metrics"]["rejected"] is False
    prediction = body["disease_prediction"]
    assert len(prediction["top_3"]) == 3
    assert prediction["predicted_class"] == prediction["top_3"][0]["class"]
    assert body["model_versions"]["disease"] == {"cotton": "cotton_e3a", "groundnut": "groundnut_e4"}[crop]


@pytest.mark.parametrize(
    "gate_class, endpoint, status, review",
    [
        ("other_crop_leaf", "cotton", "REJECTED_UNSUPPORTED_CROP", True),
        ("cotton_leaf", "groundnut", "REJECTED_UNSUPPORTED_CROP", True),
        ("groundnut_leaf", "cotton", "REJECTED_UNSUPPORTED_CROP", True),
        ("non_plant", "cotton", "REJECTED_NON_PLANT", False),
        ("non_plant", "groundnut", "REJECTED_NON_PLANT", False),
    ],
)
def test_gate_rejections(v2_client, leaf, gate_class, endpoint, status, review):
    _set_gate(app.state.reliability_manager, gate_class)
    body = _assert_rejected(_post(v2_client, endpoint, leaf), status, review)
    assert body["detected_crop"] == gate_class


def test_ambiguous_gate_is_uncertain_not_unknown_disease(v2_client, leaf):
    rm = app.state.reliability_manager
    synthetic.set_logits(rm.gate_model, [0.2, 0.0, 0.0, 0.0])
    body = _assert_rejected(_post(v2_client, "cotton", leaf), "REJECTED_LOW_GATE_MARGIN", True)
    assert body["detected_crop"] == "uncertain"
    assert body["gate_margin"] < rm.tau_margin


def test_out_of_distribution_is_rejected(v2_client, leaf, monkeypatch):
    far_away = {"means": np.full((10, 1280), 100.0), "precision": np.eye(1280)}
    monkeypatch.setitem(app.state.reliability_manager.ood_arrays, "cotton", far_away)
    body = _assert_rejected(_post(v2_client, "cotton", leaf), "REJECTED_OOD", True)
    assert body["ood_metrics"]["combined_score"] > body["ood_metrics"]["threshold"]


@pytest.mark.parametrize(
    "image",
    [
        pytest.param(synthetic.textured_image().filter(ImageFilter.GaussianBlur(8)), id="blurry"),
        pytest.param(synthetic.solid_image((5, 5, 5)), id="dark"),
        pytest.param(synthetic.solid_image((250, 250, 250)), id="overexposed"),
    ],
)
@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_poor_quality_is_rejected_before_any_model_runs(v2_client, monkeypatch, image, crop):
    def _must_not_run(*_args):
        raise AssertionError("crop gate ran on an image that failed the quality gate")

    monkeypatch.setattr(app.state.reliability_manager, "_gate_probs", _must_not_run)
    body = _assert_rejected(_post(v2_client, crop, synthetic.png(image)), "REJECTED_QUALITY", False)
    assert body["quality_flags"]["passed"] is False


@pytest.mark.parametrize("stage", ["_gate_probs", "_disease_and_ood_forward"])
def test_stage_failure_never_fabricates_a_label(v2_client, leaf, monkeypatch, caplog, stage):
    def _boom(*_args):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(app.state.reliability_manager, stage, _boom)
    response = _post(v2_client, "cotton", leaf)
    _assert_rejected(response, "INTERNAL_ERROR", True)
    assert "secret internal detail" not in response.text
    assert "v2_stage_failed" in caplog.text


def test_non_finite_model_output_is_an_internal_error(v2_client, leaf):
    synthetic.set_logits(app.state.reliability_manager.disease_models["cotton"], [float("nan")] * 10)
    _assert_rejected(_post(v2_client, "cotton", leaf), "INTERNAL_ERROR", True)


def test_shared_resize_does_not_change_model_inputs(v2_client):
    rm = app.state.reliability_manager
    photo = synthetic.textured_image((1500, 1100))
    small = rm._shared_resize(photo)
    assert min(small.size) == 256
    assert compute_224_quality_metrics_numpy(small) == compute_224_quality_metrics_numpy(photo)
    for transform in (rm.gate_tf, *rm.disease_tfs.values()):
        assert torch.equal(transform(small), transform(photo))


def test_invalid_uploads_and_unknown_crop(v2_client, leaf):
    assert _post(v2_client, "cotton", b"not_img").status_code == 400
    assert _post(v2_client, "cotton", synthetic.encode(synthetic.textured_image(), "BMP")).status_code == 415
    assert _post(v2_client, "cotton", b"0" * (settings.max_upload_bytes + 1)).status_code == 413
    unknown = _post(v2_client, "tomato", leaf)
    assert unknown.status_code == 404
    assert unknown.json()["error_code"] == "UNSUPPORTED_CROP"


def test_shutdown_clears_pipeline(synthetic_settings, monkeypatch):
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
    with TestClient(app) as client:
        assert client.get("/v2/health").json()["ready"] is True
        rm = app.state.reliability_manager
    assert app.state.reliability_manager is None
    assert rm.ready is False and rm.gate_model is None and not rm.disease_models


# --- Real trained weights ---


@pytest.mark.trained_weights
def test_v2_full_pipeline_scenarios_and_lifecycle(trained_client, leaf_bytes):
    client = trained_client
    rm = app.state.reliability_manager
    assert rm.ready is True

    for crop, disease in (("cotton", "fusarium_wilt"), ("groundnut", "rust")):
        body = _post(client, crop, leaf_bytes[crop]).json()
        assert body["gate_status"] == "ACCEPTED"
        assert body["detected_crop"] == f"{crop}_leaf"
        assert body["disease_prediction"]["predicted_class"] == disease
        assert len(body["disease_prediction"]["top_3"]) == 3

    _assert_rejected(_post(client, "cotton", leaf_bytes["other_crop"]), "REJECTED_UNSUPPORTED_CROP", True)
    _assert_rejected(_post(client, "groundnut", leaf_bytes["cotton"]), "REJECTED_UNSUPPORTED_CROP", True)
    non_plant = synthetic.png(synthetic.non_plant_image())
    _assert_rejected(_post(client, "cotton", non_plant), "REJECTED_NON_PLANT", False)

    with Image.open(os.path.join(os.path.dirname(__file__), "fixtures", "cotton_leaf.jpg")) as im:
        blurry = synthetic.png(im.filter(ImageFilter.GaussianBlur(8)))
    _assert_rejected(_post(client, "cotton", blurry), "REJECTED_QUALITY", False)


@pytest.mark.trained_weights
def test_concurrent_requests_match_sequential_results(trained_client, leaf_bytes):
    prediction_ids = []

    def _call(crop):
        body = _post(trained_client, crop, leaf_bytes[crop]).json()
        body.pop("inference_time_ms")
        prediction_ids.append(body.pop("prediction_id"))
        return body

    expected = {crop: _call(crop) for crop in ("cotton", "groundnut")}
    crops = ["cotton", "groundnut"] * 4
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_call, crops))
    assert results == [expected[c] for c in crops]
    assert len(set(prediction_ids)) == len(prediction_ids) == 10


@pytest.mark.trained_weights
@pytest.mark.skipif(not torch.cuda.is_available(), reason="No CUDA device in this environment")
def test_gpu_and_cpu_agree(trained_client, leaf_bytes, monkeypatch):
    cpu = _post(trained_client, "cotton", leaf_bytes["cotton"]).json()["disease_prediction"]
    monkeypatch.setattr(settings, "device", "cuda")
    with TestClient(app) as gpu_client:
        gpu = _post(gpu_client, "cotton", leaf_bytes["cotton"]).json()["disease_prediction"]
    assert gpu["predicted_class"] == cpu["predicted_class"]
    assert gpu["confidence"] == pytest.approx(cpu["confidence"], abs=1e-3)
