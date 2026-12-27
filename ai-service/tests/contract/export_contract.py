"""Writes the machine-readable API contract: the schema, all error codes and one example for each important case.

    .\\venv\\Scripts\\python.exe tests\\contract\\export_contract.py

Run it only after an agreed change of the contract. tests/test_integration_readiness.py fails while the files and the code differ.
The examples come from the service's own code. Their scores and sensor values are MADE UP: no photo, no farm, no sensor.
"""

import ast
import json
import os
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

_TESTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SERVICE = os.path.dirname(_TESTS)
for _path in (_SERVICE, _TESTS):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import synthetic
import synthetic_telemetry
from fastapi import status as http
from PIL import ImageFilter

from app.api import routes, v2_routes
from app.core.config import Settings
from app.core.errors import _DEFAULT_CODES
from app.main import app
from app.schemas.disease_risk import DiseaseRiskRequest
from app.schemas.environment import EnvironmentalAssessmentRequest
from app.schemas.recommendation import RecommendationRequest
from app.services.disease_risk.engine import assess_risk
from app.services.environmental_intelligence.engine import assess
from app.services.knowledge import KnowledgeBase
from app.services.quality import load_quality_config
from app.services.recommendation_engine.engine import recommend

FOLDER = os.path.join(_SERVICE, "..", "docs", "ai-integration", "phase-10-final-integration-readiness", "contracts")
NOW = datetime(2026, 12, 27, 6, 0, tzinfo=timezone.utc)
PREDICTION_ID = "00000000000000000000000000000001"
# A repeated request can help only if the cause can pass by itself.
RETRY = {"INFERENCE_TIMEOUT", "INSUFFICIENT_MEMORY", "KNOWLEDGE_UNAVAILABLE", "MODEL_UNAVAILABLE"}
_SCORES = {"accepted": (0.91, 0.05, 0.02), "low": (0.41, 0.2, 0.15), "ambiguous": (0.48, 0.44, 0.03)}


def error_codes():
    """Every (status, code) pair that the source code can send."""
    found = set(_DEFAULT_CODES.items())
    for folder, _, names in os.walk(os.path.join(_SERVICE, "app")):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for call in (n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)):
                values = [a.value if isinstance(a, ast.Constant) else getattr(http, a.attr, None) if isinstance(a, ast.Attribute) else None
                          for a in call.args]
                if call.func.id in ("ServiceError", "_error_response") and isinstance(values[1], str):
                    found.add((values[0], values[1]))
                elif call.func.id == "_bad_request" and isinstance(values[0], str):
                    found.add((400, values[0]))
    return [{"status": s, "error_code": c, "retry_later_can_help": c in RETRY} for s, c in sorted(found)]


def _v1(crop, label, scores, image=None):
    classes = _classes(crop)
    names = [label, *(c for c in classes if c != label)][:3]
    top = [{"class": n, "confidence": s} for n, s in zip(names, _SCORES[scores])]
    model = SimpleNamespace(class_names=classes, config={}, predict=lambda *_a, **_k: {
        "predicted_class": label, "confidence": top[0]["confidence"], "top_3": top, "raw_confidence": top[0]["confidence"],
        "low_confidence": top[0]["confidence"] < 0.7})
    answer = routes._build_response(model, "1.0.0", PREDICTION_ID, image or synthetic.textured_image(), crop,
                                    load_quality_config(Settings().reliability_artifacts_dir))
    return {**answer.model_dump(mode="json", by_alias=True), "inference_time_ms": 85.0}


def _classes(crop):
    return synthetic.read_json(Settings().model_registry_path)["models"][crop]["class_names"]


def _v2_rejected():
    result = {"success": False, "crop": "cotton", "gate_status": "REJECTED_UNSUPPORTED_CROP", "detected_crop": "groundnut_leaf",
              "gate_confidence": 0.97, "gate_margin": 0.95, "rejection_reason": "Made-up example.", "disease_prediction": None,
              "model_versions": {"disease": "cotton_e3a"}, "requires_expert_review": True, "inference_time_ms": 60.0}
    answer = v2_routes._build_response(SimpleNamespace(predict=lambda *_: result), PREDICTION_ID, None, "cotton")
    return answer.model_dump(mode="json", by_alias=True)


def recommendation_request(prediction, state="Gujarat"):
    """How the backend turns a stored V1 answer into a request."""
    return {**{k: prediction[k] for k in ("prediction_id", "crop", "prediction_status", "predicted_class", "low_confidence")}, "state": state}


def examples():
    kb = KnowledgeBase(Settings().knowledge_base_dir)
    accepted = _v1("cotton", "bacterial_blight", "accepted")
    held = _v1("cotton", "bacterial_blight", "low")
    blurry = _v1("groundnut", "rust", "accepted", synthetic.textured_image().filter(ImageFilter.GaussianBlur(8)))
    out = []

    def add(name, path, response, body="multipart/form-data with the photo in the field 'file'", status=200):
        out.append({"name": name, "method": "POST", "path": path, "request": body, "status": status, "response": response})

    add("v1_accepted", "/predict/cotton", accepted)
    add("v1_low_confidence", "/predict/cotton", held)
    add("v1_two_classes_close", "/predict/groundnut", _v1("groundnut", "early_leaf_spot", "ambiguous"))
    add("v1_poor_photo", "/predict/groundnut", blurry)
    add("v1_unverified_label", "/predict/groundnut", _v1("groundnut", "rosette_virus", "accepted"))
    add("v2_wrong_crop_only_if_v2_is_enabled", "/v2/predict/cotton", _v2_rejected())
    add("unsupported_crop", "/predict/tomato", {
        "success": False, "error": "Unsupported crop. Supported crops: cotton, groundnut.", "error_code": "UNSUPPORTED_CROP"}, status=404)
    for name, prediction in (("recommendation_not_approved", accepted), ("recommendation_uncertain_prediction", held)):
        body = recommendation_request(prediction)
        add(name, "/v1/recommendations", recommend(kb, RecommendationRequest(**body), NOW).model_dump(mode="json"), body)

    message = synthetic_telemetry.message("stale", NOW, location={"state": "Gujarat"})
    environment = assess(kb, EnvironmentalAssessmentRequest(**message), NOW)
    add("environment_simulated_one_stale_reading", "/v1/environmental-assessments", environment.model_dump(mode="json"), message)
    body = {"schema_version": "1.0", "disease_ids": ["COTTON_TARGET_SPOT"], "environmental_message": message}
    risk = assess_risk(kb, environment, DiseaseRiskRequest(**body).disease_ids)
    add("risk_not_enough_evidence", "/v1/disease-risk-assessments", risk.model_dump(mode="json"), body)
    return out


def contract():
    return {
        "ai-service-openapi.json": app.openapi(),
        "ai-service-error-codes.json": {
            "body": {"success": False, "error": "Text for people. It can change.", "error_code": "Fixed code for programs."},
            "note": "422 also has 'detail', a list of the fields. An answer without JSON comes from a proxy, not from this service.",
            "codes": error_codes()},
        "ai-service-examples.json": {
            "note": "MADE-UP scores and SIMULATED sensor values, answered by the service's own code. No photo, no farm, no diagnosis.",
            "examples": examples()},
    }


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    for file_name, content in contract().items():
        with open(os.path.join(FOLDER, file_name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(file_name)
