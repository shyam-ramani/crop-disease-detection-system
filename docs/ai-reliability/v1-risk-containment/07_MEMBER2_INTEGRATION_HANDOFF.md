# 07. Handoff to Member 2

For Member 2. 26 December 2026. We read your code and changed nothing. All points need the project lead's go-ahead.

> **Most urgent: show a disease name only if `prediction_status` is `ACCEPTED`.** The AI service already sends this field. Today, backend and app ignore it.

## Today and wanted

| # | Topic | Today | Wanted | Files |
| --- | --- | --- | --- | --- |
| 1 | **Name** | `predicted_class` is always shown and saved as the disease | Use `displayable_class`. If it is empty, show the message | `ai.types.ts`, `fastapi-ai.client.ts:396`, `prediction.service.ts:148` |
| 2 | **Advice** | An uncertain label gets a warning, then the advice for that disease | No disease advice, unless accepted | `recommendation-engine.service.ts:174`, `explanation.service.ts:62` |
| 3 | **"Healthy"** | Green badge, also if uncertain | Only if accepted. Better text: "No known disease seen" | `DiagnosePage.jsx:540`, `HistoryPage.jsx:301`, `DashboardPage.jsx:247` |
| 4 | **Top 3** | Always shown to the farmer | Only if accepted, or only for experts | `DiagnosePage.jsx:583`, `HistoryPage.jsx:436` |
| 5 | **Poor photo** | Not read. Looks like a normal result with "verified" advice | Tip and one new photo | `ai.types.ts`, app |
| 6 | **Crop choice** | Crop type wins silently over the crop record | Ask if they differ. Never change it automatically | `prediction.service.ts:75` and `:101`, `DiagnosePage.jsx:160` |
| 7 | **Wrong crop in the answer** | Accepted | Refuse if `crop` is not the crop that was asked | `fastapi-ai.client.ts:393` |
| 8 | **Upload limit** | App and backend 5 MB, AI service 10 MB | One agreed limit, or shrink photos in the app | `DiagnosePage.jsx:14`, `MAX_UPLOAD_SIZE_BYTES` |
| 9 | **Several photos** | Up to 5 accepted, only the first analysed | Say so, or accept only one | `prediction.service.ts:113` |
| 10 | **Test diagnoses** | `docker-compose.yml:52` uses made-up results unless told otherwise. `AI_FALLBACK_TO_MOCK` is read nowhere | Real service by default, or a clear "test data" sign | `docker-compose.yml` |

Severity is fine: you already take it from the farmer's observations and not from confidence.

**About point 8:** all 124 of our real camera photos in MPO format are over 5 MB. Shrinking also saves mobile data, but Member 1 must first check that predictions stay the same.

## How to handle each answer

| Answer | Name | Advice | Farmer sees | Next step |
| --- | --- | --- | --- | --- |
| `ACCEPTED` | Yes | Yes, general | Result, and "We did not check that this is a cotton leaf" | – |
| `LOW_CONFIDENCE`, `AMBIGUOUS` | **No** | **No** | `advisory_message` | One more photo, then KVK |
| `REVIEW_REQUIRED` with `BLURRY`, `TOO_DARK` or `OVEREXPOSED` | **No** | **No** | "The photo is not clear enough." **`advisory_message` is empty today** | One more photo |
| `REVIEW_REQUIRED` with `UNVERIFIED_LABEL` | **No** | **No** | `advisory_message` | KVK |
| `UNKNOWN` (V2 only, off) | **No** | **No** | "We could not judge this photo." | One more photo, then KVK |
| No status or an unknown one | Only if `low_confidence` is false and there is no status at all | Same | As uncertain | – |
| `400`, `413`, `415` | No | No | What is wrong with the file | Other photo |
| `503`, `504`, `502` | No | No | "Please try again later." | **Do not blame the photo** |

If a quality reason comes with `LOW_CONFIDENCE`, show the text for the poor photo.

**Never write** "This is not cotton", "The plant is healthy" after a held-back result, or "sent to an expert".

**Suggested text, for a fluent speaker to translate:**

- Uncertain: "We cannot name the problem from this photo. Please take one more sharp photo of a single leaf in daylight."
- After the second photo: "We cannot help with these photos. Please ask your KVK or agriculture office. Do not spray because of this result."
- Contradicting crop: "Your record says groundnut, but you chose cotton. Which plant is in the photo?"

## History

| Save | Today |
| --- | --- |
| Crop chosen by the farmer | Only inside the raw answer and in the text "Cotton - …". A column of its own would be clearer |
| Status, reasons, `prediction_id`, `model_version` | In the raw answer. The model version column always says "1.0.0" |
| Held-back results | Saved with a disease name. Save them without one, and keep the raw answer |
| First and second photo | Not linked |
| Old predictions without a status | Use `low_confidence`. Do not rewrite old rows |

The search in the history also finds diseases by name, so held-back names must not be saved in `predictedDisease`. That column may already be empty, so **no database change is needed for this**.

## Tests to add

| # | Test | Passes if |
| --- | --- | --- |
| 1 | Each status through client, service, app, history and dashboard | Only `ACCEPTED` shows a name |
| 2 | Uncertain "healthy" | No green badge, no "healthy" |
| 3 | Rosette and poor photo with confidence 0.99 | No name, no disease advice |
| 4 | Unknown status, missing status | As in the table above |
| 5 | Crop record and crop type: same, different, no record, wheat | Question only for "different" and wheat |
| 6 | Answer for another crop | `502`, nothing saved as a disease |
| 7 | Photo just under and over the limit | Same message in app and backend |
| 8 | AI service off, or slow | Not shown as a photo problem |

## Dependencies

- Points 1 to 4, 6, 7, 9 and 10 need nothing from Member 1.
- Point 5 works today with `decision_reasons`. The text and an extra flag come with [our proposed change](05_PROPOSED_AI_DECISION_CONTRACT.md#proposed-changes-in-the-ai-service), after approval.
- Our contract test must be extended together with your changes. It uses your real client.

## Accepted when

1. No page shows a disease name, "healthy" or disease advice for a held-back result.
2. No error is shown as a result.
3. A contradicting crop choice always leads to a question.
4. All tests above pass, and the existing backend and app tests still pass.
5. V2 stays off.
