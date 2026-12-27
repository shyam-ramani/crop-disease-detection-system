"""Do the parts work together as the backend will use them, and is the written contract still the real one?"""

import json
import os
import re
from datetime import datetime, timezone

import pytest
import synthetic
import synthetic_telemetry
from contract import export_contract

from app.core.config import settings
from app.main import app
from app.schemas.disease_risk import DiseaseRiskRequest, DiseaseRiskResponse
from app.schemas.environment import EnvironmentalAssessmentRequest, EnvironmentalAssessmentResponse
from app.schemas.prediction import PredictionResponse
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.schemas.reliability import ReliabilityV2Response
from app.services.knowledge import KnowledgeBase

RECOMMEND, ENVIRONMENT, RISK = "/v1/recommendations", "/v1/environmental-assessments", "/v1/disease-risk-assessments"
SCHEMAS = {
    "/predict/": (None, PredictionResponse), "/v2/predict/": (None, ReliabilityV2Response),
    RECOMMEND: (RecommendationRequest, RecommendationResponse), RISK: (DiseaseRiskRequest, DiseaseRiskResponse),
    ENVIRONMENT: (EnvironmentalAssessmentRequest, EnvironmentalAssessmentResponse),
}
HOW_TO_UPDATE = "The contract changed. If both members agreed, run tests/contract/export_contract.py."


def _file(name):
    with open(os.path.join(export_contract.FOLDER, name), encoding="utf-8") as f:
        return json.load(f)


EXAMPLES = _file("ai-service-examples.json")["examples"]


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase(settings.knowledge_base_dir)


@pytest.fixture
def client(v1_client, kb):
    app.state.knowledge_base = kb
    return v1_client


def _photo(client, crop="cotton", **kwargs):
    return client.post(f"/predict/{crop}", files={"file": ("leaf.png", synthetic.png(synthetic.textured_image()), "image/png")}, **kwargs)


def _message(**change):
    return synthetic_telemetry.message("valid", datetime.now(timezone.utc), location={"state": "Gujarat"}, **change)


def _all_four(client):
    prediction = _photo(client)
    body = export_contract.recommendation_request(prediction.json()) if prediction.status_code == 200 else {
        "prediction_id": "p", "crop": "cotton", "prediction_status": "ACCEPTED", "predicted_class": "bacterial_blight"}
    message = _message()
    return [prediction, client.post(RECOMMEND, json=body), client.post(ENVIRONMENT, json=message),
            client.post(RISK, json={"schema_version": "1.0", "environmental_message": message})]


# --- the written contract ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["ai-service-openapi.json", "ai-service-error-codes.json"])
def test_the_written_contract_is_the_real_one(name):
    assert _file(name) == json.loads(json.dumps(export_contract.contract()[name])), HOW_TO_UPDATE


def test_the_list_of_error_codes_finds_them_all():
    codes = {c["error_code"] for c in export_contract.error_codes()}
    assert {"NO_IMAGE", "V2_DISABLED", "INFERENCE_TIMEOUT", "ENVIRONMENTAL_ASSESSMENT_MISMATCH", "FILE_TOO_LARGE", "INTERNAL_ERROR"} <= codes
    assert len(codes) == 21


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["name"])
def test_every_example_fits_the_schema(example):
    if example["status"] != 200:
        assert set(example["response"]) == {"success", "error", "error_code"}
        return
    request, response = next(v for k, v in SCHEMAS.items() if example["path"].startswith(k))
    if request:
        request.model_validate(example["request"])
    answer = response.model_validate(example["response"])
    assert set(example["response"]) == set(answer.model_dump(by_alias=True)), HOW_TO_UPDATE


def test_the_examples_are_what_the_code_answers_today():
    new = {e["name"]: e for e in export_contract.examples()}
    assert set(new) == {e["name"] for e in EXAMPLES}
    for old in EXAMPLES:
        assert set(old["response"]) == set(new[old["name"]]["response"]), HOW_TO_UPDATE
        for key in ("prediction_status", "displayable_class", "recommendation_status", "risk_category", "diagnosis_confirmed"):
            assert old["response"].get(key) == new[old["name"]]["response"].get(key), HOW_TO_UPDATE


# --- the parts together -----------------------------------------------------------------------------------------------------------

