# Phase 6 — API contract: POST /v1/environmental-assessments

For: backend and frontend developers. Date: 26 December 2026. Schema 1.0, engine 1.0.0.

**Send one sensor message and get back the state of every reading, plus a neutral description where evidence exists. The answer has no
disease, no risk and no advice. It is not approved to be shown to farmers.**

## 1. Request

The fields are explained in the [data contract](02_SENSOR_DATA_CONTRACT.md).

```json
{
  "schema_version": "1.0",
  "device_id": "SYNTHETIC-NODE-1",
  "farm_id": "SYNTHETIC-FARM",
  "crop": "cotton",
  "data_origin": "SIMULATED",
  "timestamp": "2026-12-26T06:00:00Z",
  "received_at": "2026-12-26T06:00:05Z",
  "location": {"state": "Gujarat"},
  "readings": [
    {
      "parameter": "soil_temperature", "value": 36.2, "unit": "celsius", "measurement_type": "SOIL_TEMPERATURE",
      "sensor_id": "soil-1", "calibration_status": "CALIBRATED", "quality": {"error_flag": false},
      "measured_at": "2026-12-26T05:59:00Z"
    }
  ]
}
```

## 2. Response, `200`

Shortened. The other five parameters look like the first interpretation.

```json
{
  "assessment_id": "…32 hexadecimal digits…",
  "schema_version": "1.0",
  "device_id": "SYNTHETIC-NODE-1",
  "farm_id": "SYNTHETIC-FARM",
  "crop": "cotton",
  "data_origin": "SIMULATED",
  "assessment_timestamp": "2026-12-26T06:00:06Z",
  "data_quality_status": "PARTIAL",
  "interpretation_possible": true,
  "interpretation_blockers": [],
  "sensor_readings": [{"reading_index": 0, "parameter": "soil_temperature", "value": 36.2, "unit": "celsius", "…": "…"}],
  "sensor_quality": [{
    "reading_index": 0, "parameter": "soil_temperature", "sensor_id": "soil-1", "status": "VALID", "issues": [],
    "is_current": true, "usable_for_interpretation": true, "seconds_since_measurement": 66,
    "seconds_since_ingestion": 1, "reporting_delay_seconds": 65, "maximum_age_seconds": 7200
  }],
  "missing_parameters": ["air_temperature", "relative_humidity", "soil_moisture", "light_intensity", "leaf_wetness"],
  "stale_parameters": [], "suspicious_parameters": [], "invalid_parameters": [],
  "uncalibrated_parameters": [], "unsupported_parameters": [],
  "environmental_interpretation": [
    {"parameters": ["air_temperature"], "status": "NOT_ASSESSED", "reasons": ["MISSING"], "…": "…"},
    {
      "parameters": ["soil_temperature"], "sensor_id": "soil-1", "observed_value": 36.2, "unit": "celsius", "crop": "cotton",
      "status": "DESCRIBED", "condition": "HIGH_SOIL_TEMPERATURE",
      "interpretation": "The soil temperature is high. For cotton, a source calls 35 to 39 °C a high soil temperature.",
      "reasons": [], "rule_id": "ENV-COT-SOILT-HIGH",
      "evidence_claim_ids": ["COTTON_ROOT_ROT/favourable_conditions/c7049755"],
      "source_ids": ["SRC_CICR", "SRC_T_ROOT"], "geographic_scope": "INDIA_INCLUDING_GUJARAT",
      "evidence_status": "strong", "verification_status": "NOT_EXPERT_APPROVED", "limitations": ["…"]
    }
  ],
  "evidence": [{"claim_id": "COTTON_ROOT_ROT/favourable_conditions/c7049755", "sources": ["…"], "…": "…"}],
  "warnings": [{"code": "SIMULATED_DATA", "message": "…"}, {"code": "EVIDENCE_IDS_ARE_NOT_FINDINGS", "message": "…"}],
  "limitations": ["…"],
  "approved_for_farmer_display": false,
  "knowledge_base_version": "1.3.0",
  "engine_version": "1.0.0"
}
```

| Interpretation `status` | Meaning | `reasons` |
| --- | --- | --- |
| `DESCRIBED` | A rule covers the value. `condition` is set | Empty |
| `INSUFFICIENT_EVIDENCE` | The reading is fine, but nothing can be said | `NO_RULE_FOR_THIS_MEASUREMENT`, `VALUE_NOT_COVERED`, `REGION_NOT_COVERED`, `EVIDENCE_WITHDRAWN`, `KNOWLEDGE_UNAVAILABLE` |
| `NOT_ASSESSED` | There is no usable reading | The status of the reading, such as `STALE` |

Warning codes: `SIMULATED_DATA`, `MANUAL_DATA`, `MESSAGE_TIME_IN_FUTURE`, `RECEIVED_TIME_IN_FUTURE`, `RECEIVED_BEFORE_SENT`,
`SEVERAL_SENSORS`, `STATE_NOT_GIVEN`, `REGION_NOT_COVERED`, `KNOWLEDGE_UNAVAILABLE`, `EVIDENCE_IDS_ARE_NOT_FINDINGS`.

The same message with the same result always gets the same `assessment_id`. When a reading becomes stale, the result changes and so
does the ID.

## 3. Errors

All errors have the form `{"success": false, "error": "…", "error_code": "…"}`. What was sent is never repeated.

| Status | `error_code` | When |
| --- | --- | --- |
| `422` | `INVALID_REQUEST` | The message itself is broken: field missing or unknown, other crop, unreadable `timestamp`, more than 100 readings. `detail` names the field |
| `413` | `FILE_TOO_LARGE` | The body is larger than the general limit of the service |
| `500` | `INTERNAL_ERROR` | Unexpected fault |

**A bad reading is not an error.** An unknown parameter, a wrong unit or an unreadable `measured_at` gives `200` with the status
`INVALID` for that reading. Without the knowledge base the answer is also `200`: the readings are checked, but nothing is described.

## 4. Behaviour

- Runs no model, calls no other engine, stores nothing. It does not change any prediction.
- Has no login. Only the backend may call it.
- Metric: `ai_environmental_assessments_total{crop, status}`. Device and farm names are never logged.
