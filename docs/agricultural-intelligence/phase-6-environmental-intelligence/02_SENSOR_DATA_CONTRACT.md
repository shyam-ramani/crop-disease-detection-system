# Phase 6 — Sensor data contract, version 1.0

For: developers who send sensor data. Date: 26 December 2026.

**The contract belongs to no board and no manufacturer. Real sensors, a simulator and values typed in by hand use the same message.
Units and measurement types are always written out and never guessed.**

Code: [environment.py](../../../ai-service/app/schemas/environment.py),
[parameters.py](../../../ai-service/app/services/environmental_intelligence/parameters.py).

## 1. The message

| Field | Needed | Meaning |
| --- | --- | --- |
| `schema_version` | Yes | `"1.0"`. Any other value is refused |
| `device_id`, `farm_id` | Yes | 1 to 64 letters, digits, `.`, `_`, `:` or `-`. They are only copied to the answer, never verified |
| `field_id` | No | Same format |
| `crop` | Yes | `cotton` or `groundnut` |
| `crop_stage` | No | Lower-case name such as `flowering`. Recorded only; no rule uses it |
| `data_origin` | Yes | `SENSOR`, `SIMULATED` or `MANUAL` |
| `timestamp` | Yes | When the device made the message |
| `received_at` | No | When the platform received it. Added by the backend, not by the device |
| `location` | No | `state` and `district` in English. Coordinates are refused |
| `readings` | Yes | 0 to 100 readings |

`data_origin` is an addition to the requested field list. It is required, so that simulated values can never pass as real ones.

## 2. One reading

| Field | Needed | Meaning |
| --- | --- | --- |
| `parameter` | Yes | One of the six names below |
| `sensor_id` | Yes | Same format as `device_id`. One sensor may measure several parameters |
| `value` | For use | A JSON number. `null` means that the sensor gave no value. A number written as text is `INVALID` |
| `unit`, `measurement_type` | For use | Must match the table below |
| `calibration_status` | For use | `CALIBRATED`, `FACTORY_CALIBRATED`, `UNCALIBRATED`, `EXPIRED` or `UNKNOWN` (the default) |
| `measured_at` | Recommended | Original time of the measurement. Without it the time of the message is used, with a note |
| `sensor_model` | No | Free name, for tracing only |
| `quality` | No | `error_flag` (true if the sensor reports a fault) and `error_code` |

"For use" means that the message is accepted without the field, but the reading is not used.

Times are ISO 8601 with a time zone, for example `2026-01-31T06:30:00Z`. A bare number or a time without a zone is not accepted.

## 3. Parameters, measurement types and units

| `parameter` | `measurement_type` | `unit` |
| --- | --- | --- |
| `air_temperature` | `AIR_TEMPERATURE` | `celsius` |
| `relative_humidity` | `RELATIVE_HUMIDITY` | `percent` |
| `soil_moisture` | `VOLUMETRIC_WATER_CONTENT` (water volume per soil volume) | `percent` |
| `soil_moisture` | `GRAVIMETRIC_WATER_CONTENT` (water mass per dry soil mass) | `percent` |
| `soil_moisture` | `RELATIVE_SENSOR_SCALE` (dry to wet scale of the sensor itself) | `percent` |
| `soil_moisture` | `RAW_ADC` (bare signal) | `adc_count` |
| `soil_temperature` | `SOIL_TEMPERATURE` | `celsius` |
| `light_intensity` | `ILLUMINANCE` | `lux` |
| `leaf_wetness` | `NORMALISED_WETNESS` (0 dry, 1 wet) | `fraction` |
| `leaf_wetness` | `PERCENT_WETNESS` | `percent` |
| `leaf_wetness` | `RAW_ADC` (bare signal) | `adc_count` |

Nothing is converted:

- A bare sensor signal is not an amount of water. It stays `UNCALIBRATED`, whatever the sender claims.
- The four kinds of soil moisture cannot be compared with each other. All of them except the raw signal use percent, so the
  measurement type must always be sent.
- Lux is light as the eye sees it. It is not PAR, the light that plants use. PAR values are refused as a wrong unit.
- Relative humidity is not absolute humidity.

## 4. Changes to the contract

A new optional field, parameter or measurement type keeps version 1.0. Anything that changes the meaning of an existing field, or
makes a new field necessary, needs a new version.
