"""Made-up sensor messages for tests and for trying the endpoint by hand. NOT REAL DATA.

The numbers were chosen to reach every branch of the code. They were not measured anywhere and do not describe a farm, a season or
Gujarat. Every message is marked SIMULATED, carries SYNTHETIC in its identifiers and has no location.

A simulator can use the same interface: message(scenario, now) returns the JSON body of one request.
Print one message:  python tests/synthetic_telemetry.py stale
"""

import json
import sys
from datetime import datetime, timedelta, timezone

UNITS = {
    "air_temperature": ("AIR_TEMPERATURE", "celsius", 31.5),
    "relative_humidity": ("RELATIVE_HUMIDITY", "percent", 88.0),
    "soil_moisture": ("VOLUMETRIC_WATER_CONTENT", "percent", 24.0),
    "soil_temperature": ("SOIL_TEMPERATURE", "celsius", 36.0),
    "light_intensity": ("ILLUMINANCE", "lux", 54000),
    "leaf_wetness": ("NORMALISED_WETNESS", "fraction", 0.4),
}
_OTHER_SENSORS = ("SYNTHETIC-MODEL-B", "SYNTHETIC-NODE-2")


def at(now, minutes_ago=0):
    return (now - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")


def reading(parameter, now, minutes_ago=1, **change):
    kind, unit, value = UNITS[parameter]
    return {"parameter": parameter, "value": value, "unit": unit, "measurement_type": kind, "sensor_id": f"SYNTHETIC-{parameter}",
            "sensor_model": "SYNTHETIC-MODEL-A", "calibration_status": "CALIBRATED", "quality": {"error_flag": False},
            "measured_at": at(now, minutes_ago), **change}


def _normal(now):
    return [reading(p, now) for p in UNITS]


def _changed(now, parameter, **change):
    return [{**r, **change} if r["parameter"] == parameter else r for r in _normal(now)]


SCENARIOS = {
    "valid": _normal,
    "missing": lambda now: [r for r in _normal(now) if r["parameter"] not in ("soil_temperature", "leaf_wetness")],
    "null_value": lambda now: _changed(now, "soil_temperature", value=None),
    "stale": lambda now: _changed(now, "soil_temperature", measured_at=at(now, 24 * 60)),
    "invalid": lambda now: _changed(now, "relative_humidity", value=140),
    "sensor_error": lambda now: _changed(now, "soil_temperature", quality={"error_flag": True, "error_code": "E42"}),
    "uncalibrated": lambda now: _changed(now, "soil_temperature", calibration_status="UNCALIBRATED"),
    "raw_signal": lambda now: _changed(now, "soil_moisture", value=2310, unit="adc_count", measurement_type="RAW_ADC"),
    "suspicious": lambda now: _changed(now, "soil_temperature", value=71),
    "out_of_order": lambda now: [*_normal(now), reading("soil_temperature", now, 20, value=30.5)],
    "duplicate": lambda now: [*_normal(now), reading("soil_temperature", now)],
    "conflicting": lambda now: [*_normal(now), reading("soil_temperature", now, value=20)],
    "other_sensors": lambda now: [{**r, "sensor_model": _OTHER_SENSORS[0]} for r in _normal(now)],
}


def message(scenario="valid", now=None, crop="cotton", **change):
    now = now or datetime.now(timezone.utc)
    return {
        "schema_version": "1.0", "device_id": _OTHER_SENSORS[1] if scenario == "other_sensors" else "SYNTHETIC-NODE-1",
        "farm_id": "SYNTHETIC-FARM", "crop": crop, "data_origin": "SIMULATED", "timestamp": at(now), "received_at": at(now),
        "readings": SCENARIOS[scenario](now), **change}


if __name__ == "__main__":
    print(json.dumps(message(*sys.argv[1:2]), indent=2))
