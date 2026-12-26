"""V1 with the real trained Cotton and Groundnut checkpoints."""

import pytest


@pytest.mark.trained_weights
def test_real_checkpoints_lifespan_and_predictions(trained_client, leaf_bytes):
    health = trained_client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.json()["models_loaded"] == {"cotton": True, "groundnut": True}

    for crop, disease in (("cotton", "fusarium_wilt"), ("groundnut", "rust")):
        resp = trained_client.post(f"/predict/{crop}", files={"file": ("test.jpg", leaf_bytes[crop], "image/jpeg")})
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["crop"] == crop
        assert body["predicted_class"] == disease
        assert body["model_name"] == f"{crop}_efficientnet_b0"
        assert len(body["top_3"]) == 3
        assert body["inference_time_ms"] > 0