def test_prediction_advice_readings_and_risk_stay_separate(client):
    prediction, advice, environment, risk = _all_four(client)
    assert [r.status_code for r in (prediction, advice, environment, risk)] == [200] * 4
    assert advice.json()["prediction_id"] == prediction.json()["prediction_id"]
    assert advice.json()["recommendations"] == [] and advice.json()["diagnosis_confirmed"] is False
    assert not {"risk_category", "diseases", "recommendations"} & set(environment.json())
    assert risk.json()["risk_category"] == "NOT_AVAILABLE" and risk.json()["diagnosis_confirmed"] is False
    assert environment.json()["data_origin"] == risk.json()["data_origin"] == "SIMULATED"


def test_without_the_knowledge_base_only_the_parts_that_need_it_stop(client):
    app.state.knowledge_base = None
    prediction, advice, environment, risk = _all_four(client)
    assert prediction.status_code == 200 and prediction.json()["prediction_status"] == "ACCEPTED"
    assert (advice.status_code, risk.status_code) == (503, 503)
    assert environment.status_code == 200 and environment.json()["interpretation_possible"] is False
    assert environment.json()["data_quality_status"] == "COMPLETE"  # the readings themselves are still checked


def test_without_a_model_the_other_parts_go_on(client, monkeypatch):
    monkeypatch.setitem(app.state.model_manager.predictors, "cotton", None)
    assert [r.status_code for r in _all_four(client)] == [503, 200, 200, 200]
    assert _photo(client, "groundnut").status_code == 200


def test_a_wrong_reading_never_becomes_a_risk(client):
    for change in ({"value": None}, {"value": 1e9}, {"quality": {"error_flag": True}}, {"calibration_status": "UNKNOWN"}):
        message = _message()
        message["readings"] = [{**r, **change} for r in message["readings"]]
        result = client.post(RISK, json={"schema_version": "1.0", "environmental_message": message}).json()
        assert result["risk_category"] == "NOT_AVAILABLE" and result["data_quality_status"] == "NOT_USABLE"
        assert all(c["result"] == "NOT_COMPARED" for d in result["diseases"] for c in d["conditions"])


def test_a_repeated_photo_is_a_new_prediction_and_repeated_advice_is_not(client):
    """The service keeps nothing, so only the backend can notice that a photo was sent twice."""
    first, second = _photo(client).json(), _photo(client).json()
    assert first["prediction_id"] != second["prediction_id"]
    ignore = {"prediction_id", "inference_time_ms"}
    assert {k: v for k, v in first.items() if k not in ignore} == {k: v for k, v in second.items() if k not in ignore}
    body = export_contract.recommendation_request(first)
    assert len({client.post(RECOMMEND, json=body).json()["recommendation_id"] for _ in range(2)}) == 1


# --- trust ------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("extra", [{"expert_approved": True}, {"approval_reference": "signed"}, {"confidence": 0.99}, {"user_id": "u1"}])
def test_nobody_can_send_an_approval(client, extra):
    body = {"prediction_id": "p", "crop": "cotton", "prediction_status": "ACCEPTED", "predicted_class": "bacterial_blight", **extra}
    assert client.post(RECOMMEND, json=body).status_code == 422


def test_known_gap_the_service_checks_no_key(client):
    """The backend can send X-API-Key, but nothing reads it. Fails when a check is added, so that the documents are updated."""
    assert _photo(client, headers={"X-API-Key": "wrong"}).status_code == 200


def test_v1_is_the_default_and_v2_is_off(client, monkeypatch):
    monkeypatch.delenv("ENABLE_V2_RELIABILITY_PIPELINE", raising=False)
    assert export_contract.Settings().enable_v2_reliability_pipeline is False
    response = client.post("/v2/predict/cotton", files={"file": ("leaf.png", b"x", "image/png")})
    assert (response.status_code, response.json()["error_code"]) == (404, "V2_DISABLED")


# --- hardware ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("origin", ["SENSOR", "SIMULATED", "MANUAL"])
def test_the_result_does_not_depend_on_the_device_or_its_maker(client, origin):
    def described(**device):
        message = _message(data_origin=origin, device_id=device["node"])
        for r in message["readings"]:
            r.update(sensor_id=f"{device['node']}:{r['parameter']}", sensor_model=device["model"])
        answer = client.post(ENVIRONMENT, json=message).json()
        assert answer["data_origin"] == origin
        return [(i["parameters"], i["status"], i["condition"], i["interpretation"]) for i in answer["environmental_interpretation"]]
    assert described(node="old-node", model="Maker A") == described(node="new-node.2", model="Maker B")


def test_the_code_names_no_device_or_message_system():
    for folder, _, names in os.walk(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app")):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                assert not re.search(r"esp32|mqtt|arduino|dht22|raspberry", f.read(), re.I), name
