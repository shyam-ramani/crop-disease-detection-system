"""Temperature scaling, thresholds, class order and expert-review decisions in V1 and V2."""

import math

import pytest
import synthetic

from app.main import app


def _softmax(logits, temperature):
    exps = [math.exp(v / temperature) for v in logits]
    return [v / sum(exps) for v in exps]


def _logits_for_confidence(size, index, confidence, temperature):
    """Logits whose calibrated top-1 probability is exactly `confidence`."""
    return synthetic.one_hot_logits(size, index, temperature * math.log(confidence * (size - 1) / (1 - confidence)))


def _predict(client, version, crop):
    prefix = "/v2" if version == "v2" else ""
    image = synthetic.png(synthetic.textured_image())
    body = client.post(f"{prefix}/predict/{crop}", files={"file": ("l.png", image, "image/png")}).json()
    return (body["disease_prediction"], body) if version == "v2" else (body, body)


def _model_and_config(version, crop):
    if version == "v2":
        rm = app.state.reliability_manager
        gate = rm.gate_cfg["class_names"]
        synthetic.set_logits(rm.gate_model, synthetic.one_hot_logits(len(gate), gate.index(f"{crop}_leaf"), 10.0))
        return rm.disease_models[crop], rm.disease_cfgs[crop]["class_names"], rm.disease_cfgs[crop]["temperature"]
    predictor = app.state.model_manager.get_predictor(crop)
    return predictor.model, predictor.class_names, predictor.temperature


@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
@pytest.mark.parametrize("version", ["v1", "v2"])
def test_calibrated_and_raw_confidence(v2_client, version, crop):
    model, names, temperature = _model_and_config(version, crop)
    logits = [0.1 * i for i in range(len(names))]
    logits[2] = 2.5
    synthetic.set_logits(model, logits)
    prediction, _ = _predict(v2_client, version, crop)

    calibrated, raw = _softmax(logits, temperature), _softmax(logits, 1.0)
    order = sorted(range(len(names)), key=lambda i: -logits[i])[:3]
    assert [t["class"] for t in prediction["top_3"]] == [names[i] for i in order]
    assert [t["confidence"] for t in prediction["top_3"]] == pytest.approx([calibrated[i] for i in order], abs=1e-4)
    assert prediction["predicted_class"] == names[2]
    assert prediction["confidence"] == pytest.approx(calibrated[2], abs=1e-4)
    assert prediction["raw_confidence"] == pytest.approx(raw[2], abs=1e-4)
    assert prediction["raw_confidence"] != prediction["confidence"]


@pytest.mark.parametrize("version", ["v1", "v2"])
@pytest.mark.parametrize("confidence, low", [(0.95, False), (0.75, False), (0.71, False), (0.69, True), (0.40, True)])
def test_threshold_decides_low_confidence_and_expert_review(v2_client, version, confidence, low):
    model, names, temperature = _model_and_config(version, "cotton")
    synthetic.set_logits(model, _logits_for_confidence(len(names), 4, confidence, temperature))
    prediction, body = _predict(v2_client, version, "cotton")
    assert prediction["confidence"] == pytest.approx(confidence, abs=1e-3)
    assert prediction["low_confidence"] is low
    assert body["requires_expert_review"] is low


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_every_output_index_maps_to_its_own_class(v2_client, version):
    model, names, _ = _model_and_config(version, "groundnut")
    seen = []
    for index in range(len(names)):
        synthetic.set_logits(model, synthetic.one_hot_logits(len(names), index))
        seen.append(_predict(v2_client, version, "groundnut")[0]["predicted_class"])
    assert seen == names
