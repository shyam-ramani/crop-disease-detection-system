"""Sorts soil values by where they come from. It fills no gap, rates nothing as low or high, and works out no quantity."""

from datetime import date
from typing import Dict, List, Set, Tuple

from app.schemas.advisory import FarmContext, SoilMeasurement, SoilReport, SoilValue
from app.services.agentic_advisory.configuration import SENSOR_MAX_AGE_DAYS, SOIL_TEST_MAX_AGE_DAYS

# Only says which numbers are possible at all, not which are good.
_POSSIBLE: Dict[str, Dict[str, Tuple[float, float]]] = {
    "ph": {"ph": (0, 14)}, "organic_carbon": {"percent": (0, 100)}, "moisture": {"percent": (0, 100)},
    **{name: {"kg_per_ha": (0, 10_000)} for name in ("nitrogen", "phosphorus", "potassium")}}
_CLASS = {"LAB_REPORT": "MEASURED_FARM_DATA", "SOIL_HEALTH_CARD": "MEASURED_FARM_DATA", "SENSOR": "MEASURED_FARM_DATA",
          "SIMULATED": "MISSING", "FARMER_REPORTED": "FARMER_REPORTED", "DISTRICT_ESTIMATE": "DISTRICT_ESTIMATE"}
_ORDER = list(_CLASS)
# Two results may differ a little. Beyond this share they count as a conflict (pH: beyond half a unit).
_TOLERANCE = 0.25


def _problems(item: SoilMeasurement, today: date) -> List[str]:
    found = []
    limits = _POSSIBLE[item.parameter].get(item.unit)
    if limits is None:
        found.append("WRONG_UNIT")
    elif not limits[0] <= item.value <= limits[1]:
        found.append("OUT_OF_RANGE")
    if item.source == "SIMULATED":
        found.append("SIMULATED")
    if _CLASS[item.source] != "MEASURED_FARM_DATA" and item.source != "SIMULATED":
        found.append("NOT_MEASURED_ON_FARM")
    if item.measured_on is None:
        found.append("DATE_MISSING")
    elif item.measured_on > today:
        found.append("DATE_IN_FUTURE")
    elif (today - item.measured_on).days > (SENSOR_MAX_AGE_DAYS if item.source == "SENSOR" or item.parameter == "moisture" else SOIL_TEST_MAX_AGE_DAYS):
        found.append("STALE")
    return found


def _differ(parameter: str, a: float, b: float) -> bool:
    return abs(a - b) > (0.5 if parameter == "ph" else _TOLERANCE * max(abs(a), abs(b)))


def _pick(parameter: str, items: List[SoilMeasurement], today: date) -> SoilValue:
    if not items:
        return SoilValue(parameter=parameter, data_class="MISSING", usable=False, problems=["MISSING"])
    checked = [(i, _problems(i, today)) for i in items]
    # Best first: no problem, then the better kind of source, then the newest.
    checked.sort(key=lambda c: (bool(c[1]), _ORDER.index(c[0].source), -(c[0].measured_on or date.min).toordinal()))
    best, problems = checked[0]
    # Every believable value counts here, so that a farmer's own contradicting report is not hidden.
    believable = [i for i, p in checked if not {"WRONG_UNIT", "OUT_OF_RANGE", "SIMULATED", "DATE_IN_FUTURE", "STALE"} & set(p) and i.source != "DISTRICT_ESTIMATE"]
    if any(_differ(parameter, best.value, other.value) for other in believable if other is not best and best in believable):
        problems = [*problems, "CONFLICTING"]
    bad = {"WRONG_UNIT", "OUT_OF_RANGE", "SIMULATED"} & set(problems)
    return SoilValue(parameter=parameter, data_class="MISSING" if bad else _CLASS[best.source], value=None if bad else best.value,
                     unit=None if bad else best.unit, source=best.source, measured_on=best.measured_on, usable=not problems, problems=problems)


def assess(farm: FarmContext, today: date) -> SoilReport:
    return SoilReport(soil_type=farm.soil_type, values=[
        _pick(p, [m for m in farm.soil_measurements if m.parameter == p], today) for p in _POSSIBLE])


def usable(report: SoilReport) -> Set[str]:
    return {v.parameter for v in report.values if v.usable}
