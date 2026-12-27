"""The backend's own AI client against this service and against broken responses.

Needs Node.js 20+ on PATH and `npm install` in backend/. Without them these tests are skipped as BLOCKED.
Nothing in backend/ is changed. The database is not used.
"""

import copy
import json
import os
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import pytest
import synthetic
import uvicorn
from PIL import Image, ImageFilter

from app.main import app

_TESTS = os.path.dirname(os.path.abspath(__file__))
_BACKEND = os.path.join(_TESTS, "..", "..", "backend")
_TSX = os.path.join(_BACKEND, "node_modules", "tsx", "dist", "cli.mjs")
_NODE = shutil.which("node")
_READY = bool(_NODE) and os.path.isfile(_TSX)

pytestmark = pytest.mark.skipif(not _READY, reason="BLOCKED: needs Node.js on PATH and backend/node_modules")

V1_OK = {
    "success": True, "prediction_id": "p1", "crop": "cotton", "predicted_class": "bacterial_blight", "confidence": 0.9,
    "low_confidence": False, "model_name": "cotton_efficientnet_b0", "inference_time_ms": 10.0,
    "top_3": [{"class": "bacterial_blight", "confidence": 0.9}, {"class": "healthy", "confidence": 0.05}],
}
V2_OK = {
    "success": True, "prediction_id": "p2", "crop": "cotton", "gate_status": "ACCEPTED", "detected_crop": "cotton_leaf",
    "gate_confidence": 0.99, "gate_margin": 0.98, "rejection_reason": None, "quality_flags": None,
    "disease_prediction": {k: V1_OK[k] for k in ("predicted_class", "confidence", "low_confidence", "top_3")},
    "ood_metrics": None, "model_versions": {"disease": "cotton_e3a"}, "requires_expert_review": False,
    "inference_time_ms": 10.0,
}
UNKNOWN_KEY = {"unexpected": {"deeply": [{"nested": True}]}}


def _with(body, path, value):
    body = copy.deepcopy(body)
    *parents, last = path.split(".")
    target = body
    for key in parents:
        target = target[key]
    if value is KeyError:
        del target[last]
    else:
        target[last] = value
    return body


def _v2_rejected(status):
    return {**V2_OK, "success": False, "gate_status": status, "disease_prediction": None,
            "rejection_reason": "Test rejection.", "requires_expert_review": True}


def _json(body, status=200):
    return status, json.dumps(body).encode()


# name -> (HTTP status, body bytes)
BROKEN_FOR_BOTH = {
    "empty_body": (200, b""), "invalid_json": (200, b"{not json"), "json_null": (200, b"null"),
    "json_array": (200, b"[]"), "json_string": (200, b'"healthy"'), "html_page": (200, b"<html>healthy</html>"),
    "nan_literal": (200, json.dumps({**V1_OK, "confidence": float("nan")}).encode()),
}
BROKEN = {
    "v1": {
        **BROKEN_FOR_BOTH,
        "missing_crop": _json(_with(V1_OK, "crop", KeyError)),
        "missing_disease": _json(_with(V1_OK, "predicted_class", KeyError)),
        "missing_status": _json(_with(V1_OK, "success", KeyError)),
        "confidence_string": _json(_with(V1_OK, "confidence", "0.9")),
        "confidence_negative": _json(_with(V1_OK, "confidence", -0.1)),
        "confidence_above_one": _json(_with(V1_OK, "confidence", 90)),
        "alternatives_not_a_list": _json(_with(V1_OK, "top_3", "healthy")),
        "nested_disease": _json(_with(V1_OK, "predicted_class", {"name": "healthy"})),
    },
    "v2": {
        **BROKEN_FOR_BOTH,
        "missing_prediction": _json(_with(V2_OK, "disease_prediction", KeyError)),
        "missing_crop": _json(_with(V2_OK, "crop", KeyError)),
        "missing_disease": _json(_with(V2_OK, "disease_prediction.predicted_class", KeyError)),
        "missing_status": _json(_with(V2_OK, "gate_status", KeyError)),
        "confidence_string": _json(_with(V2_OK, "disease_prediction.confidence", "0.9")),
        "confidence_negative": _json(_with(V2_OK, "disease_prediction.confidence", -0.1)),
        "confidence_above_one": _json(_with(V2_OK, "disease_prediction.confidence", 90)),
        "alternatives_not_a_list": _json(_with(V2_OK, "disease_prediction.top_3", "healthy")),
        "unknown_status": _json(_with(V2_OK, "gate_status", "PROBABLY_FINE")),
        "unknown_crop": _json(_with(V2_OK, "crop", "tomato")),
        "nested_disease": _json(_with(V2_OK, "disease_prediction.predicted_class", {"name": "healthy"})),
        "accepted_without_label": _json(_with(V2_OK, "disease_prediction", None)),
        "rejected_with_label": _json({**V2_OK, "success": False, "gate_status": "REJECTED_OOD"}),
        "internal_error": _json(_v2_rejected("INTERNAL_ERROR")),
    },
}
# Wrong or incomplete, but accepted by the backend today. See docs/ai-reliability/07: gaps for Member 2.
TOLERATED = {
    "v1": {
        "unknown_crop": _json(_with(V1_OK, "crop", "tomato")),
        "other_crop_than_requested": _json(_with(V1_OK, "crop", "groundnut")),
        "duplicate_alternatives": _json(_with(V1_OK, "top_3", [V1_OK["top_3"][0]] * 2)),
        "missing_prediction_id": _json(_with(V1_OK, "prediction_id", KeyError)),
        "unknown_model_version": _json({**V1_OK, "model_version": "99.0.0"}),
        "unexpected_nested_field": _json({**V1_OK, **UNKNOWN_KEY}),
        "oversized_5mb": _json({**V1_OK, "padding": "x" * 5_000_000}),
    },
    "v2": {
        "other_crop_than_requested": _json(_with(V2_OK, "crop", "groundnut")),
        "duplicate_alternatives": _json(_with(V2_OK, "disease_prediction.top_3", [V1_OK["top_3"][0]] * 2)),
        "missing_prediction_id": _json(_with(V2_OK, "prediction_id", KeyError)),
        "unknown_model_version": _json(_with(V2_OK, "model_versions.disease", "cotton_v99")),
        "unexpected_nested_field": _json({**V2_OK, **UNKNOWN_KEY}),
        "oversized_5mb": _json({**V2_OK, "padding": "x" * 5_000_000}),
    },
}
# HTTP status from the AI service -> HTTP status that the backend gives to the app.
STATUS_MAP = {400: 400, 401: 502, 404: 502, 413: 413, 415: 415, 422: 502, 500: 502, 503: 503, 504: 504}


