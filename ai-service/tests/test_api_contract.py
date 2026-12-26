"""Upload validation, error bodies, request ids, health and readiness."""

import io
import os

import pytest
import synthetic
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter

from app.core.config import settings
from app.main import app

V1_FIELDS = {
    "success", "crop", "predicted_class", "confidence", "low_confidence",
    "confidence_note", "top_3", "model_name", "inference_time_ms",
}


def _post(client, data, crop="cotton", **kwargs):
    return client.post(f"/predict/{crop}", files={"file": ("leaf.jpg", data, "image/jpeg")}, **kwargs)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_supported_formats_keep_the_original_response_fields(v1_client, fmt, crop):
    response = _post(v1_client, synthetic.encode(synthetic.textured_image(), fmt), crop)
    assert response.status_code == 200
    body = response.json()
    assert V1_FIELDS <= set(body)
    assert body["crop"] == crop
    assert body["model_name"] == f"{crop}_efficientnet_b0"
    assert body["model_version"] == "1.0.0"
    assert all(set(item) == {"class", "confidence"} for item in body["top_3"])


@pytest.mark.parametrize("mode", ["L", "RGBA", "P"])
def test_non_rgb_images_are_converted(v1_client, mode):
    assert _post(v1_client, synthetic.png(synthetic.textured_image().convert(mode))).status_code == 200


def test_exif_rotation_is_applied():
    from app.utils.image_validation import decode_rgb

    buf = io.BytesIO()
    exif = Image.Exif()
    exif[0x0112] = 6
    synthetic.textured_image((200, 100)).save(buf, format="JPEG", exif=exif)
    assert decode_rgb(buf.getvalue())[0].size == (100, 200)


_JPEG = synthetic.encode(synthetic.textured_image(), "JPEG")


@pytest.mark.parametrize(
    "data, status, code",
    [
        pytest.param(b"", 400, "EMPTY_FILE", id="empty"),
        pytest.param(b"not an image", 400, "INVALID_IMAGE", id="not-an-image"),
        pytest.param(_JPEG[: len(_JPEG) // 2], 400, "INVALID_IMAGE", id="truncated-jpeg"),
        pytest.param(synthetic.encode(synthetic.textured_image(), "BMP"), 415, "UNSUPPORTED_FORMAT", id="bmp"),
        pytest.param(synthetic.encode(synthetic.textured_image(), "GIF"), 415, "UNSUPPORTED_FORMAT", id="gif"),
        pytest.param(synthetic.png(synthetic.solid_image((9, 9, 9), (31, 300))), 400, "IMAGE_TOO_SMALL", id="narrow"),
        pytest.param(
            synthetic.png(synthetic.solid_image((9, 9, 9), (100_000, 40))), 400, "INVALID_DIMENSIONS", id="long-thin"
        ),
        pytest.param(synthetic.png(synthetic.solid_image((9, 9, 9), (8000, 7000))), 400, "IMAGE_TOO_LARGE", id="56mp"),
    ],
)
def test_bad_uploads(v1_client, data, status, code):
    response = _post(v1_client, data)
    assert response.status_code == status
    assert response.json()["success"] is False
    assert response.json()["error_code"] == code


def test_oversized_upload(v1_client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 1024 * 1024)
    response = _post(v1_client, b"0" * (1024 * 1024 + 1))
    assert response.status_code == 413
    assert response.json()["error_code"] == "FILE_TOO_LARGE"


def test_missing_file_field_does_not_echo_input(v1_client):
    response = v1_client.post("/predict/cotton", data={"file": "private-value"})
    assert response.status_code == 422
    assert response.json()["error_code"] == "INVALID_REQUEST"
    assert response.json()["detail"][0]["loc"] == ["body", "file"]
    assert "private-value" not in response.text


def test_unsupported_crop_and_unknown_route(v1_client):
    crop = _post(v1_client, _JPEG, "tomato")
    assert (crop.status_code, crop.json()["error_code"]) == (404, "UNSUPPORTED_CROP")
    route = v1_client.get("/nope")
    assert (route.status_code, route.json()["error_code"]) == (404, "NOT_FOUND")


def test_inference_exception_is_logged_but_not_exposed(v1_client, monkeypatch, caplog):
    def _boom(*_args, **_kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(app.state.model_manager.get_predictor("cotton"), "predict", _boom)
    response = _post(v1_client, _JPEG)
    assert response.status_code == 500
    assert response.json()["error_code"] == "INFERENCE_FAILED"
    assert "secret internal detail" not in response.text
    assert "secret internal detail" in caplog.text


def test_unhandled_exception_returns_safe_500(v1_client, monkeypatch, caplog):
    def _boom():
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(app.state.model_manager, "list_models_metadata", _boom)
    response = v1_client.get("/models", headers={"X-Request-ID": "trace-1"})
    assert response.status_code == 500
    assert response.json() == {"success": False, "error": "Internal server error.", "error_code": "INTERNAL_ERROR"}
    assert response.headers["X-Request-ID"] == "trace-1"
    assert "secret internal detail" in caplog.text


def test_request_id_is_kept_when_safe_and_replaced_otherwise(v1_client):
    assert v1_client.get("/health", headers={"X-Request-ID": "abc-123"}).headers["X-Request-ID"] == "abc-123"
    replaced = v1_client.get("/health", headers={"X-Request-ID": "bad id; injected=1"}).headers["X-Request-ID"]
    assert len(replaced) == 32 and replaced.isalnum()


def test_url_cannot_inject_control_characters_into_logs(v1_client, caplog):
    with caplog.at_level("INFO", logger="ai_service"):
        v1_client.get("/x%0aFAKE%1b[31mred%e2%80%a8")
    line = next(r.getMessage() for r in caplog.records if r.name == "ai_service" and "FAKE" in r.getMessage())
    assert line.isprintable()


@pytest.mark.parametrize(
    "image, expected",
    [
        pytest.param(synthetic.textured_image(), [], id="good"),
        pytest.param(synthetic.textured_image().filter(ImageFilter.GaussianBlur(8)), ["BLURRY"], id="blurry"),
        pytest.param(synthetic.solid_image((5, 5, 5)), ["BLURRY", "TOO_DARK"], id="dark"),
        pytest.param(synthetic.solid_image((250, 250, 250)), ["BLURRY", "OVEREXPOSED"], id="bright"),
    ],
)
def test_v1_quality_warnings_are_advisory(v1_client, image, expected):
    body = _post(v1_client, synthetic.png(image)).json()
    assert body["success"] is True
    assert body["quality_warnings"] == expected
    assert body["requires_expert_review"] is bool(expected)


def test_health_is_liveness_and_ready_needs_every_model(synthetic_settings):
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
    os.remove(os.path.join(settings.models_dir, "cotton_efficientnet_b0_best.pt"))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").json()["status"] == "degraded"
        ready = client.get("/ready")
        assert ready.status_code == 503
        assert ready.json()["errors"] == {"cotton": "Model artifact is missing."}
        assert settings.models_dir not in ready.text
        assert _post(client, _JPEG).status_code == 503
        assert _post(client, _JPEG, "groundnut").status_code == 200


def test_ready_requires_v2_when_enabled(v2_client, monkeypatch):
    assert v2_client.get("/ready").json()["ready"] is True
    monkeypatch.setattr(app.state.reliability_manager, "ready", False)
    assert v2_client.get("/ready").status_code == 503
