# Advanced AI: review checklist for Member 2

For: Member 2. Date: 27 December 2026.

**Status: `REVIEW_READY`. Not approved: Member 2 has not answered. Nothing here has to be built now. First please review the
[held-back patch](../integration-resolution/13_HELD_BACK_PREDICTION_FIX_REPORT.md), because that problem already affects the app today.**

The contract is on the [handoff page](04_API_CONTRACT_AND_HANDOFF.md). Exact schema: [analysis-openapi.json](contracts/analysis-openapi.json).

## 1. Addresses

| Check | State | Your answer |
| --- | --- | --- |
| `POST /v1/image-analyses` and `POST /v1/observation-comparisons` are enough | Built, off by default | |
| They stay outside the agreed OpenAPI file until both agree | Yes | |
| Time limit: the service gives up after 12 s. The backend default is 15 s, but **Compose sets 10 s** | Compose value should be above 12 s | |
| Retry: do not repeat after 4xx. After 503 or 504 at most once, with a pause | Proposal | |
| A repeated request creates a new `analysis_id`. The service does not recognise repeats | Backend must do it | |

## 2. Schema

| Check | State | Your answer |
| --- | --- | --- |
| Status words are the same as in `/predict` | Yes | |
| Error format and codes are the existing ones | Yes | |
| `schema_version` and `model_versions` are in the answer | Yes | |
| `X-Request-ID` | Only in the header, not in the answer body | Enough? |
| **Which photo does the answer belong to?** | **Missing.** The answer has no checksum of the photo. We propose `image_sha256` of the received file | |
| Held-back answers still contain `predicted_class` and candidates | Yes, for research. **The app may show only `displayable_class`** | |
| `UNKNOWN_DISEASE` | Can also be a healthy leaf from a new place. Never show this word | |

## 3. Proposed tables

Not built. Names are proposals. `id`, `created_at` and foreign keys follow your conventions.

| Table | Columns | Rules |
| --- | --- | --- |
| `plants` | `farm_id`, `crop`, `label` | Deleted together with the farm |
| `plant_observations` | `plant_id`, `scan_id`, `prediction_id`, `observed_at` (with time zone), `image_sha256`, `quality_status`, `model_version`, `expert_review_status` | One per scan |
| `image_analyses` | `prediction_id`, `analysis_id` (unique), `schema_version`, `pipeline_version`, `model_versions` (JSON), `final_status`, `decision_reasons` (JSON), `answer` (JSON) | Never overwritten |
| `observation_comparisons` | `comparison_id` (unique), `current_id`, `previous_id`, `comparison_status`, `change_status`, `reasons` (JSON), `values` (JSON), `limits_version` | `change_status` is null unless reliable. Both observations belong to the same plant |
| `research_cases` | `analysis_id`, `category`, `consent_ref` (required), `consent_withdrawn_at`, `status` | No row without consent |
| `research_case_labels` | `case_id`, `reviewer_id`, `label`, `created_at` | Add only |

| Storage | Rule |
| --- | --- |
| Photos | Private, no public address, camera data and place removed first |
| Heat map pictures | Do not store. They can be made again |
| Deleting | A farmer's deletion must reach photos, analyses and research cases |

## 4. Needed first

| # | Dependency | Owner |
| ---: | --- | --- |
| 1 | Held-back results are respected in the app | Member 2, patch ready |
| 2 | The AI service checks a key and sits in a private network | [Decision 2](../integration-resolution/12_FINAL_PROJECT_DECISIONS.md), then both |
| 3 | The backend checks that photo, plant and farm belong to the user | Member 2 |
| 4 | Limit of requests per user | Member 2 |
| 5 | Consent text and time of storage | Project lead |

## 5. Tests to run

- [ ] Module off: all present tests pass, and the app shows no difference
- [ ] Answer `ACCEPTED`: name from `displayable_class`, with the note that the crop was not checked
- [ ] `LOW_CONFIDENCE`, `AMBIGUOUS`, `REVIEW_REQUIRED`, `UNKNOWN` and any new word: no name, no treatment
- [ ] Photo, plant or earlier observation of another farmer: refused, and the AI service is not called
- [ ] 400, 404, 413, 415, 422, 500, 503, 504: clear message, nothing stored as a result, **no mock answer**
- [ ] `COMPARISON_UNRELIABLE`: no arrow, no trend
- [ ] The same request twice: one stored result
- [ ] No consent: no research case
- [ ] Withdrawn consent: photo and case are gone
- [ ] Logs contain no photo, name, phone number or place

## 6. Accepted when

All checks above are answered, all tests pass in a test database, and Member 2 writes the approval with name and date. Until then the status stays
`REVIEW_READY`.

## 7. Open questions

1. Is `image_sha256` enough, or do you want to send your own photo reference and get it back?
2. Do you want `request_id` in the answer body?
3. Is JSON fine for reasons and versions, or do you need columns to search?
4. Who may open research cases?

| Member 2 | |
| --- | --- |
| Name, date | *open* |
| Decision | *open* |
