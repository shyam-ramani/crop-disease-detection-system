# 09. Final report on AI reliability

For the project lead, the AI team and Member 2. 26 December 2026.

> **The AI service now fails safely and explains its decisions.** It does not predict more accurately than before.
>
> **The default, V1, still names diseases for photos of the wrong thing.** Only V2 prevents this, and V2 is still switched off.

**Next step, done:** the [V2 staging trial](v2-staging-trial/07_FINAL_V2_STAGING_TRIAL_REPORT.md).

## What changed

| Area | Before | Now |
| --- | --- | --- |
| Uncertain labels | A yes or no flag | A status, the reasons, and a class that is safe to show |
| V2's uncertainty | Lost before the backend's severity step | Reaches it |
| Faulty model results | V1 could send them with `200` | `500`, without a disease name |
| Slow predictions | No limit | `504` after 12 seconds |
| Out of memory | Looked like a bad photo or a general error | `503` |
| Very large uploads | Read first, then refused | Refused at once, if the size is declared |
| Tracing | Request ID only | Prediction ID, model version, JSON logs, metrics |
| Contract with the backend | Checked by hand | Automatic test with the backend's real client |

## Acceptance checklist

| Requirement | Status |
| --- | --- |
| Confidence gate is based on evidence | **Done.** Tested, and the limit was kept |
| Ambiguous labels are not forced | **Done in the AI service.** The app still shows them until Member 2 uses the new status |
| Unfamiliar photos, wrong crops and non-plants are handled safely | **V2: done. V1: not done** |
| Unknown diseases are handled safely | **Partly.** V2 rejects unfamiliar photos. No Indian photos exist for a test |
| Responses are checked, and errors are structured | Done |
| Old API still works | Done |
| Backend contract is verified | Done, without the database |
| Backend was not changed | Done |
| IDs, versions, times and rejection reasons are recorded | Done |
| Private data stays out of the logs | Done |
| All tests pass, and models are unchanged | Done |

## What remains

| # | Item | Who |
| --- | --- | --- |
| 1 | V1 cannot recognise a wrong photo. 85 of 300 photos of other crops got a disease name without a warning | Project lead: decide on V2 in staging |
| 2 | V1 showed 28 sick groundnut leaves as healthy, among 712 test photos | Project lead: decide on a [stricter limit](02_CONFIDENCE_GATE_ANALYSIS.md#sick-groundnut-leaves-called-healthy) |
| 3 | The app does not use the new status yet | Member 2: [proposed changes](07_AI_BACKEND_CONTRACT_TEST_REPORT.md#proposed-changes-for-member-2) |
| 4 | Real photos of soil, people and equipment are missing | Member 1: restore or replace the lost set, after approval |
| 5 | No Gujarat field test | Institution and experts, after approval |
| 6 | Service not tested on Linux, on a GPU with FastAPI, or under many users | Member 1 and Member 2 |

The models are for research only. Nothing here changes their [licence status](../agricultural-intelligence/commercial-readiness/09_FINAL_COMMERCIAL_READINESS_REPORT.md).

## Files

**New in the service:** [decision.py](../../ai-service/app/core/decision.py), [metrics.py](../../ai-service/app/core/metrics.py), [execution.py](../../ai-service/app/services/execution.py) and [predict_support.py](../../ai-service/app/api/predict_support.py).

**Changed in the service:** routes, response types, logging, settings, error codes, image check, both model managers, the README and the example settings.

**New tests:** decisions, errors, logs and metrics, rejections, and the backend contract.

**New analysis:** [analyse_decision_gates.py](../../ml/evaluation/analyse_decision_gates.py) and its result file.

## Pages

[01 Architecture](01_INFERENCE_ARCHITECTURE_AUDIT.md) · [02 Confidence](02_CONFIDENCE_GATE_ANALYSIS.md) · [03 Unfamiliar photos](03_OOD_DETECTION_DESIGN_AND_RESULTS.md) · [04 Responses](04_FASTAPI_RESPONSE_VALIDATION.md) · [05 Errors](05_ERROR_HANDLING_POLICY.md) · [06 Logs and metrics](06_AI_OBSERVABILITY_SPECIFICATION.md) · [07 Backend contract](07_AI_BACKEND_CONTRACT_TEST_REPORT.md) · [08 Speed and regression](08_PERFORMANCE_AND_REGRESSION_REPORT.md)
