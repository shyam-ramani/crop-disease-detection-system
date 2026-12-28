"""Writes the contract of the advisory: schema, tool list and examples. Separate from the agreed contract with the backend.

    .\\venv\\Scripts\\python.exe tests\\contract\\export_advisory_contract.py

The farms, ids and soil values are MADE UP. The steps and sources come from the knowledge base. The weather is one recorded answer.
"""

import json
import os
import sys
from datetime import datetime, timezone

_TESTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SERVICE = os.path.dirname(_TESTS)
for _path in (_SERVICE, _TESTS):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from fastapi.openapi.utils import get_openapi

from app.api.advisory_routes import advisory_router
from app.core.config import Settings
from app.schemas.advisory import AdvisoryRequest
from app.services.agentic_advisory import configuration, planner
from app.services.agentic_advisory.configuration import AdvisoryConfig
from app.services.agentic_advisory.orchestrator import AdvisoryService
from app.services.agentic_advisory.prediction_context import sign
from app.services.agentic_advisory.weather_agent import WeatherAgent
from app.services.knowledge import KnowledgeBase

FOLDER = os.path.join(_SERVICE, "..", "docs", "agentic-advisory", "contracts")
NOW = datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc)
EXAMPLE_KEY = "example-key-only-for-this-document-000"


class _Recorded:
    name, attribution = "recorded_fixture", "Weather data by Open-Meteo.com, CC BY 4.0, recorded on 2026-12-27"

    def fetch(self, latitude, longitude, deadline):
        with open(os.path.join(_TESTS, "fixtures", "advisory", "open_meteo_recorded.json"), encoding="utf-8") as f:
            return json.load(f)["answer"]


def _request(prediction=None, farm=None, language="en", chemical=False):
    return {
        "prediction": {"prediction_id": "example-prediction-1", "farmer_id": "example-farmer-1", "farm_id": "example-farm-1",
                       "predicted_at": "2026-12-26T09:00:00Z", "crop": "cotton", "disease": "bacterial_blight", "confidence": 0.93, "status": "ACCEPTED", "gate_status": None, "low_confidence": False,
                       "requires_expert_review": False, "invalidated": False, "inference_source": "FASTAPI", "model_version": "1.0.0", **(prediction or {})},
        "requester": {"farmer_id": "example-farmer-1"},
        "farm_context": {"farm_id": "example-farm-1", "farmer_id": "example-farmer-1", "state": "Gujarat", "district": "Junagadh",
                         "crop_stage": "VEGETATIVE", **(farm or {})},
        "preferences": {"language": language, "include_prevention": True, "include_monitoring": True, "include_chemical_information": chemical},
        "consent": {"district_weather": True}}


def examples():
    kb = KnowledgeBase(Settings().knowledge_base_dir)
    service = AdvisoryService(AdvisoryConfig(shared_key=EXAMPLE_KEY), WeatherAgent(_Recorded()))
    tests = [{"parameter": p, "value": v, "unit": u, "source": "SOIL_HEALTH_CARD", "measured_on": "2026-05-10"}
             for p, v, u in (("ph", 7.6, "ph"), ("nitrogen", 210.0, "kg_per_ha"), ("phosphorus", 22.0, "kg_per_ha"), ("potassium", 280.0, "kg_per_ha"))]
    rows = [
        ("draft_with_weather_and_soil_test", _request(farm={"soil_measurements": tests}, chemical=True)),
        ("draft_without_soil_test_in_gujarati", _request(language="gu")),
        ("uncertain_photo", _request({"status": "LOW_CONFIDENCE", "confidence": 0.41, "low_confidence": True, "requires_expert_review": True})),
        ("photo_not_recognised", _request({"status": "UNKNOWN", "disease": None, "confidence": 0.0, "low_confidence": True, "requires_expert_review": True})),
        ("prediction_too_old", _request({"predicted_at": "2026-11-01T09:00:00Z"})),
        ("no_checked_evidence", _request({"disease": "verticillium_wilt"})),
        ("other_state", _request(farm={"state": "Punjab", "district": "Ludhiana"})),
    ]
    out = []
    for n, (name, request) in enumerate(rows, 1):
        answer = service.advise(kb, AdvisoryRequest.model_validate(request), NOW).model_dump(mode="json")
        answer["advisory_id"] = f"{n:032d}"
        for step in answer["tool_steps"]:
            step["duration_ms"] = 0.0
        out.append({"name": name, "request": request, "status": 200, "response": answer})
    errors = [(404, "NOT_FOUND", "Switched off."), (503, "ADVISORY_NOT_CONFIGURED", "No shared key."), (401, "NOT_AUTHENTICATED", "Signature missing, wrong or more than 5 minutes off."),
              (409, "REQUEST_REPLAYED", "This nonce was already used. Sign again with a new one."),
              (403, "ADVISORY_NOT_ALLOWED", "Prediction or farm belongs to someone else."), (413, "REQUEST_TOO_LARGE", "More than 64 KB."),
              (422, "INVALID_REQUEST", "A field is wrong. See detail."), (429, "RATE_LIMITED", "Too many requests in a minute. See Retry-After."),
              (500, "INTERNAL_ERROR", "Unexpected error. The prediction page must work without the advisory."),
              (503, "KNOWLEDGE_UNAVAILABLE", "The knowledge base could not be loaded.")]
    return {"note": "MADE-UP farms and soil values, one recorded weather answer. Drafts, not approved for farmers.",
            "signature_check": {"key": EXAMPLE_KEY, "timestamp": "1800000000", "nonce": "example-nonce-0001", "body": '{"example":true}',
                                "signature": sign(EXAMPLE_KEY, "1800000000", "example-nonce-0001", b'{"example":true}')},
            "examples": out, "errors": [{"status": s, "error_code": c, "meaning": m} for s, c, m in errors]}


def tools():
    return {
        "note": "Each tool runs at most once for an advisory. A language model can only name the optional ones.",
        "limits": {"tool_calls": configuration.MAX_TOOL_CALLS, "seconds_for_all": configuration.TOTAL_SECONDS, "seconds_for_a_tool": configuration.TOOL_SECONDS,
                   "llm_calls": 1, "llm_output_tokens": configuration.LLM_MAX_TOKENS},
        "tools": [
            {"name": "soil", "optional": False, "internet": False, "input": ["soil_measurements"], "output": "SoilReport"},
            {"name": "knowledge_base", "optional": False, "internet": False, "input": ["crop", "disease"], "output": "Sourced claims"},
            {"name": "weather", "optional": True, "internet": True, "hosts": ["api.open-meteo.com"], "input": ["district"], "output": "WeatherReport"},
            {"name": "research", "optional": True, "internet": True, "hosts": ["www.ebi.ac.uk"], "input": ["crop", "disease"], "output": "ResearchCandidate list, never advice"},
            {"name": "source_check", "optional": True, "internet": True, "hosts": ["Hosts in the source register only"], "input": ["source ids"], "output": "OPENS, NOT_FOUND or NOT_REACHED"}],
        "answer_of_the_language_model": planner._schema(["<claim id>"])}


def contract():
    return {"advisory-openapi.json": get_openapi(title="Smart Crop Health: agricultural advisory (research, off by default)", version="2.0", routes=advisory_router.routes),
            "advisory-examples.json": examples(), "advisory-tools.json": tools()}


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    for file_name, content in contract().items():
        with open(os.path.join(FOLDER, file_name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(file_name)
