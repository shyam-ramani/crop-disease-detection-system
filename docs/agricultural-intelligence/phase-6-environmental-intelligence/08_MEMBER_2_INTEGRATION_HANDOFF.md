# Phase 6 — Integration handoff for Member 2

For: Member 2 (backend, frontend, IoT). Date: 26 December 2026.

**The endpoint is ready to be called. Nothing in the backend, the frontend, the database or Docker was changed. Before real telemetry can
be stored, the database needs a few additions, listed in section 9. These are proposals; the decision is yours.**

## 1. Endpoint

`POST /v1/environmental-assessments` on the AI service. JSON in, JSON out. Call it from the backend only.

## 2. Request and 3. response

[Data contract](02_SENSOR_DATA_CONTRACT.md) and [API contract](05_API_CONTRACT.md). The exact schema is in `/openapi.json` of the running
service.

## 4. Parameters and 5. units

Six parameters, eleven measurement types, no conversion. See section 3 of the [data contract](02_SENSOR_DATA_CONTRACT.md). If a device sends
Fahrenheit or PAR, change that at the device or in your adapter, and only where the conversion is exact.

## 6. Freshness

Every parameter has its own limit, from 15 minutes for light to 3 hours for soil moisture. **Please choose the reporting interval first,
then we set the limits.** Every limit is an environment variable of the AI service.

An assessment is true only for the moment it was made. Do not show a stored one as the present state. Show its time, or ask again.

## 7. Errors

`422` means that the message is broken: do not send it again unchanged. A bad reading gives `200` with a status. On `5xx` or a timeout, keep
the telemetry and try later. A failed assessment must not block storing the raw data.

## 8. Device and farm identifiers

| Field | Suggestion |
| --- | --- |
| `device_id` | `IotDevice.deviceKey` or `IotDevice.id` |
| `farm_id` | `IotDevice.farmId`. **Take it from your device record, never from the device message** |
| `sensor_id` | `Sensor.id` |
| `crop` | `Crop.cropName` in lower case, only if it is cotton or groundnut |
| `location.state` | State of the farm in English. `Farm` has no such field, only a free place name and coordinates. `FarmerProfile` has a free `region`. Leave it out if it is not known, and do not send coordinates |

## 9. Telemetry mapping

| Message | Database today | Needed |
| --- | --- | --- |
| `air_temperature` | `TEMPERATURE` | Agree that it means air, or add a separate type |
| `soil_temperature` | Missing | New `SensorType` |
| `leaf_wetness` | Missing | New `SensorType` |
| `relative_humidity` | `HUMIDITY` | Agree that it means relative humidity |
| `soil_moisture` | `SOIL_MOISTURE` | Store the measurement type |
| `light_intensity` | `LIGHT_INTENSITY` | Agree on lux |
| `unit` | `Sensor.unit`, free text | Map to the exact names of the contract |
| `measured_at` | `SensorReading.recordedAt`, which defaults to now | Always set it from the message. The default hides delays |
| `received_at` | Missing | New column |
| `measurement_type`, `calibration_status`, `sensor_model` | Missing | New columns on `Sensor` |
| `quality.error_flag`, `data_origin` | Missing | New columns on the reading |

- A `null` value cannot be stored, because `SensorReading.value` is required. Decide how to record "sensor gave nothing".
- `SOIL_PH` and `RAINFALL` exist in your schema. The endpoint accepts them, marks them as unsupported and uses the rest.
- `minThreshold` and `maxThreshold` on `Sensor` have no sourced values. Please do not fill them from this module.

## 10. Authentication

The AI service does not check devices, users or farms. Your side must check the device, the owner of the farm and the request rate. The
AI service should not be reachable from outside.

## 11. Saving results

The AI service stores nothing. If you save an assessment, keep `assessment_id`, `assessment_timestamp`, `engine_version`,
`knowledge_base_version` and `data_origin` with it. Keep simulated and real data apart.

## 12. MQTT, for discussion only

Nothing was built. The root README already names the telemetry topic.

| Topic | Direction | Content |
| --- | --- | --- |
| `agriculture/v1/devices/{deviceId}/telemetry` | Device to platform | Readings as in the contract, plus a message ID |
| `agriculture/v1/devices/{deviceId}/status` | Device to platform | Online state, battery, firmware |
| `agriculture/v1/devices/{deviceId}/commands` | Platform to device | Reporting interval. Nothing that starts a machine |

The path is: device, MQTT broker, your adapter in `backend/src/integrations/iot/`, database, then this endpoint. The adapter removes
duplicates by device and message ID, finds the farm, and adds `received_at` and `crop`. The message ID stays in the backend; the
endpoint refuses unknown fields.

## 13. Dashboard

- Show value, unit, time and status of each reading.
- Show "stale", "sensor problem" and "not calibrated" as such. Never show an old value as current.
- Mark simulated data clearly.
- Do not show `condition`, the rules or the evidence to farmers yet. They are not approved.

## 14. Simulator

[synthetic_telemetry.py](../../../ai-service/tests/synthetic_telemetry.py) makes 13 kinds of message, such as valid, stale, sensor error and
conflicting. `message(scenario, now)` returns one request. To print one:

```powershell
cd ai-service
venv\Scripts\python tests\synthetic_telemetry.py stale
```

Your simulator may use the same format. It must set `data_origin` to `SIMULATED`. The numbers are made up and must not be shown as farm data.

## 15. Hardware later

Decide these points before buying anything: how soil moisture is measured and calibrated for the soil, the depth of the soil sensors, where
the air sensor is shaded, how the device gets the exact time in UTC, and how often it reports. A soil sensor that only gives a bare signal
will always be `UNCALIBRATED`.

## Decisions we need from you

1. The two new sensor types and the new columns.
2. Which value is `device_id`.
3. The reporting interval of each sensor.
4. How a missing value is stored.
5. Whether a farm gets a field for its state.
