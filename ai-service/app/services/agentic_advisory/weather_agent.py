"""Weather for a district, as context only. It is never proof of a disease and never raises a risk level.

A provider can be replaced: it needs a name, an attribution, and fetch(latitude, longitude, deadline) that returns the answer in
the form of Open-Meteo. No key and no farm detail is sent, only the rounded position of the main town of the district.
"""

import json
import math
import os
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Protocol
from urllib.parse import urlencode

from app.schemas.advisory import WeatherReport, WeatherValue
from app.services.agentic_advisory import safe_http
from app.services.agentic_advisory.configuration import WEATHER_CACHE_SECONDS, WEATHER_MAX_AGE_SECONDS
from app.services.agentic_advisory.limits import RateLimiter, TtlCache

with open(os.path.join(os.path.dirname(__file__), "data", "gujarat_districts.json"), encoding="utf-8") as _f:
    _PLACES = json.load(_f)
DISTRICTS: Dict[str, str] = {name.casefold(): d for d, row in _PLACES["districts"].items() for name in (d, *row["aliases"])}
_PAST_DAYS, _NEXT_DAYS = 7, 3
_MAX_DEGREES_AWAY = 0.5

# name in the answer: (our name, our unit, lowest, highest possible)
_CURRENT = {
    "temperature_2m": ("air_temperature", "celsius", -60, 60), "relative_humidity_2m": ("relative_humidity", "percent", 0, 100),
    "precipitation": ("rain_now", "mm", 0, 500), "wind_speed_10m": ("wind_speed", "km_per_h", 0, 400),
    "cloud_cover": ("cloud_cover", "percent", 0, 100)}
_UNITS: Dict[str, Dict[str, Callable[[float], float]]] = {
    "celsius": {"°C": lambda v: v, "°F": lambda v: (v - 32) / 1.8}, "percent": {"%": lambda v: v},
    "mm": {"mm": lambda v: v, "inch": lambda v: v * 25.4},
    "km_per_h": {"km/h": lambda v: v, "m/s": lambda v: v * 3.6, "mp/h": lambda v: v * 1.609344}}


class WeatherError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class Provider(Protocol):
    name: str
    attribution: str

    def fetch(self, latitude: float, longitude: float, deadline: float) -> Any: ...


class OpenMeteo:
    """Free and without a key, but only for non-commercial use: https://open-meteo.com/en/terms (read on 2026-12-27)."""

    name = "open_meteo"
    attribution = "Weather data by Open-Meteo.com, CC BY 4.0"
    hosts: FrozenSet[str] = frozenset({"api.open-meteo.com"})

    def fetch(self, latitude: float, longitude: float, deadline: float) -> Any:
        query = urlencode({"latitude": latitude, "longitude": longitude, "current": ",".join(_CURRENT), "daily": "precipitation_sum",
                           "past_days": _PAST_DAYS, "forecast_days": _NEXT_DAYS + 1, "timezone": "Asia/Kolkata"})
        try:
            return json.loads(safe_http.get(f"https://api.open-meteo.com/v1/forecast?{query}", self.hosts, deadline).body)
        except safe_http.FetchError as exc:
            raise WeatherError(exc.code if exc.code in ("TIMEOUT", "RATE_LIMITED") else "PROVIDER_ERROR") from None
        except (ValueError, RecursionError):
            raise WeatherError("INVALID_RESPONSE") from None


def _number(value: Any) -> Optional[float]:
    good = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    return float(value) if good else None


def _converted(value: Any, unit: Any, ours: str, lowest: float, highest: float) -> Optional[float]:
    number, convert = _number(value), _UNITS[ours].get(unit) if isinstance(unit, str) else None
    if number is None:
        return None
    if convert is None:
        raise WeatherError("INVALID_RESPONSE")  # an unknown unit is never guessed
    number = convert(number)
    if not lowest <= number <= highest:
        raise WeatherError("INVALID_RESPONSE")
    return round(number, 1)


