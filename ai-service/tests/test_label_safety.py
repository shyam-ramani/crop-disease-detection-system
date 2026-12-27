"""Rosette is never presented as a confirmed diagnosis, and other classes are unchanged."""

import pytest
import synthetic
from test_confidence import _logits_for_confidence, _model_and_config, _predict

from app.core.label_safety import EXPERT_VERIFICATION_REQUIRED, safety_fields
from app.main import app

SAFE_MESSAGE = ("Possible viral symptoms detected. This result is not a confirmed diagnosis for your region. "
                "Do not spray based only on this result. Please consult a qualified agricultural expert.")


def _predict_class(client, version, crop, class_name, confidence=0.95):
    model, names, temperature = _model_and_config(version, crop)
    synthetic.set_logits(model, _logits_for_confidence(len(names), names.index(class_name), confidence, temperature))
    return _predict(client, version, crop)


@pytest.mark.parametrize("version", ["v1", "v2"])
@pytest.mark.parametrize("confidence", [0.95, 0.40])
def test_rosette_needs_expert_verification_at_any_confidence(v2_client, version, confidence):
    prediction, body = _predict_class(v2_client, version, "groundnut", "rosette_virus", confidence)
    assert prediction["diagnosis_status"] == EXPERT_VERIFICATION_REQUIRED
    assert prediction["low_confidence"] is True and body["requires_expert_review"] is True
    for text in (prediction["advisory_message"], prediction["confidence_note"]):
        assert text == SAFE_MESSAGE
    # Backward compatible: the class and the real confidence are still reported.
    assert prediction["predicted_class"] == prediction["top_3"][0]["class"] == "rosette_virus"
    assert prediction["confidence"] == pytest.approx(confidence, abs=1e-3)


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_every_other_class_is_unchanged(v2_client, version):
    for crop in ("cotton", "groundnut"):
        for name in _model_and_config(version, crop)[1]:
            if name == "rosette_virus":
                continue
            prediction, body = _predict_class(v2_client, version, crop, name)
            assert prediction["low_confidence"] is False and body["requires_expert_review"] is False, name
            assert prediction["diagnosis_status"] is None and prediction["advisory_message"] is None
            assert prediction["confidence_note"].startswith("Calibrated model confidence")


def test_warning_does_not_need_the_knowledge_base(v2_client):
    assert getattr(app.state, "knowledge_base", None) is None
    assert _predict_class(v2_client, "v1", "groundnut", "rosette_virus")[0]["diagnosis_status"]


def test_the_class_is_only_unverified_for_groundnut():
    assert safety_fields("cotton", "rosette_virus") == {}
