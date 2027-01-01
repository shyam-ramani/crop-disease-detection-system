"""Runs the steps in one fixed order, with a time limit and a trace. No step can call another one, so there are no loops.

If V1 or the file check fails, the request fails. If any other step fails or is missing, the result is held back.
"""

import logging
import math
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from PIL import Image

from app.core.decision import decide, quality_problem
from app.core.label_safety import safety_fields
from app.schemas.environment import EnvironmentalAssessmentRequest
from app.schemas.image_analysis import (
    CropIdentification, DiseaseAnalysis, EnvironmentalContext, ImageAnalysis, ImageAnalysisResponse, Localization, MultiDisease, Pictures,
    ResearchCase, SecondOpinion, TraceStep, UnknownAnalysis,
)
from app.services.environmental_intelligence.engine import assess as assess_environment
from app.services.execution import InvalidModelOutput
from app.services.image_analysis import enhancement, localization, quality, verification
from app.services.image_analysis.models import AnalysisModels
from app.services.quality import quality_warnings
from app.utils.artifacts import is_out_of_memory

logger = logging.getLogger("ai_service.analysis")
PIPELINE_VERSION = "image-analysis@0.1.0"
_FROM = 0.70  # V1's own limit, not a new one
LIMITATIONS = [
    "RESEARCH_ONLY_NOT_VALIDATED_IN_THE_FIELD", "NO_EXPERT_CHECKED_THIS_RESULT", "CROP_IS_NOT_CONFIRMED",
    "PEOPLE_ANIMALS_VEHICLES_BUILDINGS_AND_SOIL_ARE_NOT_RECOGNISED_AS_SUCH", "HEAT_MAP_IS_NO_OUTLINE_OF_A_SYMPTOM",
    "ONLY_ONE_DISEASE_CAN_BE_NAMED", "AGREEMENT_OF_TWO_MODELS_IS_NO_CONFIRMATION", "ENVIRONMENT_IS_NOT_USED_FOR_THE_DIAGNOSIS",
]


class NotAvailable(Exception):
    """The step cannot run here, for example because its model is missing."""


class _Steps:
    def __init__(self, deadline: float):
        self.trace: List[TraceStep] = []
        self.reasons: List[str] = []
        self._deadline = deadline

    def run(self, name: str, func: Callable[[], Tuple[Any, List[str]]], otherwise: Any = None, required: bool = False) -> Any:
        """func returns (result, reasons to hold back)."""
        t0 = time.perf_counter()
        if time.monotonic() > self._deadline:  # the client has its 504 already, so stop working
            raise TimeoutError
        result, reasons, status = otherwise, [], "COMPLETED"
        try:
            result, reasons = func()
        except NotAvailable:
            status, reasons = "NOT_AVAILABLE", ["CHECK_MISSING"]
        except Exception as exc:
            if required or is_out_of_memory(exc):
                raise
            logger.exception("analysis_step_failed step=%s", name)
            status, reasons = "FAILED", ["CHECK_MISSING"]
        self.reasons += reasons
        self._add(name, status, reasons, t0)
        return result

    def skip(self, name: str) -> None:
        self._add(name, "SKIPPED", [], time.perf_counter())

    def _add(self, name, status, reasons, t0):
        self.trace.append(TraceStep(step=name, status=status, reasons=reasons, duration_ms=round((time.perf_counter() - t0) * 1000, 2)))


def _crop_signal(models: AnalysisModels, rgb: Image.Image, crop: str) -> Tuple[CropIdentification, List[str]]:
    if models.crop_signal is None:
        raise NotAvailable
    seen = models.crop_signal.look(rgb)
    found = seen["predicted_class"]
    status = {"uncertain": "UNCERTAIN", "non_plant": "SIGNAL_NON_PLANT", f"{crop}_leaf": "SIGNAL_MATCHES",
              "other_crop_leaf": "SIGNAL_OTHER_CROP"}.get(found, "SIGNAL_OTHER_SUPPORTED_CROP")
    reason = verification.CROP_CONFLICTS.get(status)
    return (CropIdentification(crop=crop, status=status, signal_confidence=round(min(seen["confidence"], 1.0), 4)), [reason] if reason else [])


