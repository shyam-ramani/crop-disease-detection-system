"""Integration tests loading actual Cotton & Groundnut EfficientNet-B0 checkpoints."""

import csv
import os
import sys

from fastapi.testclient import TestClient

_AI_SERVICE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_REPO_ROOT = os.path.abspath(os.path.join(_AI_SERVICE_ROOT, ".."))
if _AI_SERVICE_ROOT not in sys.path:
    sys.path.insert(0, _AI_SERVICE_ROOT)

from app.main import app


def _first_test_image(crop: str) -> str:
    meta = os.path.join(_REPO_ROOT, "ml", "datasets", "processed", crop, "metadata.csv")
    with open(meta, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] == "test":
                return os.path.join(_REPO_ROOT, r["processed_image_path"])
    raise RuntimeError(f"No test image found for {crop}")


def test_real_checkpoints_lifespan_and_predictions():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"
        assert health.json()["models_loaded"] == {"cotton": True, "groundnut": True}

        for crop in ("cotton", "groundnut"):
            img_path = _first_test_image(crop)
            with open(img_path, "rb") as f:
                resp = client.post(f"/predict/{crop}", files={"file": ("test.jpg", f.read(), "image/jpeg")})
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            assert body["crop"] == crop
            assert body["model_name"] == f"{crop}_efficientnet_b0"
            assert len(body["top_3"]) == 3
            assert body["inference_time_ms"] > 0
