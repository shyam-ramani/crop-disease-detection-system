"""Which labels are shown, which are held back, and the reason given."""

import math

import pytest
import synthetic
from test_confidence import _logits_for_confidence, _model_and_config, _predict

from app.core.decision import decide
from app.main import app
from app.services.reliability_manager import apply_gate_abstention


def _decide(best, second, **kwargs):
    top_3 = [{"class": "rust", "confidence": best}, {"class": "healthy", "confidence": second}]
    return decide(top_3, best < 0.70, **kwargs)


@pytest.mark.parametrize("best, second, status, reasons", [
    (0.90, 0.05, "ACCEPTED", []),
    (0.70, 0.30, "ACCEPTED", []),
    (0.69, 0.30, "AMBIGUOUS", ["LOW_CONFIDENCE", "TWO_CLASSES_CLOSE"]),
    (0.40, 0.35, "AMBIGUOUS", ["LOW_CONFIDENCE", "TWO_CLASSES_CLOSE"]),
    (0.30, 0.20, "LOW_CONFIDENCE", ["LOW_CONFIDENCE"]),
])
def test_status_and_reasons(best, second, status, reasons):
    result = _decide(best, second)
    assert (result["prediction_status"], result["decision_reasons"]) == (status, reasons)
    assert result["confidence_margin"] == pytest.approx(best - second)
    shown = status == "ACCEPTED"
    assert result["displayable_class"] == ("rust" if shown else None)
    assert result["low_confidence"] is result["requires_expert_review"] is not shown
    assert (result["advisory_message"] is None) is shown


def test_unverified_label_and_poor_photo_need_review_even_when_confident():
    unverified = _decide(0.99, 0.01, unverified_label=True)
    assert (unverified["prediction_status"], unverified["low_confidence"]) == ("REVIEW_REQUIRED", True)
    blurry = _decide(0.99, 0.01, quality_warnings=["BLURRY"])
    # low_confidence is the flag that existing clients read to withhold advice. It used to stay False here.
    assert (blurry["prediction_status"], blurry["low_confidence"]) == ("REVIEW_REQUIRED", True)
    assert blurry["displayable_class"] is None and blurry["decision_reasons"] == ["BLURRY"]


def test_an_accepted_label_always_leads_by_a_wide_margin():
    """Why there is no separate margin limit: the confidence rule already implies one of 0.40."""
    for best in range(70, 101):
        for second in range(0, 101 - best):
            result = _decide(best / 100, second / 100)
            assert result["prediction_status"] == "ACCEPTED" and result["confidence_margin"] >= 0.40 - 1e-9


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_api_reports_the_same_decision_in_both_pipelines(v2_client, version):
    model, names, temperature = _model_and_config(version, "cotton")
    logits = [0.0] * len(names)
    logits[1], logits[2] = 5.0 * temperature, 4.9 * temperature
    synthetic.set_logits(model, logits)
    prediction, body = _predict(v2_client, version, "cotton")
    total = 8 + math.exp(5.0) + math.exp(4.9)
    assert body["prediction_status"] == "AMBIGUOUS" and body["displayable_class"] is None
    assert body["confidence_margin"] == pytest.approx((math.exp(5.0) - math.exp(4.9)) / total, abs=2e-4)
    assert body["low_confidence"] is prediction["low_confidence"] is True
    assert "more than one condition" in prediction["advisory_message"]
    # The class and its real confidence stay available to reviewers.
    assert prediction["predicted_class"] == names[1] and prediction["confidence"] < 0.70

    synthetic.set_logits(model, _logits_for_confidence(len(names), 3, 0.95, temperature))
    prediction, body = _predict(v2_client, version, "cotton")
    assert (body["prediction_status"], body["displayable_class"]) == ("ACCEPTED", names[3])
    assert body["low_confidence"] is prediction["low_confidence"] is False


def test_v2_internal_error_has_no_status(v2_client, monkeypatch):
    def _boom(*_args):
        raise RuntimeError("x")

    monkeypatch.setattr(app.state.reliability_manager, "_gate_probs", _boom)
    image = synthetic.png(synthetic.textured_image())
    body = v2_client.post("/v2/predict/cotton", files={"file": ("l.png", image, "image/png")}).json()
    assert (body["gate_status"], body["prediction_status"]) == ("INTERNAL_ERROR", None)
    assert body["decision_reasons"] == ["INTERNAL_ERROR"] and body["displayable_class"] is None


def test_crop_gate_message_names_the_limit_that_failed(v2_client, monkeypatch):
    """It used to blame the margin even when only the confidence was too low."""
    import numpy as np

    rm = app.state.reliability_manager
    names = rm.gate_cfg["class_names"]
    probs = np.array([0.55, 0.15, 0.15, 0.15])
    assert apply_gate_abstention(probs, names, 0.6, 0.3)["abstained"] is True
    monkeypatch.setattr(rm, "_gate_probs", lambda *_a: probs)
    monkeypatch.setattr(rm, "tau_conf", 0.6)
    image = synthetic.png(synthetic.textured_image())
    reason = v2_client.post("/v2/predict/cotton", files={"file": ("l.png", image, "image/png")}).json()["rejection_reason"]
    assert "confidence 0.5500 < 0.60" in reason and "margin" not in reason
