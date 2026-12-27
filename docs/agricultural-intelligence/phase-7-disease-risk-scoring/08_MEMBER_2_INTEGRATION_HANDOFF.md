# Phase 7 — Integration handoff for Member 2

For: Member 2 (backend, frontend, IoT). Date: 26 December 2026.

**The endpoint is ready to be called, but it gives no risk level today. Please do not build a risk display, an alarm or a colour scale on it.
Nothing in the backend, frontend, database or Docker was changed.**

## 1. Endpoint and version

`POST /v1/disease-risk-assessments` on the AI service. Schema 1.0, engine 1.0.0, rule registry 1.0.0.

## 2. Request and 3. response

[API contract](05_API_CONTRACT.md). The exact schema is in `/openapi.json` of the running service.

## 4. Dependency on the environmental assessment

Send the sensor message itself, not the answer of Phase 6. The service repeats the Phase 6 check, so one call is enough. If you call both
endpoints, you may pass on the environmental `assessment_id` to make sure that both belong together. On `409`, leave it out.

## 5. Historical data: not needed today, needed later

Nothing can be sent or used today. A rule with a duration would need this from your side:

| Need | Reason |
| --- | --- |
| Readings of one sensor for the past days, sorted by time | A duration is shown by a series, not by one value |
| Original time, arrival time, unit, measurement type, calibration, error flag and data origin of **every** reading | Each one must be checked like a current one |
| Gaps kept as gaps | Missing time must not be filled in |
| No averages in place of the raw values | They hide short changes |

Please store telemetry this way from the first day. It cannot be repaired later. The request format will be agreed when a sourced rule exists.

## 6. Sampling

The sources give no interval. For hours of leaf wetness or humidity, a reading every 10 to 15 minutes is a reasonable engineering start. This is
not a value from a source. Every change of the interval should be recorded.

## 7. Time

As in Phase 6: ISO 8601 with a time zone, original time of the measurement, limits for age. An assessment is true only for its
`assessment_timestamp`. Do not show a stored one as current.

## 8. Data quality

Only valid, current and calibrated readings are compared. Send bad readings too, so that the answer can say what is wrong. Never replace a missing
value by an old one. One message has one `data_origin`: do not mix simulated and real readings.

## 9. Place

`location.state` must be `Gujarat`, otherwise nothing is compared. **`Farm` has no field for the state today**; `FarmerProfile` has only a free `region`.
A field for the state is needed. The district may be sent, but does not make the result more exact. Do not send coordinates.

## 10. Errors

| Answer | What to do |
| --- | --- |
| `200` | Read `status` for each disease. Most answers are "insufficient" by design |
| `422` | Correct the message. Do not repeat it unchanged |
| `409` | Send again without the ID |
| `503`, `5xx`, timeout | Continue without this result. It must never block predictions or telemetry |

## 11. Authentication

The AI service has no login. Your side checks the user, the farm and the device, and limits the number of requests.

## 12. Saving

The AI service stores nothing. If you save an answer, keep the ID, the time, all four versions and the data origin.

## 13. Where it fits

After telemetry has been stored: message, this endpoint, answer for reviewers. It must not:

- create an `Alert` or fill `minThreshold` and `maxThreshold`
- change a prediction, or be mixed with the confidence of a photo
- call `/v1/recommendations` by itself

For testing, use the made-up messages of [synthetic_telemetry.py](../../../ai-service/tests/synthetic_telemetry.py), and add the state.

## 14. Limits of the evidence

Five of 38 entries can be compared, none completely, none approved. See [known limitations](07_KNOWN_LIMITATIONS.md).

| Do not show | Because |
| --- | --- |
| "Low risk" for `INSUFFICIENT_EVIDENCE` or for values outside a range | Nobody knows that |
| "High risk" for values inside a range | It is not a risk level |
| Any part of the answer to farmers | It is not approved |

## Decisions we need from you

1. A field for the state of the farm.
2. How long raw telemetry is kept, and in which interval it arrives.
