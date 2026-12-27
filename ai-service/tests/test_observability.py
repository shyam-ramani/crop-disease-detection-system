"""Prediction ids, logs and metrics: traceable, bounded and free of private data."""

import json
import logging
import re

import pytest
import synthetic

from app.core.logging import JsonFormatter, RequestIdFilter, TextFormatter
from app.core.metrics import metrics
from app.main import app

LEAF = synthetic.png(synthetic.textured_image())


def _post(client, path="/predict/cotton", data=LEAF, **kwargs):
    return client.post(path, files={"file": ("Ramesh_Patel_farm.png", data, "image/png")}, **kwargs)


def _event(caplog, name):
    return next(r for r in caplog.records if getattr(r, "event_name", None) == name)


@pytest.mark.parametrize("path, pipeline, version", [
    ("/predict/cotton", "v1", "1.0.0"), ("/v2/predict/cotton", "v2", "cotton_e3a")])
def test_response_and_log_share_id_and_model_version(v2_client, caplog, path, pipeline, version):
    with caplog.at_level(logging.INFO):
        response = _post(v2_client, path, headers={"X-Request-ID": "trace-9"})
    body, fields = response.json(), _event(caplog, "prediction_completed").event_fields
    reported = body["model_version"] if pipeline == "v1" else body["model_versions"]["disease"]
    assert fields["model_version"] == reported == version
    assert fields["prediction_id"] == body["prediction_id"]
    assert response.headers["X-Request-ID"] == "trace-9"
    assert (fields["pipeline"], fields["crop"], fields["device"], fields["outcome"]) == (
        pipeline, "cotton", "cpu", "ACCEPTED")
    assert (fields["image_format"], fields["image_width"], fields["image_height"]) == ("PNG", 256, 256)
    assert fields["inference_ms"] == body["inference_time_ms"]


def test_reported_version_is_the_loaded_model_even_if_the_registry_file_changes(v1_bundle):
    from app.services.model_manager import ModelManager

    models_dir, registry_path = map(str, v1_bundle)
    manager = ModelManager("cpu", models_dir, registry_path)
    manager.load_all()
    registry = synthetic.read_json(registry_path)
    registry["models"]["cotton"]["model_version"] = "9.9.9"
    synthetic.write_json(registry_path, registry)
    manager.load_all()
    assert manager.model_version("cotton") == "1.0.0"
    assert manager.list_models_metadata()[0]["model_version"] == "1.0.0"


def test_logs_hold_no_file_name_or_header_secret(v2_client, caplog):
    with caplog.at_level(logging.INFO):
        for data in (LEAF, b"broken"):
            _post(v2_client, data=data, headers={"X-API-Key": "top-secret-key", "Authorization": "Bearer abc.def"})
    ours = "\n".join(r.getMessage() + str(getattr(r, "event_fields", "")) for r in caplog.records
                     if r.name.startswith("ai_service"))
    assert "prediction_completed" in ours and "INVALID_IMAGE" in ours
    for private in ("Ramesh", "top-secret-key", "abc.def", "PNG\r\n"):
        assert private not in ours


def test_failure_is_logged_with_its_id_and_code(v1_client, caplog, monkeypatch):
    def _boom(*_args, **_kwargs):
        raise RuntimeError("x")

    monkeypatch.setattr(app.state.model_manager.get_predictor("cotton"), "predict", _boom)
    _post(v1_client)
    fields = _event(caplog, "prediction_failed").event_fields
    assert fields["error_code"] == "INFERENCE_FAILED" and len(fields["prediction_id"]) == 32


@pytest.mark.parametrize("formatter", [TextFormatter("%(asctime)s | request_id=%(request_id)s | %(message)s"), JsonFormatter()])
def test_log_formats_use_utc_and_one_line(v1_client, caplog, formatter):
    with caplog.at_level(logging.INFO):
        _post(v1_client)
    record = _event(caplog, "prediction_completed")
    RequestIdFilter().filter(record)
    line = formatter.format(record)
    assert "\n" not in line and re.search(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", line)
    if isinstance(formatter, JsonFormatter):
        parsed = json.loads(line)
        assert parsed["event"] == "prediction_completed" and parsed["outcome"] == "ACCEPTED"


def test_metrics_count_answers_rejections_and_errors(v2_client):
    rm = app.state.reliability_manager
    names = rm.gate_cfg["class_names"]
    _post(v2_client)
    _post(v2_client, "/v2/predict/cotton")
    synthetic.set_logits(rm.gate_model, synthetic.one_hot_logits(4, names.index("non_plant"), 10.0))
    _post(v2_client, "/v2/predict/cotton")
    _post(v2_client, data=b"broken")
    v2_client.post("/predict/tomato", files={"file": ("x", LEAF)})

    def predictions(pipeline, outcome, version):
        return metrics.value("ai_predictions_total", pipeline=pipeline, crop="cotton", outcome=outcome, model_version=version)

    assert predictions("v1", "ACCEPTED", "1.0.0") == 1
    assert predictions("v2", "ACCEPTED", "cotton_e3a") == 1
    assert predictions("v2", "REJECTED_NON_PLANT", "cotton_e3a") == 1
    assert metrics.value("ai_errors_total", error_code="INVALID_IMAGE") == 1
    assert metrics.value("ai_errors_total", error_code="UNSUPPORTED_CROP") == 1


def test_metrics_endpoint_is_valid_and_labels_do_not_grow_with_input(v1_client):
    _post(v1_client)
    for i in range(5):
        v1_client.get(f"/unknown/{i}")
        v1_client.post(f"/predict/crop{i}", files={"file": ("x", LEAF)})
    response = v1_client.get("/metrics")
    assert response.headers["content-type"].startswith("text/plain; version=0.0.4")
    text = response.text
    assert 'ai_requests_total{route="unmatched",status="404"} 5' in text
    assert 'ai_requests_total{route="/predict/{crop}",status="404"} 5' in text
    assert "crop3" not in text and "/unknown" not in text
    sample = re.compile(r'[a-z_]+(\{[a-z_]+="[^"]*"(,[a-z_]+="[^"]*")*\})? [0-9.]+')
    assert all(line.startswith(("# HELP ", "# TYPE ")) or sample.fullmatch(line) for line in text.splitlines())
    buckets = [int(n) for n in re.findall(r'ai_inference_seconds_bucket\{.*\} (\d+)', text)]
    assert buckets == sorted(buckets) and buckets[-1] == 1
