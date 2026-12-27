"""Service failures: distinct codes, no fake predictions, no internal details, no stuck requests."""

import copy
import json
import threading
import time

import pytest
import synthetic
import torch
from PIL import Image
from pydantic import ValidationError

from app.api import routes, v2_routes
from app.core.config import Settings, settings
from app.main import app
from app.schemas.prediction import PredictionResponse
from app.schemas.reliability import ReliabilityV2Response

LEAF = synthetic.png(synthetic.textured_image())


def _post(client, version="v1", crop="cotton", data=LEAF, name="leaf.png", mime="image/png"):
    prefix = "/v2" if version == "v2" else ""
    return client.post(f"{prefix}/predict/{crop}", files={"file": (name, data, mime)})


def _patch_predict(monkeypatch, version, func):
    target = app.state.reliability_manager if version == "v2" else app.state.model_manager.get_predictor("cotton")
    monkeypatch.setattr(target, "predict", func)


def _raise(exc):
    def _boom(*_args, **_kwargs):
        raise exc
    return _boom


BOTH = pytest.mark.parametrize("version", ["v1", "v2"])


@BOTH
@pytest.mark.parametrize("error, status, code", [
    (RuntimeError("secret C:\\models\\x.pt"), 500, "INFERENCE_FAILED"),
    (MemoryError("secret"), 503, "INSUFFICIENT_MEMORY"),
    (torch.OutOfMemoryError("secret CUDA out of memory"), 503, "INSUFFICIENT_MEMORY"),
    (RuntimeError("DefaultCPUAllocator: not enough memory: secret"), 503, "INSUFFICIENT_MEMORY"),
])
def test_failures_have_distinct_codes_and_hide_details(v2_client, monkeypatch, caplog, version, error, status, code):
    _patch_predict(monkeypatch, version, _raise(error))
    response = _post(v2_client, version)
    assert (response.status_code, response.json()["error_code"]) == (status, code)
    assert set(response.json()) == {"success", "error", "error_code"} and response.json()["success"] is False
    assert "secret" not in response.text and "Traceback" not in response.text
    assert "secret" in caplog.text


def test_out_of_memory_inside_a_v2_stage_is_not_a_normal_answer(v2_client, monkeypatch):
    monkeypatch.setattr(app.state.reliability_manager, "_gate_probs", _raise(torch.OutOfMemoryError("x")))
    assert _post(v2_client, "v2").status_code == 503


def test_running_out_of_memory_while_decoding_is_not_blamed_on_the_photo(v1_client, monkeypatch):
    monkeypatch.setattr(Image, "open", _raise(MemoryError()))
    response = _post(v1_client)
    assert (response.status_code, response.json()["error_code"]) == (503, "INSUFFICIENT_MEMORY")


@BOTH
def test_slow_inference_times_out_and_the_service_recovers(v2_client, monkeypatch, version):
    release = threading.Event()
    with monkeypatch.context() as patch:
        patch.setattr(settings, "inference_timeout_seconds", 0.3)
        _patch_predict(patch, version, lambda *_a, **_k: release.wait(10))
        t0 = time.perf_counter()
        response = _post(v2_client, version)
        assert time.perf_counter() - t0 < 5
    assert (response.status_code, response.json()["error_code"]) == (504, "INFERENCE_TIMEOUT")
    release.set()
    assert _post(v2_client, version).status_code == 200


@BOTH
def test_queued_request_gives_up_without_running(v2_client, monkeypatch, version):
    lock = (v2_routes if version == "v2" else routes)._inference_lock
    monkeypatch.setattr(settings, "inference_timeout_seconds", 0.3)
    _patch_predict(monkeypatch, version, _raise(AssertionError("must not run")))
    with lock:
        assert _post(v2_client, version).status_code == 504
    time.sleep(0.1)
    assert lock.acquire(timeout=1)
    lock.release()


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "soon"])
def test_invalid_timeout_setting_stops_startup(monkeypatch, value):
    monkeypatch.setenv("AI_INFERENCE_TIMEOUT_SECONDS", value)
    with pytest.raises(ValueError):
        Settings()


def test_default_timeout_is_shorter_than_the_backend_limit(monkeypatch):
    monkeypatch.delenv("AI_INFERENCE_TIMEOUT_SECONDS", raising=False)
    assert Settings().inference_timeout_seconds < 15


@BOTH
def test_declared_oversized_body_is_refused_before_it_is_read(v2_client, monkeypatch, version):
    monkeypatch.setattr(settings, "max_upload_bytes", 1024)
    monkeypatch.setattr("starlette.requests.Request.form", _raise(AssertionError("body was parsed")))
    response = _post(v2_client, version, data=b"0" * (2 * 1024 * 1024))
    assert (response.status_code, response.json()["error_code"]) == (413, "FILE_TOO_LARGE")
    assert response.headers["X-Request-ID"]