def _second(models: AnalysisModels, rgb: Image.Image, crop: str, first: str) -> Tuple[SecondOpinion, List[str]]:
    model = models.second.get(crop)
    if model is None:
        raise NotAvailable
    answer = model.predict(rgb)
    if answer["confidence"] < _FROM:
        status, reasons = "SECOND_MODEL_UNSURE", ["SECOND_MODEL_UNSURE"]
    elif answer["class"] != first:
        status, reasons = "DISAGREES", ["SECOND_MODEL_DISAGREES"]
    else:
        status, reasons = "AGREES", []
    return SecondOpinion(status=status, predicted_class=answer["class"], confidence=answer["confidence"], model_version=model.version), reasons


def _enhanced(predictor, rgb, indicators, first) -> Tuple[Any, List[str]]:
    noisy = any(i.name == "noise" and i.status == "NOTE" for i in indicators)
    copy, steps = enhancement.enhance(rgb, noisy)
    if not steps:
        return (None, [], "NOT_NEEDED"), []
    again = predictor.predict(copy)
    # The same class, but on the other side of V1's limit, is also a different answer.
    same = again["predicted_class"] == first["predicted_class"] and again["low_confidence"] == first["low_confidence"]
    return (copy, steps, "SAME_RESULT" if same else "DIFFERENT_RESULT"), [] if same else ["ENHANCED_COPY_DIFFERS"]


def _environment(kb, message: Optional[Dict[str, Any]], crop: str) -> Tuple[EnvironmentalContext, List[str]]:
    """Never a reason to hold back or to accept: weather and soil prove no disease."""
    if message is None:
        return EnvironmentalContext(status="NOT_PROVIDED"), []
    try:
        request = EnvironmentalAssessmentRequest(**message)
        if request.crop != crop:
            raise ValueError("The message belongs to another crop.")
    except (TypeError, ValueError):
        return EnvironmentalContext(status="INVALID"), []
    result = assess_environment(kb, request)
    return EnvironmentalContext(status="AVAILABLE", source=result.data_origin, assessment=result.model_dump(mode="json")), []


