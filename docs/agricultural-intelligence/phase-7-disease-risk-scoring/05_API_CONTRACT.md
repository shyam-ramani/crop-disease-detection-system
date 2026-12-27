# Phase 7 — API contract: POST /v1/disease-risk-assessments

For: backend and frontend developers. Date: 26 December 2026. Schema 1.0, engine 1.0.0, rule registry 1.0.0.

**Send the sensor message. The answer shows which documented conditions of a disease a reading matches, and why no conclusion is drawn. It has no
risk level, no probability, no diagnosis and no advice, and it is not approved for farmers.**

## 1. Request

| Field | Needed | Meaning |
| --- | --- | --- |
| `schema_version` | Yes | `"1.0"` |
| `environmental_message` | Yes | The same message as for `POST /v1/environmental-assessments` ([contract](../phase-6-environmental-intelligence/02_SENSOR_DATA_CONTRACT.md)). Crop, crop stage, state and readings are in it |
| `environmental_assessment_id` | No | If given, it must fit the message at this moment. Otherwise `409` |
| `disease_ids` | No | 1 to 40 knowledge base IDs. Without it: every disease of the crop that has a rule |

`location.state` must be `Gujarat`. Without it nothing is compared.

**A finished environmental assessment is not accepted.** The service checks the readings again. Otherwise anybody could send a reading that is marked
as valid, or an old result. The service stores nothing, so an ID alone is not enough either.

Naming a disease does not mean that it is present. Labels of the photo model, such as `bacterial_blight`, are not accepted.

```json
{
  "schema_version": "1.0",
  "disease_ids": ["COTTON_TARGET_SPOT"],
  "environmental_message": {
    "schema_version": "1.0", "device_id": "SYNTHETIC-NODE-1", "farm_id": "SYNTHETIC-FARM", "crop": "cotton",
    "data_origin": "SIMULATED", "timestamp": "2026-12-26T06:00:00Z", "location": {"state": "Gujarat"},
    "readings": [
      {"parameter": "air_temperature", "value": 28, "unit": "celsius", "measurement_type": "AIR_TEMPERATURE",
       "sensor_id": "air-1", "calibration_status": "CALIBRATED", "measured_at": "2026-12-26T05:59:00Z"},
      {"parameter": "relative_humidity", "value": 91, "unit": "percent", "measurement_type": "RELATIVE_HUMIDITY",
       "sensor_id": "air-1", "calibration_status": "CALIBRATED", "measured_at": "2026-12-26T05:59:00Z"}
    ]
  }
}
```

## 2. Response, `200`

Shortened. **Both values lie inside the documented range, and there is still no conclusion.**

```json
{
  "assessment_id": "…", "schema_version": "1.0", "environmental_assessment_id": "…", "crop": "cotton", "data_origin": "SIMULATED",
  "assessment_status": "INSUFFICIENT_EVIDENCE",
  "risk_category": "NOT_AVAILABLE",
  "diagnosis_confirmed": false,
  "statement": "This is not a disease diagnosis and not a risk level. It does not say that a disease is present, absent, likely or unlikely.",
  "data_quality_status": "PARTIAL",
  "missing_parameters": ["soil_moisture", "soil_temperature", "light_intensity", "leaf_wetness"],
  "diseases": [{
    "disease_id": "COTTON_TARGET_SPOT",
    "status": "INSUFFICIENT_EVIDENCE",
    "reasons": [{"code": "LEAF_WETNESS_HAS_NO_NUMBER", "message": "…"}, {"code": "DURATION_NOT_STATED", "message": "…"}],
    "explanation": "The evidence does not cover everything that is needed, so no conclusion is possible. This does not mean that the risk is low.",
    "evidence_class": "USABLE_FOR_EXPERIMENTAL_RULE",
    "environmental_match": null,
    "rule_id": "RISK-COT-TARGET-SPOT", "rule_version": "1.0.0",
    "conditions": [
      {"parameter": "air_temperature", "measurement_type": "AIR_TEMPERATURE", "unit": "celsius", "documented_lowest": 25,
       "documented_highest": 30, "lowest_included": true, "result": "INSIDE_DOCUMENTED_RANGE", "reading_indexes": [0],
       "observed_values": [28], "reasons": [], "evidence_claim_id": "COTTON_TARGET_SPOT/favourable_conditions/2cf0fad5"},
      {"parameter": "relative_humidity", "documented_lowest": 85, "documented_highest": null, "lowest_included": false,
       "result": "INSIDE_DOCUMENTED_RANGE", "observed_values": [91]}
    ],
    "evidence_claim_ids": ["COTTON_TARGET_SPOT/favourable_conditions/2cf0fad5"],
    "source_ids": ["SRC_CICR"], "geographic_scope": "INDIA_INCLUDING_GUJARAT", "evidence_status": "supporting",
    "verification_status": "NOT_EXPERT_APPROVED"
  }],
  "warnings": [{"code": "SIMULATED_DATA", "message": "…"}],
  "approved_for_farmer_display": false,
  "knowledge_base_version": "1.3.0", "environmental_engine_version": "1.0.0", "rule_registry_version": "1.0.0", "engine_version": "1.0.0"
}
```

Also in every answer: device and farm ID, location, time, the lists of stale, suspicious, invalid and uncalibrated parameters, `open_conditions` and
`limitations` for each disease, `evidence` with publisher and link, and `diseases_without_rule` with the reason for each.

## 3. Status of a disease

| `status` | Meaning |
| --- | --- |
| `INSUFFICIENT_EVIDENCE` | Something needed is not known, or the evidence was withdrawn. **Not low risk** |
| `CONFLICTING_EVIDENCE` | The sources disagree |
| `INSUFFICIENT_DATA` | A reading is missing, suspicious or not calibrated, or sensors disagree |
| `STALE_ENVIRONMENTAL_DATA` | A reading is too old |
| `INVALID_ENVIRONMENTAL_DATA` | A reading is not valid |
| `GEOGRAPHIC_SCOPE_MISMATCH` | The state is missing or not Gujarat, or the disease is not established there |
| `UNSUPPORTED_DISEASE` | Unknown name, other crop, or not a disease |
| `REVIEW_REQUIRED` | The rule is not approved, or the safety check failed. Today only the second can happen |
| `ASSESSMENT_AVAILABLE` | Complete and approved rule. **Cannot happen today.** It would not mean high risk |

## 4. Errors

The form is `{"success": false, "error": "…", "error_code": "…"}`. What was sent is never repeated.

| Status | `error_code` | When |
| --- | --- | --- |
| `422` | `INVALID_REQUEST` | Field missing, unknown or wrong; other crop; finished assessment instead of a message |
| `409` | `ENVIRONMENTAL_ASSESSMENT_MISMATCH` | The ID does not fit the message, for example because a reading has become stale. Leave it out or ask for a new one |
| `503` | `KNOWLEDGE_UNAVAILABLE` | The knowledge base is not loaded |
| `413`, `500` | `FILE_TOO_LARGE`, `INTERNAL_ERROR` | As in the other endpoints |

A bad reading and an unknown disease are not errors. They give `200` with a status.

## 5. Behaviour

- Runs no model, calls no recommendation, stores nothing and changes no prediction.
- The same message with the same result gives the same `assessment_id`.
- Has no login. Only the backend may call it.
- Metric: `ai_disease_risk_assessments_total{crop, status}`. Device, farm and disease names from the request are not logged.
