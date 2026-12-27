# 06. Logs and metrics

For Member 2 and anyone who runs the AI service. 26 December 2026.

## Tracing one prediction

| ID | Where to find it | Use |
| --- | --- | --- |
| `request_id` | `X-Request-ID` response header, every log line | One HTTP call. The caller may send its own |
| `prediction_id` | Response body, log | One prediction. The backend already stores it inside `rawResponse` |

## Logs

Set `LOG_FORMAT=json` for one JSON object per line. The default is `text`. Both use UTC time.

| Event | When | Fields |
| --- | --- | --- |
| `prediction_completed` | Every finished prediction or V2 rejection | `prediction_id`, `pipeline`, `crop`, `model_version`, `device`, `image_format`, `image_width`, `image_height`, `outcome`, `predicted`, `calibrated_confidence`, `margin`, `reasons`, `inference_ms`. V2 adds `gate_status`, `detected_crop`, `gate_confidence` |
| `prediction_failed` | Prediction failed | The first eight fields above, and `error_code` |
| `request_rejected` | `4xx` answer | `status`, `error_code` |
| `request_failed` | `5xx` answer | `status`, `error_code` |
| `model_loaded`, `v2_pipeline_loaded` | Startup | Version, start of the file's hash, device |

- One more line per request gives the method, path, status and **total** time.
- These two events replace the old `v1_predict` and `v2_predict` lines.
- **Never logged by our code:** image content, file names, photo location data, headers, keys or personal data. Tests check file names and keys.
- The version in the log and in the response is the one that was verified when the model loaded.

## Metrics

`GET /metrics` returns the Prometheus text format. No new package is needed.

| Metric | Labels |
| --- | --- |
| `ai_requests_total` | `route`, `status` |
| `ai_predictions_total` | `pipeline`, `crop`, `outcome`, `model_version` |
| `ai_errors_total` | `error_code` |
| `ai_inference_seconds` (histogram) | `pipeline`, `crop` |
| `ai_request_seconds` (histogram) | `route` |

`outcome` is the prediction status, or V2's rejection status. How to read common numbers:

| Question | Query idea |
| --- | --- |
| Successful predictions | `ai_predictions_total` with `outcome="ACCEPTED"` |
| Unfamiliar photos | The same, with `outcome="REJECTED_OOD"` |
| Invalid images | `ai_errors_total` with `error_code="INVALID_IMAGE"` |
| V2 internal failures | `ai_errors_total` with `error_code="V2_STAGE_FAILED"` |

Labels never contain user input, so their number stays small.

## Limits

- Counters belong to one process and return to zero on restart. With several processes, collect from each one.
- `/metrics` has no login. Keep the port private.
- Prometheus and Grafana were not set up. That is Member 2's area.
