"""Judges every reading on its own: can it be right, is it recent, and may it be interpreted?

Nothing is repaired, filled in or converted. There is no rule for sudden changes, because no source gives a safe limit.
"""

import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.schemas.environment import EnvironmentalAssessmentRequest, SensorReading, parse_utc
from app.services.environmental_intelligence.parameters import PARAMETERS

# The most serious status comes first.
_ORDER = ("MISSING", "INVALID", "STALE", "SUSPICIOUS", "UNCALIBRATED")

# code: (status it leads to, message). None means a note that changes nothing.
ISSUES = {
    "NO_VALUE": ("MISSING", "The sensor gave no value."),
    "UNSUPPORTED_PARAMETER": ("INVALID", "This is not one of the six supported parameters."),
    "SENSOR_ERROR": ("INVALID", "The sensor or the device reported a fault."),
    "NOT_A_NUMBER": ("INVALID", "The value is not a number."),
    "NOT_FINITE": ("INVALID", "The value is not a finite number."),
    "NO_MEASUREMENT_TYPE": ("INVALID", "The measurement type is missing, so the meaning of the value is not known."),
    "UNSUPPORTED_MEASUREMENT_TYPE": ("INVALID", "This measurement type is not supported for this parameter."),
    "NO_UNIT": ("INVALID", "The unit is missing. It is never guessed."),
    "UNSUPPORTED_UNIT": ("INVALID", "This unit does not belong to this measurement type. Values are not converted."),
    "PHYSICALLY_IMPOSSIBLE": ("INVALID", "The value is outside what is possible for this measurement in a field."),
    "INVALID_TIMESTAMP": ("INVALID", "The time of the measurement cannot be read, or its time zone is missing."),
    "FUTURE_TIMESTAMP": ("INVALID", "The time of the measurement is in the future."),
    "TOO_OLD": ("STALE", "The measurement is too old to describe the present."),
    "UNUSUAL_VALUE": ("SUSPICIOUS", "The value is possible but unusual. Check the sensor."),
    "CONFLICTING_READINGS": ("SUSPICIOUS", "The same sensor gave different readings for the same moment."),
    "CLOCKS_DISAGREE": ("SUSPICIOUS", "The measurement is later than the message that carries it. Check the clock of the device."),
    "RAW_SIGNAL": ("UNCALIBRATED", "This is a bare sensor signal. It is not an amount of water or wetness."),
    "NOT_CALIBRATED": ("UNCALIBRATED", "The sensor is not calibrated, or its calibration has expired."),
    "CALIBRATION_UNKNOWN": ("UNCALIBRATED", "It is not known whether the sensor is calibrated."),
    "MESSAGE_TIME_USED": (None, "The reading has no time of its own. The time of the message was used."),
    "OUT_OF_ORDER": (None, "The reading arrived after a newer one of the same sensor. The newer one is used."),
    "DUPLICATE_READING": (None, "The same reading was sent twice. The copy is ignored."),
}


@dataclass
class Checked:
    index: int
    reading: SensorReading
    value: Optional[float] = None
    measured_at: Optional[datetime] = None
    codes: List[str] = field(default_factory=list)
    is_current: bool = False
    age: Optional[int] = None
    since_ingestion: Optional[int] = None
    delay: Optional[int] = None
    maximum_age: Optional[int] = None

    @property
    def status(self) -> str:
        found = {ISSUES[c][0] for c in self.codes}
        return next((s for s in _ORDER if s in found), "VALID")

    @property
    def usable(self) -> bool:
        return self.is_current and self.status == "VALID"

    @property
    def key(self) -> tuple:
        return self.reading.parameter, self.reading.sensor_id


def _number(value: Any) -> tuple:
    if value is None:
        return None, "NO_VALUE"
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, "NOT_A_NUMBER"  # a number sent as text is refused too: guessing hides a broken sender
    try:
        number = float(value)
    except OverflowError:
        return None, "NOT_FINITE"
    return (number, None) if math.isfinite(number) else (None, "NOT_FINITE")


