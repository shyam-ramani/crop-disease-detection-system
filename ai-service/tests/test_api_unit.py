"""Unit tests for Smart Crop Health AI Service using mocked predictors."""

import io
import os
import sys

from fastapi.testclient import TestClient
from PIL import Image

_AI_SERVICE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _AI_SERVICE_ROOT not in sys.path:
    sys.path.insert(0, _AI_SERVICE_ROOT)

from app.main import app


class _MockPredictor:
    def __init__(self, crop: str, num_classes: int, low_conf: bool = False):
        self.config = {"arch": "efficientnet_b0"}
        self.class_names = [f"{crop}_cls_{i}" for i in range(num_classes)]
        self.low_conf = low_conf

    def predict(self, _img, top_k: int = 3, use_temperature: bool = True):
        conf = 0.55 if self.low_conf else 0.96
        return {
            "crop": "mock",
            "predicted_class": self.class_names[0],
            "confidence": conf,
            "low_confidence": self.low_conf,
            "temperature": 1.1,
            "top_3": [
                {"class": self.class_names[0], "confidence": conf},
                {"class": self.class_names[1], "confidence": 0.03},
                {"class": self.class_names[2], "confidence": 0.01},
            ][:top_k],
        }


class _MockManager:
    def __init__(self, cotton_ok=True, groundnut_ok=True, low_conf=False):
        self.device = "cpu"
        self.predictors = {}
        if cotton_ok:
            self.predictors["cotton"] = _MockPredictor("cotton", 10, low_conf=low_conf)
        if groundnut_ok:
            self.predictors["groundnut"] = _MockPredictor("groundnut", 8, low_conf=low_conf)

    def get_predictor(self, crop: str):
        return self.predictors.get(crop)

    def model_version(self, crop: str):
        return "1.0.0"

    def available_crops(self):
        return sorted(self.predictors.keys())

    def list_models_metadata(self):
        return [
            {
                "crop": c,
                "architecture": "efficientnet_b0",
                "num_classes": len(self.predictors[c].class_names) if c in self.predictors else 0,
                "model_version": "1.0.0",
                "ready": c in self.predictors,
            }
            for c in ("cotton", "groundnut")
        ]


def _make_image_bytes(fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(34, 139, 34)).save(buf, format=fmt)
    return buf.getvalue()


def test_health_and_models():
    app.state.model_manager = _MockManager()
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "healthy"
    assert data["available_crops"] == ["cotton", "groundnut"]

    rm = client.get("/models")
    assert rm.status_code == 200
    models_data = rm.json()["models"]
    assert len(models_data) == 2
    assert models_data[0]["num_classes"] == 10
    assert models_data[1]["num_classes"] == 8


def test_predict_cotton_and_groundnut_top3():
    app.state.model_manager = _MockManager()
    client = TestClient(app)
    for crop, fmt in [("cotton", "JPEG"), ("groundnut", "PNG"), ("cotton", "WEBP")]:
        resp = client.post(
            f"/predict/{crop}",
            files={"file": (f"leaf.{fmt.lower()}", _make_image_bytes(fmt), f"image/{fmt.lower()}")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["crop"] == crop
        assert len(body["top_3"]) == 3
        assert body["low_confidence"] is False
        assert "not a guaranteed probability" in body["confidence_note"]


def test_low_confidence_response():
    app.state.model_manager = _MockManager(low_conf=True)
    client = TestClient(app)
    resp = client.post("/predict/groundnut", files={"file": ("leaf.jpg", _make_image_bytes(), "image/jpeg")})
    assert resp.status_code == 200
    assert resp.json()["low_confidence"] is True


def test_invalid_empty_and_corrupt_files():
    app.state.model_manager = _MockManager()
    client = TestClient(app)

    r_empty = client.post("/predict/cotton", files={"file": ("empty.jpg", b"", "image/jpeg")})
    assert r_empty.status_code == 400

    r_corrupt = client.post("/predict/cotton", files={"file": ("bad.jpg", b"not-an-image-at-all", "image/jpeg")})
    assert r_corrupt.status_code == 400


def test_unsupported_format_bmp():
    app.state.model_manager = _MockManager()
    client = TestClient(app)
    r_bmp = client.post("/predict/cotton", files={"file": ("leaf.bmp", _make_image_bytes("BMP"), "image/bmp")})
    assert r_bmp.status_code == 415


def test_oversized_upload():
    app.state.model_manager = _MockManager()
    client = TestClient(app)
    big_payload = b"0" * (10 * 1024 * 1024 + 1024)
    r_big = client.post("/predict/cotton", files={"file": ("huge.jpg", big_payload, "image/jpeg")})
    assert r_big.status_code == 413


def test_model_unavailable_returns_503():
    app.state.model_manager = _MockManager(cotton_ok=False, groundnut_ok=True)
    client = TestClient(app)
    r = client.post("/predict/cotton", files={"file": ("leaf.jpg", _make_image_bytes(), "image/jpeg")})
    assert r.status_code == 503


def test_ready_endpoint():
    app.state.model_manager = _MockManager(cotton_ok=True, groundnut_ok=True)
    client = TestClient(app)
    r_ok = client.get("/ready")
    assert r_ok.status_code == 200
    assert r_ok.json()["ready"] is True
    assert r_ok.json()["status"] == "ready"

    app.state.model_manager = _MockManager(cotton_ok=False, groundnut_ok=True)
    r_not = client.get("/ready")
    assert r_not.status_code == 503
    assert r_not.json()["ready"] is False
    assert r_not.json()["status"] == "not_ready"