def _rain(days: Dict[date, Optional[float]], wanted: List[date]) -> Optional[float]:
    """None if one day is missing: a gap is not a dry day."""
    values = [days.get(d) for d in wanted]
    return None if None in values else round(sum(values), 1)


def read(raw: Any, provider: Provider, district: str, latitude: float, longitude: float, now: datetime) -> WeatherReport:
    try:
        if abs(raw["latitude"] - latitude) > _MAX_DEGREES_AWAY or abs(raw["longitude"] - longitude) > _MAX_DEGREES_AWAY:
            raise WeatherError("WRONG_LOCATION")
        current, units, daily = raw["current"], raw["current_units"], raw["daily"]
        local = timezone(timedelta(seconds=raw["utc_offset_seconds"]))
        moment = datetime.fromisoformat(current["time"]).replace(tzinfo=local)
        rain = [_converted(v, raw["daily_units"]["precipitation_sum"], "mm", 0, 2000) for v in daily["precipitation_sum"]]
        days = dict(zip((date.fromisoformat(d) for d in daily["time"]), rain, strict=True))
        found = {name: _converted(current.get(key), units.get(key), unit, low, high) for key, (name, unit, low, high) in _CURRENT.items()}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        raise WeatherError("INVALID_RESPONSE") from None
    if abs((now - moment).total_seconds()) > WEATHER_MAX_AGE_SECONDS:
        raise WeatherError("STALE")
    today = moment.date()
    ahead = [today + timedelta(days=n) for n in range(1, _NEXT_DAYS + 1)]
    found["rain_last_7_days"] = _rain(days, [today - timedelta(days=n) for n in range(1, _PAST_DAYS + 1)])
    found["rain_next_3_days"] = _rain(days, ahead)
    unit_of = {name: unit for name, unit, *_ in _CURRENT.values()}
    values = [WeatherValue(name=n, value=v, unit=unit_of.get(n, "mm")) for n, v in found.items() if v is not None]
    if not values:
        raise WeatherError("INVALID_RESPONSE")
    return WeatherReport(provider=provider.name, data_origin="LIVE", district=district, valid_at=moment.astimezone(timezone.utc),
                         retrieved_at=now, forecast_until=ahead[-1] if found["rain_next_3_days"] is not None else None, values=values,
                         missing=[n for n, v in found.items() if v is None], attribution=provider.attribution)


class WeatherAgent:
    def __init__(self, provider: Optional[Provider], calls_per_minute: int = 30) -> None:
        self._provider, self._limit = provider, RateLimiter(calls_per_minute)
        self._cache = TtlCache(WEATHER_CACHE_SECONDS)

    def skip_reason(self, state: Optional[str], district: Optional[str], consent: bool) -> Optional[str]:
        if self._provider is None:
            return "WEATHER_TURNED_OFF"
        if not consent:
            return "NO_CONSENT"
        if not district:
            return "DISTRICT_NOT_GIVEN"
        if (state or "").strip().casefold() != _PLACES["state"].casefold() or district.strip().casefold() not in DISTRICTS:
            return "DISTRICT_NOT_KNOWN"
        return None

    def report(self, district: str, now: datetime, deadline: float) -> WeatherReport:
        name = DISTRICTS[district.strip().casefold()]
        place = _PLACES["districts"][name]

        def fetch() -> WeatherReport:
            if not self._limit.allow():
                raise WeatherError("RATE_LIMITED")
            raw = self._provider.fetch(place["latitude"], place["longitude"], deadline)
            return read(raw, self._provider, name, place["latitude"], place["longitude"], now)

        report, cached = self._cache.get_or_make(name, fetch)
        if (now - report.valid_at).total_seconds() > WEATHER_MAX_AGE_SECONDS:
            raise WeatherError("STALE")
        return report.model_copy(update={"data_origin": "CACHED"}) if cached else report