def _check_value(item: Checked) -> None:
    reading = item.reading
    item.value, problem = _number(reading.value)
    if problem:
        item.codes.append(problem)
    if reading.quality.error_flag:
        item.codes.append("SENSOR_ERROR")
    kinds = PARAMETERS.get(reading.parameter)
    if kinds is None:
        item.codes.append("UNSUPPORTED_PARAMETER")
        return
    measure = kinds.get(reading.measurement_type)
    if measure is None:
        item.codes.append("UNSUPPORTED_MEASUREMENT_TYPE" if reading.measurement_type else "NO_MEASUREMENT_TYPE")
    elif reading.unit != measure.unit:
        item.codes.append("UNSUPPORTED_UNIT" if reading.unit else "NO_UNIT")
    elif item.value is not None:
        above = lambda limit: limit is not None and item.value > limit  # noqa: E731
        if item.value < measure.lowest or above(measure.highest):
            item.codes.append("PHYSICALLY_IMPOSSIBLE")
        elif above(measure.check_above) or (measure.check_below is not None and item.value < measure.check_below):
            item.codes.append("UNUSUAL_VALUE")
    if measure is not None and measure.raw:
        item.codes.append("RAW_SIGNAL")
    elif reading.calibration_status == "UNKNOWN":
        item.codes.append("CALIBRATION_UNKNOWN")
    elif reading.calibration_status in ("UNCALIBRATED", "EXPIRED"):
        item.codes.append("NOT_CALIBRATED")


def _check_time(item: Checked, request: EnvironmentalAssessmentRequest, now: datetime, max_age: Dict[str, float], tolerance: float) -> None:
    if item.reading.measured_at is None:
        moment = request.timestamp
        item.codes.append("MESSAGE_TIME_USED")
    else:
        try:
            moment = parse_utc(item.reading.measured_at)
        except ValueError:
            item.codes.append("INVALID_TIMESTAMP")
            return
    item.measured_at = moment
    if (moment - now).total_seconds() > tolerance:
        item.codes.append("FUTURE_TIMESTAMP")
        return
    carriers = [t for t in (request.timestamp, request.received_at) if t is not None]
    if any((moment - t).total_seconds() > tolerance for t in carriers):
        item.codes.append("CLOCKS_DISAGREE")
    age = (now - moment).total_seconds()
    item.age = max(0, int(age))
    if request.received_at is not None:
        item.delay = max(0, int((request.received_at - moment).total_seconds()))
        if (request.received_at - now).total_seconds() <= tolerance:
            item.since_ingestion = max(0, int((now - request.received_at).total_seconds()))
    if item.reading.parameter in max_age:
        item.maximum_age = int(max_age[item.reading.parameter])
        if age > max_age[item.reading.parameter]:
            item.codes.append("TOO_OLD")


def _facts(item: Checked) -> tuple:
    return item.value, item.reading.model_dump(exclude={"value", "measured_at"})


def _compare(items: List[Checked]) -> None:
    """Finds copies, contradictions and late arrivals among the readings of one sensor, and marks the current ones."""
    placed: Dict[datetime, List[Checked]] = defaultdict(list)
    latest = None
    for item in items:
        if item.measured_at is None or "FUTURE_TIMESTAMP" in item.codes:
            item.is_current = True  # nobody can say that a newer reading exists, so the problem stays in view
            continue
        if latest is not None and item.measured_at < latest:
            item.codes.append("OUT_OF_ORDER")
        latest = item.measured_at if latest is None else max(latest, item.measured_at)
        placed[item.measured_at].append(item)
    for moment, same in placed.items():
        originals: List[Checked] = []
        for item in same:
            if any(_facts(item) == _facts(o) for o in originals):
                item.codes.append("DUPLICATE_READING")
            else:
                originals.append(item)
        for item in originals:
            item.is_current = moment == latest
            if len(originals) > 1:
                item.codes.append("CONFLICTING_READINGS")


def check(request: EnvironmentalAssessmentRequest, now: datetime, max_age_seconds: Dict[str, float], tolerance: float) -> List[Checked]:
    items = [Checked(n, r) for n, r in enumerate(request.readings)]
    groups: Dict[tuple, List[Checked]] = defaultdict(list)
    for item in items:
        _check_value(item)
        _check_time(item, request, now, max_age_seconds, tolerance)
        groups[item.key].append(item)
    for group in groups.values():
        _compare(group)
    return items
