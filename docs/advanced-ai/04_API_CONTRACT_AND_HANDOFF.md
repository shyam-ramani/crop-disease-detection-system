# Advanced AI: contract and handoff to Member 2

For: Member 2 and the project lead. Date: 27 December 2026.

**Nothing has to be built now. The two addresses are for internal research, off by default, and not part of the agreed contract. `/predict` and
`/api/v1/predictions` stay exactly as they are. Do not show these answers to farmers.** Member 2 has not reviewed this page.

## 1. Files for programs

| File | Content |
| --- | --- |
| [analysis-openapi.json](contracts/analysis-openapi.json) | Exact schema of both addresses |
| [analysis-examples.json](contracts/analysis-examples.json) | 11 full answers with made-up model values |

Tests fail if these files and the code differ. The version is in `schema_version` (now `1.0`). New fields may be added. A removed field or a new meaning
gets a new version.

## 2. Photo analysis

`POST /v1/image-analyses`, `multipart/form-data`

| Field | Needed | Meaning |
| --- | --- | --- |
| `file` | Yes | JPEG, PNG or WebP. The app's limit of 5 MB stays |
| `crop` | Yes | `cotton` or `groundnut`, chosen by the user |
| `environmental_message` | No | JSON text, the message of `/v1/environmental-assessments` |
| `include_pictures` | No | `true` adds small pictures of the heat map and the corrected copy |

| Answer | Use |
| --- | --- |
| `final_status`, `displayable_class`, `advisory_message` | The result. The same words as in `/predict` |
| `decision_reasons` | Why it was held back |
| `image_analysis` | Quality values, corrected copy |
| `crop_identification` | A signal. `confirmed` is always `false` |
| `disease_analysis` | Candidates, heat map areas as shares of the photo, category |
| `environmental_context` | Shown only. `used_for_diagnosis` is always `false` |
| `second_opinion` | `can_confirm` is always `false` |
| `research_case` | A record for unclear photos (section 5) |
| `trace` | Status, reasons and time of each step |

New reasons, besides those of V1:

| Reason | Meaning |
| --- | --- |
| `NOT_RECOGNISED_AS_PLANT`, `NOT_RECOGNISED_AS_CHOSEN_CROP`, `CROP_UNCERTAIN` | Crop signal. **It is often wrong for real photos. Never write "this is not cotton"** |
| `UNFAMILIAR_PHOTO` | Unlike V1's training photos |
| `SECOND_MODEL_DISAGREES`, `SECOND_MODEL_UNSURE` | Second opinion |
| `ENHANCED_COPY_DIFFERS` | The corrected copy led to another answer |
| `CHECK_MISSING` | A step failed or its model is missing |

## 3. Comparison of two photos

`POST /v1/observation-comparisons`, `multipart/form-data`: `current`, `current_observation`, and for a comparison also `previous` and
`previous_observation`. The observations are JSON text.

| Field of an observation | Needed |
| --- | --- |
| `observation_id`, `plant_id`, `farm_id`, `crop`, `observed_at` (with time zone) | Yes |
| `image_reference`, `prediction_reference`, `image_quality`, `model_version`, `expert_review_status` | No |

Other fields, such as coordinates, are refused.

| `comparison_status` | `change_status` | Text for people |
| --- | --- | --- |
| `NO_PREVIOUS_OBSERVATION` | null | "First photo of this plant" |
| `COMPARISON_UNRELIABLE` | null | "These photos cannot be compared". The reason is in `reasons` |
| `COMPARISON_RELIABLE` | `NO_SIGNIFICANT_VISIBLE_CHANGE` | "No clear visible change" |
| `COMPARISON_RELIABLE` | `POSSIBLE_PROGRESSION`, `POSSIBLE_IMPROVEMENT` | "Possible visible change. Please look at the plant". **Never "recovered" or "the treatment works"** |

## 4. Errors

The same format and codes as today.

| Status | Code | When |
| --- | --- | --- |
| 404 | `NOT_FOUND` | Switched off |
| 404 | `UNSUPPORTED_CROP` | Other crop chosen |
| 400, 413, 415 | As for `/predict` | Bad photo file |
| 422 | `INVALID_REQUEST` | Missing field or invalid observation |
| 503 | `MODEL_UNAVAILABLE` | V1 or the photo check is missing |
| 504 | `INFERENCE_TIMEOUT` | Longer than 12 seconds |

An unreadable `environmental_message` is no error: `environmental_context.status` is `INVALID`, and the photo is analysed.

## 5. Storage: a proposal, nothing is built

| Table | Fields | Rule |
| --- | --- | --- |
| `plants` | id, farm, crop, label | Belongs to one farmer |
| `plant_observations` | The fields of section 3 | Only the owner sees them |
| `observation_comparisons` | Both observations, statuses, values, versions | Never overwrite an old one |
| `research_cases` | The record of the answer, reference to the photo | **Only with the farmer's consent.** Otherwise throw it away |
| `research_case_labels` | Case, reviewer, label, time | Add only. Old labels stay |

A research case is never training data by itself. For that, the [dataset approval](../mlops/phase-8-training-pipeline) is needed.

## 6. Rights and privacy

| Topic | Rule |
| --- | --- |
| Who may call the addresses | Only the backend. The AI service has no login of its own yet ([decision 2](../integration-resolution/12_FINAL_PROJECT_DECISIONS.md)) |
| Does the photo belong to the user? | The backend must check this. The AI service cannot |
| Place | State and district only, inside the environment message. No GPS |
| Weather services, rainfall | Not available. A new source needs an agreed change of the environment contract |
| Pictures in the answer | Made new, without camera data and without the place. They still show the farmer's photo |
| Logs | Status, reasons and times. No file name, no photo, no observation text |

## 7. Tests for the backend, when it is time

1. Switched off: the app works as before.
2. Every status except `ACCEPTED`: no disease name on the screen.
3. `COMPARISON_UNRELIABLE`: no arrow and no trend.
4. Photo or observation of another farmer: refused before the AI service is called.
5. No consent: no research case is stored.
6. Error or timeout: no old result is shown as a new one.
