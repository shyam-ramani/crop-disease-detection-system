"""Environmental assessment. Order: check every reading, sum up the quality, describe only what is valid and has evidence.

It runs no model, calls no other engine and stores nothing. A disease risk score is a separate piece of work (Phase 7), which may
read this response; nothing here may depend on it.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.core.config import settings
from app.schemas.environment import (
    EnvironmentalAssessmentRequest, EnvironmentalAssessmentResponse, Interpretation, Notice, ReadingIssue, ReadingQuality,
    ReadingRecord,
)
from app.services.claims import proof
from app.services.environmental_intelligence import quality, rules
from app.services.environmental_intelligence.parameters import PARAMETERS
from app.services.knowledge import KnowledgeBase

ENGINE_VERSION = "1.0.0"
_NAMESPACE = uuid.UUID("0c7a3f52-91de-4b8e-8a35-6de0b1f4c2a9")  # fixed, so the same input gives the same id
_REGION = "gujarat"

WARNINGS = {
    "SIMULATED_DATA": "The readings are simulated. They are not measurements from a real field.",
    "MANUAL_DATA": "The readings were entered by hand.",
    "MESSAGE_TIME_IN_FUTURE": "The time of the message is in the future. Check the clock of the device.",
    "RECEIVED_TIME_IN_FUTURE": "The time of arrival is in the future, so the time since arrival is not known.",
    "RECEIVED_BEFORE_SENT": "The message seems to have arrived before it was sent. Check the clocks.",
    "SEVERAL_SENSORS": "More than one sensor measured the same parameter. Each one is judged alone. No average is made.",
    "STATE_NOT_GIVEN": "The state is not given. The sources cover India including Gujarat and may not fit other places.",
    "REGION_NOT_COVERED": "The evidence was reviewed for Gujarat only, so nothing is said about conditions in another state.",
    "KNOWLEDGE_UNAVAILABLE": "The knowledge base is not available. The readings were checked, but nothing is said about them.",
    "EVIDENCE_IDS_ARE_NOT_FINDINGS": "An evidence ID can hold the name of a disease, because that is where the source text is filed. "
                                     "It does not mean that the disease is present or likely.",
}
LIMITATIONS = [
    "This describes air and soil only. It does not say whether a disease is present or likely, and it gives no advice.",
    "No expert has approved these rules, and no real field reading was used to test them.",
    "The device, the farm and the sensors were not verified. The service that receives the data must do that.",
    "Air temperature, soil moisture, light and leaf wetness have no usable evidence and are not described. Neither is the "
    "humidity for groundnut. The crop stage is recorded but not used.",
]


def _with_status(items: List[quality.Checked], status: str) -> List[str]:
    """Counts every issue of a current reading, so one reading can put its parameter on more than one list."""
    names = {i.reading.parameter for i in items if i.is_current and any(quality.ISSUES[c][0] == status for c in i.codes)}
    return [p for p in PARAMETERS if p in names]


def _warnings(request: EnvironmentalAssessmentRequest, items: List[quality.Checked], now: datetime, tolerance: float) -> List[str]:
    late = lambda a, b: a is not None and b is not None and (a - b).total_seconds() > tolerance  # noqa: E731
    sensors: Dict[str, set] = {}
    for item in items:
        sensors.setdefault(item.reading.parameter, set()).add(item.reading.sensor_id)
    found = {
        "SIMULATED_DATA": request.data_origin == "SIMULATED",
        "MANUAL_DATA": request.data_origin == "MANUAL",
        "MESSAGE_TIME_IN_FUTURE": late(request.timestamp, now),
        "RECEIVED_TIME_IN_FUTURE": late(request.received_at, now),
        "RECEIVED_BEFORE_SENT": late(request.timestamp, request.received_at),
        "SEVERAL_SENSORS": any(len(s) > 1 for s in sensors.values()),
    }
    return [code for code, true in found.items() if true]


def assess(kb: Optional[KnowledgeBase], request: EnvironmentalAssessmentRequest, now: Optional[datetime] = None,
           max_age_seconds: Optional[Dict[str, float]] = None, tolerance: Optional[float] = None) -> EnvironmentalAssessmentResponse:
    now = now or datetime.now(timezone.utc)
    tolerance = settings.sensor_clock_tolerance_seconds if tolerance is None else tolerance
    items = quality.check(request, now, max_age_seconds or settings.sensor_max_age_seconds, tolerance)
    usable = [i for i in items if i.usable]
    warnings = _warnings(request, items, now, tolerance)

    state = ((request.location and request.location.state) or "").strip().casefold()
    covered = state in ("", _REGION)
    warnings += ["STATE_NOT_GIVEN"] if not state else [] if covered else ["REGION_NOT_COVERED"]
    warnings += ["KNOWLEDGE_UNAVAILABLE"] if kb is None else []

    results, claims = [], {}
    for name in PARAMETERS:
        mine = [i for i in usable if i.reading.parameter == name]
        for item in mine:
            result, support = rules.describe(kb, request.crop, item, covered)
            results.append(result)
            claims.update({c.claim_id: c for c in support})
        if not mine:
            causes = {i.status for i in items if i.is_current and i.reading.parameter == name} or {"MISSING"}
            results.append(Interpretation(parameters=[name], crop=request.crop, status="NOT_ASSESSED",
                                          interpretation=rules.NO_USABLE_READING, reasons=sorted(causes)))
    described = any(r.status == "DESCRIBED" for r in results)
    warnings += ["EVIDENCE_IDS_ARE_NOT_FINDINGS"] if claims else []

    current = [i for i in items if i.is_current and i.reading.parameter in PARAMETERS]
    missing = [p for p in PARAMETERS if all(i.status == "MISSING" for i in current if i.reading.parameter == p)]
    complete = not missing and all(i.status == "VALID" for i in current)
    response = EnvironmentalAssessmentResponse(
        assessment_id="", device_id=request.device_id, farm_id=request.farm_id, field_id=request.field_id, crop=request.crop,
        crop_stage=request.crop_stage, data_origin=request.data_origin, location=request.location,
        message_timestamp=request.timestamp, received_at=request.received_at, assessment_timestamp=now,
        data_quality_status="COMPLETE" if complete else "PARTIAL" if usable else "NOT_USABLE",
        interpretation_possible=described,
        interpretation_blockers=[] if described else sorted({c for r in results for c in r.reasons}),
        sensor_readings=[ReadingRecord(
            reading_index=i.index, value=i.value, measured_at=i.measured_at,
            **i.reading.model_dump(include={"parameter", "unit", "measurement_type", "sensor_id", "sensor_model", "calibration_status"}),
        ) for i in items],
        sensor_quality=[ReadingQuality(
            reading_index=i.index, parameter=i.reading.parameter, sensor_id=i.reading.sensor_id, status=i.status,
            issues=[ReadingIssue(code=c, status=quality.ISSUES[c][0], message=quality.ISSUES[c][1]) for c in i.codes],
            is_current=i.is_current, usable_for_interpretation=i.usable, seconds_since_measurement=i.age,
            seconds_since_ingestion=i.since_ingestion, reporting_delay_seconds=i.delay, maximum_age_seconds=i.maximum_age,
        ) for i in items],
        missing_parameters=missing, stale_parameters=_with_status(items, "STALE"),
        suspicious_parameters=_with_status(items, "SUSPICIOUS"), invalid_parameters=_with_status(items, "INVALID"),
        uncalibrated_parameters=_with_status(items, "UNCALIBRATED"),
        unsupported_parameters=sorted({i.reading.parameter for i in items} - set(PARAMETERS)),
        environmental_interpretation=results, evidence=[] if kb is None else [proof(kb, c) for c in claims.values()],
        warnings=[Notice(code=c, message=WARNINGS[c]) for c in warnings], limitations=LIMITATIONS,
        knowledge_base_version=kb and kb.index["kb_version"], engine_version=ENGINE_VERSION)
    # Ages change every second, so they do not belong to the identity of the result.
    ages = {"seconds_since_measurement", "seconds_since_ingestion"}
    facts = response.model_dump(mode="json", exclude={"assessment_id": True, "assessment_timestamp": True,
                                                      "sensor_quality": {"__all__": ages}})
    response.assessment_id = uuid.uuid5(_NAMESPACE, json.dumps(facts, sort_keys=True)).hex
    return response