@BOTH
@pytest.mark.parametrize("name, mime", [("leaf.pdf", "application/pdf"), ("leaf.txt", "text/plain"), ("leaf", "")])
def test_file_content_decides_not_its_name_or_declared_type(v2_client, version, name, mime):
    """Phones and proxies often send a wrong type, so only the decoded bytes count."""
    assert _post(v2_client, version, name=name, mime=mime).status_code == 200
    fake = _post(v2_client, version, data=b"%PDF-1.7 not an image", name="leaf.jpg", mime="image/jpeg")
    assert (fake.status_code, fake.json()["error_code"]) == (400, "INVALID_IMAGE")


# --- Model output is checked before it becomes a response ---

GOOD = {"predicted_class": "bacterial_blight", "confidence": 0.9, "raw_confidence": 0.8, "low_confidence": False,
        "top_3": [{"class": "bacterial_blight", "confidence": 0.9}, {"class": "healthy", "confidence": 0.1}]}


def _top(*pairs):
    return [{"class": c, "confidence": p} for c, p in pairs]


BAD_OUTPUTS = {
    "nan": {"confidence": float("nan"), "top_3": _top(("bacterial_blight", float("nan")), ("healthy", 0.1))},
    "above_one": {"confidence": 1.2, "top_3": _top(("bacterial_blight", 1.2), ("healthy", 0.1))},
    "negative": {"confidence": -0.2, "top_3": _top(("bacterial_blight", -0.2), ("healthy", -0.3))},
    "text": {"confidence": "0.9"},
    "missing_class": {"predicted_class": None},
    "duplicates": {"top_3": _top(("bacterial_blight", 0.9), ("bacterial_blight", 0.1))},
    "not_sorted": {"confidence": 0.1, "top_3": _top(("bacterial_blight", 0.1), ("healthy", 0.9))},
    "different_top_class": {"predicted_class": "healthy"},
    "no_alternatives": {"top_3": []},
    "not_a_list": {"top_3": "healthy"},
    "unknown_class": {"predicted_class": "moon_rust", "top_3": _top(("moon_rust", 0.9), ("healthy", 0.1))},
}


@pytest.mark.parametrize("case", BAD_OUTPUTS)
def test_v1_never_reports_an_invalid_model_result(v1_client, monkeypatch, case):
    _patch_predict(monkeypatch, "v1", lambda *_a, **_k: copy.deepcopy(GOOD))
    assert _post(v1_client).status_code == 200
    _patch_predict(monkeypatch, "v1", lambda *_a, **_k: {**copy.deepcopy(GOOD), **BAD_OUTPUTS[case]})
    response = _post(v1_client)
    assert response.status_code == 500 and response.json()["success"] is False
    assert "predicted_class" not in response.text


def test_v1_non_finite_network_output_is_an_error(v1_client):
    predictor = app.state.model_manager.get_predictor("cotton")
    synthetic.set_logits(predictor.model, [float("nan")] * 10)
    response = _post(v1_client)
    assert (response.status_code, response.json()["error_code"]) == (500, "INVALID_MODEL_OUTPUT")


@pytest.mark.parametrize("change", [
    {"gate_status": "PROBABLY_FINE"}, {"crop": "tomato"}, {"disease_prediction": None}, {"success": False},
    {"gate_status": "REJECTED_OOD"}, {"gate_margin": 1.5}, {"model_versions": None}, {"inference_time_ms": -1.0},
])
def test_v2_never_sends_a_contradictory_result(v2_client, monkeypatch, change):
    real = app.state.reliability_manager.predict
    _patch_predict(monkeypatch, "v2", lambda image, crop: {**real(image, crop), **change})
    response = _post(v2_client, "v2")
    assert (response.status_code, response.json()["error_code"]) == (500, "INVALID_MODEL_OUTPUT")


@BOTH
def test_live_answer_passes_its_own_strict_schema(v2_client, version):
    schema = ReliabilityV2Response if version == "v2" else PredictionResponse
    body = _post(v2_client, version).json()
    schema.model_validate_json(json.dumps(body))
    for field in ("crop", "prediction_id", "inference_time_ms", "prediction_status"):
        broken = {k: v for k, v in body.items() if k != field}
        if (version, field) != ("v2", "prediction_status"):  # may be absent after an internal error
            with pytest.raises(ValidationError):
                schema.model_validate_json(json.dumps(broken))
