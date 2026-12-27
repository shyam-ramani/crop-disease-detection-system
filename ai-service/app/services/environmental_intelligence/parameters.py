"""The six parameters: which units are accepted, and which values cannot be right.

These limits only judge whether a sensor value is believable. They say nothing about what is good or bad for a crop.
docs/agricultural-intelligence/phase-6-environmental-intelligence/03_SENSOR_VALIDATION_RULES.md gives the reason for each one.
"""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Measure:
    unit: str
    lowest: float  # below this the value is INVALID
    highest: Optional[float]  # above this the value is INVALID; None if there is no natural upper limit
    check_below: Optional[float] = None  # outside these two the value is possible but SUSPICIOUS
    check_above: Optional[float] = None
    raw: bool = False  # a bare sensor signal, which means nothing without a calibration


PARAMETERS: Dict[str, Dict[str, Measure]] = {
    "air_temperature": {"AIR_TEMPERATURE": Measure("celsius", -90, 60, 0, 50)},
    "relative_humidity": {"RELATIVE_HUMIDITY": Measure("percent", 0, 100, 1)},
    "soil_moisture": {
        "VOLUMETRIC_WATER_CONTENT": Measure("percent", 0, 100, 1, 60),
        "GRAVIMETRIC_WATER_CONTENT": Measure("percent", 0, None, None, 100),
        "RELATIVE_SENSOR_SCALE": Measure("percent", 0, 100),
        "RAW_ADC": Measure("adc_count", 0, None, raw=True),
    },
    "soil_temperature": {"SOIL_TEMPERATURE": Measure("celsius", -90, 100, 0, 60)},
    "light_intensity": {"ILLUMINANCE": Measure("lux", 0, 200_000, None, 130_000)},
    "leaf_wetness": {
        "NORMALISED_WETNESS": Measure("fraction", 0, 1),
        "PERCENT_WETNESS": Measure("percent", 0, 100),
        "RAW_ADC": Measure("adc_count", 0, None, raw=True),
    },
}