@contextmanager
def _stub(responses):
    """Answers POST /<case>/... with the body prepared for that case. A callable may delay or hang up."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            status, body = responses[self.path.split("/")[1]]
            if status == "slow":
                time.sleep(1.5)
                status = 200
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                pass  # the client gave up first, which the timeout case expects

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@contextmanager
def _live_service():
    """The real FastAPI app over HTTP, using the managers that the test fixture placed in app.state."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, lifespan="off", log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(10)


def _probe(cases):
    env = {**os.environ, "NODE_ENV": "test", "LOG_LEVEL": "silent", "CLIENT_URL": "http://localhost:5173"}
    done = subprocess.run(
        [_NODE, _TSX, os.path.join(_TESTS, "contract", "backend_client_probe.mts")], input=json.dumps(cases), env=env,
        cwd=_BACKEND, capture_output=True, text=True, encoding="utf-8", timeout=120)
    lines = [line for line in done.stdout.splitlines() if line.startswith("RESULT ")]
    assert lines, f"probe failed: {done.stderr[-2000:]}"
    return json.loads(lines[0][7:])


@pytest.fixture
def leaf(tmp_path):
    path = tmp_path / "leaf.png"
    path.write_bytes(synthetic.png(synthetic.textured_image()))
    return str(path)


def _run_stub(responses, version, leaf, **options):
    with _stub(responses) as url:
        return _probe([{"name": name, "baseUrl": f"{url}/{name}", "version": version, "crop": "cotton", "image": leaf,
                        **options} for name in responses])


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_malformed_responses_become_a_safe_502(version, leaf):
    for result in _run_stub(BROKEN[version], version, leaf):
        assert result["ok"] is False, result
        assert (result["statusCode"], result["code"]) == (502, "EXTERNAL_SERVICE_ERROR"), result


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_known_backend_gaps_still_exist(version, leaf):
    """Fails when the backend starts to refuse one of these, so that the gap list is kept up to date."""
    for result in _run_stub(TOLERATED[version], version, leaf):
        assert result["ok"] is True, result
        assert result["isHealthy"] is False, result


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_error_statuses_are_mapped(version, leaf):
    responses = {str(s): _json({"success": False, "error": "x", "error_code": "Y"}, s) for s in STATUS_MAP}
    results = {int(r["name"]): r["statusCode"] for r in _run_stub(responses, version, leaf)}
    assert results == STATUS_MAP


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_slow_or_absent_service(version, leaf):
    body = _json(V1_OK if version == "v1" else V2_OK)[1]
    slow = _run_stub({"slow": ("slow", body)}, version, leaf, timeoutMs=500)[0]
    assert slow["statusCode"] == 504
    absent = _probe([{"name": "x", "baseUrl": "http://127.0.0.1:9", "version": version, "crop": "cotton", "image": leaf}])
    assert absent[0]["statusCode"] == 503


