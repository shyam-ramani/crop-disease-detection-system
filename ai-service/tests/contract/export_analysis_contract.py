"""Writes the contract of the two research addresses: schema and examples. Separate from the agreed contract of Phase 10.

    .\\venv\\Scripts\\python.exe tests\\contract\\export_analysis_contract.py

The examples come from the service's own steps with MADE-UP model answers and generated pictures. No farm, no plant, no diagnosis.
"""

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

import numpy as np
import synthetic
from fastapi.openapi.utils import get_openapi
from PIL import ImageEnhance

from app.api.analysis_routes import analysis_router
from app.core.config import Settings
from app.schemas.observation import Observation
from app.services.image_analysis import localization, orchestrator
from app.services.image_analysis.progression import compare
from app.services.quality import load_quality_config

FOLDER = os.path.join(_SERVICE, "..", "docs", "advanced-ai", "contracts")
NOW = datetime(2026, 12, 27, 6, 0, tzinfo=timezone.utc)


class _Look:
    def __init__(self, energy):
        self.energy = energy

    def heat_map(self, _name):
        heat = np.zeros((7, 7))
        heat[2:4, 3:5] = 1.0
        return heat


def _analysis(crop_seen, second, energy=9.0, image=None, scores=(0.91, 0.05, 0.02)):
    classes = synthetic.read_json(Settings().model_registry_path)["models"]["cotton"]["class_names"]
    names = ["bacterial_blight", *(c for c in classes if c != "bacterial_blight")][:3]
    first = {"predicted_class": names[0], "confidence": scores[0], "low_confidence": scores[0] < 0.7,
             "top_3": [{"class": n, "confidence": s} for n, s in zip(names, scores)]}
    predictor = SimpleNamespace(class_names=classes, predict=lambda *_a, **_k: first)
    models = SimpleNamespace(
        crop_signal=crop_seen and SimpleNamespace(version="e5b2_weighted_calibrated_v2", look=lambda _: {"predicted_class": crop_seen, "confidence": 0.97}),
        second={"cotton": SimpleNamespace(version="cotton_resnet18@baseline", predict=lambda _: {"class": second, "confidence": 0.93})})
    real, localization.Look = localization.Look, lambda *_: _Look(energy)
    try:
        answer = orchestrator.analyse(predictor, "1.0.0", models, load_quality_config(Settings().reliability_artifacts_dir), None,
                                      image or synthetic.textured_image(), "cotton", now=NOW, prediction_id="0" * 31 + "1").model_dump(mode="json", by_alias=True)
    finally:
        localization.Look = real
    answer.update(analysis_id="0" * 31 + "2", inference_time_ms=230.0)
    for step in answer["trace"]:
        step["duration_ms"] = 0.0 if step["status"] == "SKIPPED" else 25.0
    if answer["research_case"]:
        answer["research_case"]["case_id"] = "0" * 31 + "3"
    return answer


def _comparison(before, plant="plant-1"):
    def seen(day, plant_id):
        return Observation(observation_id=f"obs-{day}", plant_id=plant_id, farm_id="farm-1", crop="cotton",
                           observed_at=f"2026-10-{day:02d}T06:00:00Z", model_version="cotton_efficientnet_b0@1.0.0")
    photo = synthetic.textured_image()
    answer = compare(seen(8, "plant-1"), photo, seen(1, plant) if before else None, before, load_quality_config(Settings().reliability_artifacts_dir))
    return {**answer.model_dump(mode="json"), "comparison_id": "0" * 31 + "4", "duration_ms": 90.0}


def examples():
    dark = ImageEnhance.Brightness(synthetic.textured_image()).enhance(0.2)
    analysis = "multipart/form-data: file, crop=cotton"
    compared = "multipart/form-data: current, current_observation, previous, previous_observation"
    rows = [
        ("accepted_by_all_checks", _analysis("cotton_leaf", "bacterial_blight")),
        ("second_model_disagrees", _analysis("cotton_leaf", "fusarium_wilt")),
        ("not_recognised_as_plant", _analysis("non_plant", "bacterial_blight", energy=2.0)),
        ("possible_unknown_disease", _analysis("cotton_leaf", "bacterial_blight", energy=2.0)),
        ("photo_too_dark", _analysis("cotton_leaf", "bacterial_blight", image=dark)),
        ("two_classes_close", _analysis("cotton_leaf", "bacterial_blight", scores=(0.48, 0.44, 0.03))),
        ("crop_check_missing", _analysis(None, "bacterial_blight")),
    ]
    out = [{"name": n, "method": "POST", "path": "/v1/image-analyses", "request": analysis, "status": 200, "response": r} for n, r in rows]
    for name, answer in (("no_earlier_photo", _comparison(None)), ("same_plant_no_change", _comparison(synthetic.textured_image())),
                         ("other_plant", _comparison(synthetic.textured_image(), "plant-2")), ("photos_do_not_match", _comparison(synthetic.non_plant_image()))):
        out.append({"name": name, "method": "POST", "path": "/v1/observation-comparisons", "request": compared, "status": 200, "response": answer})
    return out


def contract():
    return {
        "analysis-openapi.json": get_openapi(title="Smart Crop Health: advanced analysis (research, off by default)", version="1.0", routes=analysis_router.routes),
        "analysis-examples.json": {"note": "MADE-UP model answers and generated pictures. Not approved for farmers.", "examples": examples()},
    }


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    for file_name, content in contract().items():
        with open(os.path.join(FOLDER, file_name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(file_name)