def analyse(predictor, v1_version: str, models: AnalysisModels, quality_cfg: Dict[str, Any], kb, rgb: Image.Image, crop: str,
            environment: Optional[Dict[str, Any]] = None, want_pictures: bool = False, deadline: float = float("inf"),
            prediction_id: Optional[str] = None, now: Optional[datetime] = None) -> ImageAnalysisResponse:
    start = time.perf_counter()
    steps = _Steps(deadline)

    indicators = steps.run(
        "image_quality",
        lambda: quality.assess_with_reasons(rgb, crop, quality_cfg),
        required=True,
    )
    warnings = quality_warnings(rgb, crop, quality_cfg)  # the reasons themselves come from V1's own rule below

    def primary():
        answer = predictor.predict(rgb, top_k=3, use_temperature=True)
        if any(t["class"] not in predictor.class_names for t in answer["top_3"]):
            raise InvalidModelOutput("The predictor returned a class it was not trained on.")
        return answer, []

    first = steps.run("disease_classification", primary, required=True)
    label = first["predicted_class"]
    safety = safety_fields(crop, label)
    v1 = decide(first["top_3"], first["low_confidence"], warnings, bool(safety))
    if safety:
        v1["advisory_message"] = " ".join([safety["advisory_message"], *([quality_problem(warnings)] if warnings else [])])

    crop_result = steps.run("crop_identification", lambda: _crop_signal(models, rgb, crop), CropIdentification(crop=crop, status="NOT_CHECKED"))
    unusual_light = bool(warnings) or any(i.status == "NOTE" and i.name in ("contrast", "noise") for i in indicators)
    copy, copy_steps, copy_result = None, [], "NOT_NEEDED"
    if unusual_light:
        copy, copy_steps, copy_result = steps.run(
            "image_enhancement", lambda: _enhanced(predictor, rgb, indicators, first), (None, [], "NOT_AVAILABLE"))
    else:
        steps.skip("image_enhancement")

    looked = {}

    def familiar():
        looked["at"] = look = localization.Look(predictor, rgb)
        found = {"score": look.energy, "limit": quality.LIMITS["familiarity"]["min"][crop]}
        if not math.isfinite(look.energy):
            raise InvalidModelOutput("The score is not finite.")
        return found, ["UNFAMILIAR_PHOTO"] if found["score"] < found["limit"] else []

    familiarity = steps.run("unknown_detection", familiar)

    def locate():
        if "at" not in looked:
            raise NotAvailable
        close = "TWO_CLASSES_CLOSE" in v1["decision_reasons"]
        # "Healthy" has no symptom, so a map would only invite a wrong reading.
        names = [t["class"] for t in first["top_3"][:2 if close else 1] if t["class"] != "healthy"]
        return {n: looked["at"].heat_map(n) for n in names}, []

    heat = steps.run("disease_localization", locate, {})
    maps = list(heat.values())
    multi = MultiDisease(more_than_one_possible="TWO_CLASSES_CLOSE" in v1["decision_reasons"],
                         same_region=localization.overlap(*maps) if len(maps) == 2 else None)

    context = steps.run("environmental_context", lambda: _environment(kb, environment, crop), EnvironmentalContext(status="NOT_AVAILABLE"))
    if steps.trace[-1].status == "FAILED":  # supporting information only, so its failure does not change the result
        steps.reasons.pop()
        steps.trace[-1].reasons = []
    second = steps.run("second_opinion", lambda: _second(models, rgb, crop, label), SecondOpinion(status="NOT_AVAILABLE"))

    final = verification.verify(v1["prediction_status"], v1["decision_reasons"], v1["advisory_message"], v1["displayable_class"], steps.reasons)
    is_familiar = None if familiarity is None else familiarity["score"] >= familiarity["limit"]
    kind = verification.category(bool(warnings), crop_result.status, is_familiar, final["prediction_status"], label)
    t0 = time.perf_counter()
    pictures = None
    if want_pictures:
        pictures = Pictures(enhanced=localization.picture(copy) if copy is not None else None,
                            heat_map=localization.picture(localization.overlay(rgb, maps[0])) if maps and maps[0].any() else None)
    versions = {"pipeline": PIPELINE_VERSION, "disease": f"{crop}_efficientnet_b0@{v1_version}"}
    for name, part in (("crop_signal", models.crop_signal), ("second_opinion", models.second.get(crop))):
        if part is not None:
            versions[name] = part.version
    case = None
    if kind not in ("HEALTHY_PLANT", "KNOWN_DISEASE"):
        case = ResearchCase(
            case_id=uuid.uuid4().hex, created_at=now or datetime.now(timezone.utc), crop=crop, category=kind, reasons=final["decision_reasons"],
            crop_status=crop_result.status, quality_status="RECAPTURE_REQUIRED" if warnings else "ACCEPTABLE",
            model_outputs={"top_3": first["top_3"], "second_class": second.predicted_class, "familiarity": familiarity, "versions": versions})
    steps._add("verification", "COMPLETED", [], t0)

    image_type = {"SIGNAL_NON_PLANT": "NON_PLANT_OBJECT", "SIGNAL_OTHER_CROP": "OTHER_CROP"}.get(crop_result.status, "UNKNOWN")
    return ImageAnalysisResponse(
        **final, confidence_margin=v1["confidence_margin"], analysis_id=uuid.uuid4().hex, prediction_id=prediction_id or uuid.uuid4().hex,
        image_analysis=ImageAnalysis(
            image_type=image_type, quality_status="RECAPTURE_REQUIRED" if warnings else "ACCEPTABLE", quality_indicators=indicators,
            enhancement_applied=bool(copy_steps), enhancement_steps=copy_steps, enhanced_result=copy_result),
        crop_identification=crop_result,
        disease_analysis=DiseaseAnalysis(
            predicted_class=label, candidates=first["top_3"], multi_disease=multi,
            localization=[Localization(class_name=n, model_version=versions["disease"], grid=list(h.shape), regions=localization.regions(h))
                          for n, h in heat.items() if h.any()],
            unknown=UnknownAnalysis(
                category=kind, score=None if familiarity is None else round(familiarity["score"], 4),
                limit=None if familiarity is None else round(familiarity["limit"], 4),
                familiarity="NOT_AVAILABLE" if is_familiar is None else "LIKE_TRAINING_PHOTOS" if is_familiar else "UNLIKE_TRAINING_PHOTOS")),
        environmental_context=context, second_opinion=second, research_case=case, pictures=pictures, model_versions=versions,
        limitations=LIMITATIONS, trace=steps.trace, inference_time_ms=round((time.perf_counter() - start) * 1000, 2))