def test_rejections_do_not_open_the_v2_circuit_but_outages_do(leaf):
    rejected = _run_stub({"ood": _json(_v2_rejected("REJECTED_OOD"))}, "v2", leaf, repeat=6, circuitBreakerThreshold=2)
    assert [r["statusCode"] for r in rejected] == [422] * 6
    down = _run_stub({"down": _json({}, 503)}, "v2", leaf, repeat=3, circuitBreakerThreshold=2)
    assert "circuit breaker is open" not in down[1]["message"] and "circuit breaker is open" in down[2]["message"]


def _live(cases, leaf):
    with _live_service() as url:
        return _probe([{"image": leaf, "crop": "cotton", "version": "v1", **c, "name": str(i), "baseUrl": url}
                       for i, c in enumerate(cases)])


def test_live_v1_and_v2_answers_are_understood(v2_client, leaf, tmp_path):
    (tmp_path / "bad.jpg").write_bytes(b"not an image")
    (tmp_path / "large.jpg").write_bytes(b"0" * (12 * 1024 * 1024))
    results = _live([
        {}, {"crop": "groundnut"}, {"version": "v2"}, {"version": "v2", "crop": "groundnut"},
        {"image": str(tmp_path / "bad.jpg")}, {"version": "v2", "image": str(tmp_path / "bad.jpg")},
        {"image": str(tmp_path / "large.jpg")},
    ], leaf)
    for result in results[:3]:
        assert result["ok"] is True and result["confidence"] > 0.8 and len(result["predictionId"]) == 32
    assert results[3]["statusCode"] == 422  # the gate fixture answers "cotton leaf"
    assert results[3]["details"]["gateStatus"] == "REJECTED_UNSUPPORTED_CROP"
    assert [r["statusCode"] for r in results[4:]] == [400, 400, 413]


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_a_held_back_label_reaches_the_backend_as_low_confidence(v2_client, leaf, version):
    """V2 kept this flag only inside disease_prediction, where the backend's advice step does not look."""
    model = (app.state.reliability_manager.disease_models["cotton"] if version == "v2"
             else app.state.model_manager.get_predictor("cotton").model)
    synthetic.set_logits(model, [0.3, 0.2] + [0.0] * 8)
    held = _live([{"version": version}], leaf)[0]
    assert held["ok"] is True and held["severityBasis"] == "AI_LOW_CONFIDENCE"


@pytest.mark.trained_weights
def test_live_real_models_and_photos(trained_client, tmp_path):
    def fixture(name):
        return os.path.join(_TESTS, "fixtures", f"{name}_leaf.jpg")

    with Image.open(fixture("cotton")) as photo:
        rgb = photo.convert("RGB")
    images = {"blurry": rgb.filter(ImageFilter.GaussianBlur(8)), "non_plant": synthetic.non_plant_image(),
              "unfamiliar": Image.fromarray(np.asarray(rgb)[..., ::-1])}
    for name, image in images.items():
        image.save(tmp_path / f"{name}.png")
    accepted = [{"version": v, "crop": c, "image": fixture(c)} for v in ("v1", "v2") for c in ("cotton", "groundnut")]
    rejected = {
        "REJECTED_QUALITY": str(tmp_path / "blurry.png"), "REJECTED_NON_PLANT": str(tmp_path / "non_plant.png"),
        "REJECTED_UNSUPPORTED_CROP": fixture("other_crop"), "REJECTED_OOD": str(tmp_path / "unfamiliar.png")}
    results = _live(accepted + [{"version": "v2", "image": path} for path in rejected.values()], None)
    assert [r.get("predictedDisease") for r in results[:4]] == ["Cotton - Fusarium Wilt", "Groundnut - Rust"] * 2
    assert [r["statusCode"] for r in results[4:]] == [422] * 4
    assert [r["details"]["gateStatus"] for r in results[4:]] == list(rejected)


def test_live_model_unavailable(v2_client, leaf, monkeypatch):
    monkeypatch.setattr(app.state.reliability_manager, "ready", False)
    monkeypatch.setitem(app.state.model_manager.predictors, "cotton", None)
    assert [r["statusCode"] for r in _live([{}, {"version": "v2"}], leaf)] == [503, 503]
