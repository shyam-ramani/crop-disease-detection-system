"""Tests for isolated experimental Tomato EfficientNet-B0 integration & safety gates."""

from __future__ import annotations

import io
import json
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.tomato_service import (
    DEFAULT_TOMATO_REGISTRY,
    STATUS_PROVISIONAL,
    STATUS_REVIEW,
    STATUS_UNCERTAIN,
    STATUS_UNSUPPORTED,
    UNCERTAIN_MESSAGE,
    TomatoPredictor,
    apply_tomato_safety_gate,
)

EXPECTED_CLASSES = [
    "bacterial_spot",
    "early_blight",
    "healthy",
    "late_blight",
    "leaf_mold",
    "mosaic_virus",
    "septoria_leaf_spot",
    "yellow_leaf_curl_virus",
]


def _make_jpeg_bytes(color=(60, 140, 50), size=(300, 300)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


def test_tomato_registry_isolated_and_verified():
    with open(DEFAULT_TOMATO_REGISTRY, "r", encoding="utf-8") as f:
        reg = json.load(f)
    assert reg["crop"] == "tomato"
    assert reg["status"] == "experimental"
    assert reg["production_selectable"] is False
    assert reg["class_names"] == EXPECTED_CLASSES
    assert reg["checkpoint"].endswith("best_val_loss.pt")
    assert reg["temperature"] == 1.0189
    assert reg["low_confidence_threshold"] == 0.70
    assert reg["ood_detection_validated"] is False


def test_safety_gate_provisional_high_confidence():
    out = apply_tomato_safety_gate(
        [{"class": "yellow_leaf_curl_virus", "confidence": 0.88}, {"class": "early_blight", "confidence": 0.08}],
        threshold=0.70,
    )
    assert out["prediction_status"] == STATUS_PROVISIONAL
    assert out["displayable_class"] == "yellow_leaf_curl_virus"
    assert out["low_confidence"] is False
    assert out["requires_expert_review"] is True
    assert out["treatment_recommendation_allowed"] is False


def test_safety_gate_review_gated_class():
    out = apply_tomato_safety_gate(
        [{"class": "early_blight", "confidence": 0.91}, {"class": "late_blight", "confidence": 0.05}],
        threshold=0.70,
    )
    assert out["prediction_status"] == STATUS_REVIEW
    assert out["class_tier"] == "review_gated"
    assert out["displayable_class"] == "early_blight"
    assert out["low_confidence"] is True
    assert out["requires_expert_review"] is True
    assert out["treatment_recommendation_allowed"] is False


def test_safety_gate_expert_review_only_weak_class():
    for cls_name in ("bacterial_spot", "leaf_mold", "mosaic_virus"):
        out = apply_tomato_safety_gate(
            [{"class": cls_name, "confidence": 0.95}, {"class": "healthy", "confidence": 0.03}],
            threshold=0.70,
        )
        assert out["prediction_status"] == STATUS_REVIEW
        assert out["class_tier"] == "expert_review_only"
        assert out["displayable_class"] is None
        assert out["low_confidence"] is True
        assert out["advisory_message"] == UNCERTAIN_MESSAGE
        assert out["treatment_recommendation_allowed"] is False


def test_safety_gate_low_confidence_uncertain():
    out = apply_tomato_safety_gate(
        [{"class": "septoria_leaf_spot", "confidence": 0.55}, {"class": "early_blight", "confidence": 0.25}],
        threshold=0.70,
    )
    assert out["prediction_status"] == STATUS_UNCERTAIN
    assert out["displayable_class"] is None
    assert out["low_confidence"] is True
    assert out["advisory_message"] == UNCERTAIN_MESSAGE
    assert out["treatment_recommendation_allowed"] is False


def test_safety_gate_quality_warning_holds_back_provisional():
    out = apply_tomato_safety_gate(
        [{"class": "septoria_leaf_spot", "confidence": 0.92}, {"class": "healthy", "confidence": 0.04}],
        threshold=0.70,
        quality_warnings=["BLURRY"],
    )
    assert out["prediction_status"] == STATUS_REVIEW
    assert out["displayable_class"] is None
    assert out["low_confidence"] is True
    assert "IMAGE_QUALITY_WARNING" in out["decision_reasons"]


def test_safety_gate_unsupported_or_unknown():
    out_forced = apply_tomato_safety_gate([], force_unsupported=True)
    assert out_forced["prediction_status"] == STATUS_UNSUPPORTED
    assert out_forced["displayable_class"] is None
    assert out_forced["treatment_recommendation_allowed"] is False

    out_unknown_cls = apply_tomato_safety_gate([{"class": "powdery_mildew", "confidence": 0.99}])
    assert out_unknown_cls["prediction_status"] == STATUS_UNSUPPORTED
    assert out_unknown_cls["displayable_class"] is None
    assert out_unknown_cls["treatment_recommendation_allowed"] is False


def test_tomato_predictor_loads_and_infers():
    with open(DEFAULT_TOMATO_REGISTRY, "r", encoding="utf-8") as f:
        reg = json.load(f)
    if not os.path.isfile(reg["checkpoint"]):
        pytest.skip("External D: Tomato checkpoint not mounted in this environment.")

    pred = TomatoPredictor(device_pref="cpu")
    assert pred.load() is True
    assert pred.ready is True
    assert pred.class_names == EXPECTED_CLASSES
    assert pred.temperature == 1.0189

    img = Image.new("RGB", (320, 240), (70, 130, 60))
    res = pred.predict(img, top_k=3)
    assert res["crop"] == "tomato"
    assert res["experimental"] is True
    assert res["ood_detection_validated"] is False
    assert res["crop_identity_checked"] is False
    assert res["treatment_recommendation_allowed"] is False
    assert res["requires_expert_review"] is True
    assert len(res["top_3"]) == 3
    assert res["prediction_status"] in {
        STATUS_PROVISIONAL,
        STATUS_REVIEW,
        STATUS_UNCERTAIN,
        STATUS_UNSUPPORTED,
    }
    assert 0.0 <= res["confidence"] <= 1.0


def test_tomato_api_endpoints_and_invalid_image():
    with TestClient(app) as client:
        meta = client.get("/experimental/models/tomato")
        assert meta.status_code == 200
        body = meta.json()
        assert body["crop"] == "tomato"
        assert body["status"] == "experimental"
        assert body["production_selectable"] is False

        if not body["ready"]:
            pytest.skip("Tomato checkpoint unavailable.")

        # Valid synthetic/non-tomato image must carry strict experimental disclaimers
        resp = client.post(
            "/experimental/predict/tomato",
            files={"file": ("leaf.jpg", _make_jpeg_bytes(), "image/jpeg")},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["crop"] == "tomato"
        assert data["experimental"] is True
        assert data["ood_detection_validated"] is False
        assert data["crop_identity_checked"] is False
        assert data["treatment_recommendation_allowed"] is False
        assert data["requires_expert_review"] is True
        assert data["model_name"] == "tomato_efficientnet_b0_experimental"
        assert data["model_version"] == "0.1.0-experimental"
        assert len(data["top_3"]) == 3

        # Invalid image bytes must fail cleanly
        bad = client.post(
            "/experimental/predict/tomato",
            files={"file": ("bad.jpg", b"not-an-image", "image/jpeg")},
        )
        assert bad.status_code in (400, 415)
