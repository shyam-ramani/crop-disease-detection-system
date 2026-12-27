# Phase 6 — Sensor validation rules

For: developers and reviewers. Date: 26 December 2026.

**Every reading is judged on its own, so one broken sensor does not hide the others. Nothing is repaired, filled in or converted.
Only a reading that is `VALID` and current may be described. The limits judge the sensor, not the crop.**

Code: [quality.py](../../../ai-service/app/services/environmental_intelligence/quality.py).

## 1. Statuses

If a reading has several issues, the first status in this table wins. All issues are still listed.

| Status | Issue codes |
| --- | --- |
| `MISSING` | `NO_VALUE`. A parameter without any reading is also missing |
| `INVALID` | `UNSUPPORTED_PARAMETER`, `SENSOR_ERROR`, `NOT_A_NUMBER`, `NOT_FINITE`, `NO_MEASUREMENT_TYPE`, `UNSUPPORTED_MEASUREMENT_TYPE`, `NO_UNIT`, `UNSUPPORTED_UNIT`, `PHYSICALLY_IMPOSSIBLE`, `INVALID_TIMESTAMP`, `FUTURE_TIMESTAMP` |
| `STALE` | `TOO_OLD` |
| `SUSPICIOUS` | `UNUSUAL_VALUE`, `CONFLICTING_READINGS`, `CLOCKS_DISAGREE` |
| `UNCALIBRATED` | `RAW_SIGNAL`, `NOT_CALIBRATED`, `CALIBRATION_UNKNOWN` |
| `VALID` | None |

`MESSAGE_TIME_USED`, `OUT_OF_ORDER` and `DUPLICATE_READING` are notes. They do not change the status.

## 2. Limits

Outside the first range the value is `INVALID`. Outside the second range it is possible but `SUSPICIOUS`.

| Measurement | Possible | Usual | Reason for the first range |
| --- | --- | --- | --- |
| Air temperature, °C | -90 to 60 | 0 to 50 | Just outside the lowest and highest values in the WMO record table, -89.2 and 56.7 °C |
| Relative humidity, % | 0 to 100 | 1 to 100 | Definition |
| Soil water by volume, % | 0 to 100 | 1 to 60 | Definition: water cannot fill more than the whole volume |
| Soil water by mass, % | 0 and more | up to 100 | Can pass 100 in very organic soil, so there is no upper limit |
| Relative sensor scale, % | 0 to 100 | same | Definition |
| Raw signal | 0 and more | same | A count cannot be negative |
| Soil temperature, °C | -90 to 100 | 0 to 60 | Dry, dark bare soil may reach about 90 to 100 °C at the surface (Garratt, 1992) |
| Light, lux | 0 to 200,000 | up to 130,000 | Sunlight outside the atmosphere is about 128,000 lux. Bright clouds can add light for a moment |
| Leaf wetness | 0 to 1, or 0 to 100 % | same | Definition |

**The second range is an engineering choice, not a source value.** It only means "check the sensor". It is not a limit for the crop.

Where the numbers come from: the [WMO extremes archive](https://wmo.int/site/world-weather-and-climate-extremes-archive/about),
[Garratt 1992](https://scilit.com/publications/c6136f1c46264c214b163b5536f111cb) and
[Daylight](https://en.wikipedia.org/wiki/Daylight). They were read only as search results or summaries, not in full. That is
enough for a wide plausibility limit. They are not agricultural evidence and are not in the knowledge base.

## 3. Time

| Name in the answer | Meaning |
| --- | --- |
| `seconds_since_measurement` | Now minus the time of the measurement. **Only this one decides whether a reading is stale** |
| `seconds_since_ingestion` | Now minus `received_at`. Empty without `received_at` |
| `reporting_delay_seconds` | `received_at` minus the time of the measurement |

A message that has just arrived can therefore still be stale.

| Parameter | Default limit | Setting |
| --- | --- | --- |
| Air temperature | 30 minutes | `SENSOR_MAX_AGE_MINUTES_AIR_TEMPERATURE` |
| Relative humidity | 30 minutes | `SENSOR_MAX_AGE_MINUTES_RELATIVE_HUMIDITY` |
| Soil moisture | 180 minutes | `SENSOR_MAX_AGE_MINUTES_SOIL_MOISTURE` |
| Soil temperature | 120 minutes | `SENSOR_MAX_AGE_MINUTES_SOIL_TEMPERATURE` |
| Light | 15 minutes | `SENSOR_MAX_AGE_MINUTES_LIGHT_INTENSITY` |
| Leaf wetness | 30 minutes | `SENSOR_MAX_AGE_MINUTES_LEAF_WETNESS` |

These defaults are engineering choices, not facts from a source: light and air change quickly, soil slowly. Set them again when it is
known how often the devices report. If a device reports once an hour, the 30-minute limits are too short.

A time up to 120 seconds in the future is accepted, because small devices rarely have exact clocks
(`SENSOR_CLOCK_TOLERANCE_SECONDS`). Beyond that it is `FUTURE_TIMESTAMP`. A measurement later than the message that carries it is
`CLOCKS_DISAGREE`.

## 4. Several readings of one sensor

| Case | Result |
| --- | --- |
| Newer and older reading | Only the newest is current. The older one is kept in the answer but not used |
| Newest reading is bad | The older good one does **not** replace it |
| Older reading listed after a newer one | `OUT_OF_ORDER` on the older one |
| Exact copy | `DUPLICATE_READING`; the first one counts |
| Same moment, different content | Both are `SUSPICIOUS` |
| Time cannot be read or is in the future | The reading stays visible as `INVALID`. Other readings of the sensor are still used |
| Two sensors for one parameter | Judged separately, never averaged |

The service stores nothing. It sees duplicates and wrong order only inside one message. Across messages this is the task of the backend.

## 5. Quality of the whole message

| Field | Meaning |
| --- | --- |
| `data_quality_status` | `COMPLETE`: all current readings of all six parameters are valid. `PARTIAL`: at least one is usable. `NOT_USABLE`: none is |
| `interpretation_possible` | At least one value could be described |
| `interpretation_blockers` | Why nothing could be described |
| Lists of missing, stale, suspicious, invalid, uncalibrated and unsupported parameters | One parameter can be on several lists |

There is no quality score, because no number could be justified.

## 6. Not checked, on purpose

- **Sudden changes and stuck values.** No source for a safe limit was found, and the service has no history.
- **Agreement between parameters**, for example wet leaves in dry air. No sourced rule.
