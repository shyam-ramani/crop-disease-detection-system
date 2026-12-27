# 12. Backend integration readiness

For Member 2. How the backend's disease information relates to the new knowledge base, and how to connect them. **We changed nothing in `backend/`;** the code changes here are suggestions.

**Do these first:** items 1 and 2 under [Suggested backend changes](#suggested-backend-changes). They stop the app from calling rosette a verified diagnosis.

## The two sources today

| | Backend (`knowledge-seed.ts`) | Knowledge base (AI service) |
| --- | --- | --- |
| Entries | 18, one per model class | 38, including 23 diseases no current model knows |
| Served at | `/api/v1/intelligence`, with login | `/v1/knowledge`, no login; call it only from the backend |
| Region | India | Gujarat, with evidence from elsewhere labelled |
| Sources | Mostly one general page or homepage per entry | A direct link for each point |
| Trust marks | `isVerified`: true for 16 of 18 | Evidence status and expert approval, kept separate |
| Chemicals | None | Stored for review, never returned until approved |
| Action steps for farmers | Yes, structured | Short points only |

`isVerified: true` in the backend means "matched to a reference". **No agriculture expert has approved either source.** Avoid showing "verified" to farmers as if one had.

## ID mapping

`backend_disease_key` in each entry holds the backend key. `alternaria_leaf_spot` exists for both crops, so always match on **crop and key together**.

| Crop | Backend key and model class | Knowledge base ID | How to use it |
| --- | --- | --- | --- |
| Cotton | `bacterial_blight` | `COTTON_BACTERIAL_BLIGHT` | Same disease |
| Cotton | `alternaria_leaf_spot` | `COTTON_ALTERNARIA_LEAF_SPOT` | Same disease |
| Cotton | `fusarium_wilt` | `COTTON_FUSARIUM_WILT` | Same disease |
| Cotton | `verticillium_wilt` | `COTTON_VERTICILLIUM_WILT` | Same disease |
| Cotton | `curl_virus` | `COTTON_LEAF_CURL_DISEASE` | Same disease |
| Cotton | `herbicide_growth_damage` | `COTTON_HERBICIDE_INJURY` | Same problem |
| Cotton | `leaf_hopper_jassids` | `COTTON_LEAFHOPPER_INJURY` | Same problem |
| Cotton | `leaf_reddening` | `COTTON_LEAF_REDDENING` | Same problem |
| Cotton | `leaf_variegation` | `COTTON_LEAF_VARIEGATION` | Both say the cause is unknown |
| Cotton | `healthy` | None | Keep the backend text |
| Groundnut | `early_leaf_spot` | `GROUNDNUT_EARLY_LEAF_SPOT` | Same disease |
| Groundnut | `late_leaf_spot` | `GROUNDNUT_LATE_LEAF_SPOT` | Same disease |
| Groundnut | `leaf_spot_combined` | `GROUNDNUT_EARLY_LEAF_SPOT` and `GROUNDNUT_LATE_LEAF_SPOT` | Two possible diseases. Do not pick one |
| Groundnut | `rust` | `GROUNDNUT_RUST` | Same disease |
| Groundnut | `alternaria_leaf_spot` | `GROUNDNUT_ALTERNARIA_LEAF_DISEASE` | Same disease |
| Groundnut | `rosette_virus` | `GROUNDNUT_ROSETTE`, `GROUNDNUT_BUD_NECROSIS`, `GROUNDNUT_PEANUT_CLUMP` | **Not a diagnosis.** Show the safe message (document 10) |
| Groundnut | `nutrition_deficiency` | `GROUNDNUT_IRON_CHLOROSIS` | Iron is one possible cause. The class does not say which nutrient |
| Groundnut | `healthy` | None | Keep the backend text |

The other 23 entries have `backend_disease_key: null`. They are new information for a disease library, not predictions.

## Duplicate and conflicting content

15 knowledge base entries cover the same subject as a backend entry. Where they differ:

| Backend entry | Difference | Suggestion |
| --- | --- | --- |
| `rosette_virus` | Backend calls it verified. The knowledge base says rosette is not confirmed in India | Set `isVerified: false`; use the safe message |
| `nutrition_deficiency` | Backend covers nutrient shortage in general; the knowledge base covers only iron | Keep the backend text; link to iron as one possibility |
| `leaf_spot_combined` | Exists only in the backend | Keep it, and link to both leaf spots |
| Both `alternaria_leaf_spot` entries | The species named are not the same | Ask the expert which species to name |
| `curl_virus` | Backend says whitefly is the only carrier | Ask the expert |
| All entries | The backend cites general pages; the knowledge base cites the exact page | Add the direct links |

Keep `healthy`, the action steps and the severity logic in the backend. The knowledge base has none of these.

## Suggested backend changes

1. **Rosette seed.** In `backend/prisma/knowledge-seed.ts`, set `isVerified: false` on `rosette_virus` and on its recommendation, then reseed. We tried this on a copy of the data: the backend then returns only "Consult a Qualified Agricultural Expert", for V1 and V2. It also covers the disease page. That page needs it because `getDiseaseKnowledgeDetail` always assumes a confident result.
2. **V2 low-confidence flag.** `prediction.service.ts:136` and `agricultural-intelligence.service.ts:156` read only `rawResponse.low_confidence`. In V2 the flag is inside `disease_prediction`, so **every** uncertain V2 result is treated as confident, not only rosette. Use the existing helper:

   ```ts
   lowConfidence: extractLowConfidenceFlag(inference.rawResponse),
   ```

   `DiagnosePage.jsx:267` and `HistoryPage.jsx:425` in the app have the same problem. **Fix this before setting `ENABLE_AI_RELIABILITY_V2`.**
3. **Show the safe message.** When `diagnosis_status` is `EXPERT_VERIFICATION_REQUIRED`, show `advisory_message` instead of the disease name and hide the disease-specific steps. Add both fields as optional to the two response schemas in `ai.types.ts`:

   ```ts
   diagnosis_status: z.string().nullable().optional(),
   advisory_message: z.string().nullable().optional(),
   ```

## Connecting the knowledge API

Full endpoint list: document 07.

1. After a prediction, call `GET /v1/knowledge/crops/{crop}/classes/{predicted_class}`.
2. If `diagnosis_status` is set, show `advisory_message` and stop.
3. If `mapping_status` is `mapped`, load `/v1/knowledge/diseases/{disease_id}`. For other values, follow the table in document 07.
4. For advice, call `/treatment?confidence=` with the prediction's confidence.
5. If the call fails or returns 503, use the backend's own text. A knowledge failure must never fail a prediction.
6. Save `kb_version` with any advice you store.
7. Show an "expert review pending" label while `expert_review_status` is `pending`.
8. Skip fields marked `not_available`. If a point has a `review_note`, treat it as unsettled and do not show it to farmers.

Start with the disease library pages, where mistakes are easier to spot. Change prediction advice only after expert review.

## Response examples

Taken from the running service on 26 December 2026, shortened.

A rosette prediction from V1, `POST /predict/groundnut`:

```json
{
  "success": true,
  "crop": "groundnut",
  "predicted_class": "rosette_virus",
  "confidence": 0.5645,
  "low_confidence": true,
  "confidence_note": "Possible viral symptoms detected. ...",
  "requires_expert_review": true,
  "diagnosis_status": "EXPERT_VERIFICATION_REQUIRED",
  "advisory_message": "Possible viral symptoms detected. This result is not a confirmed diagnosis for your region. Do not spray based only on this result. Please consult a qualified agricultural expert."
}
```

The same photo from V2. The flags are nested, and `low_confidence` is `true` although `confidence` is high:

```json
{
  "gate_status": "ACCEPTED",
  "disease_prediction": {
    "predicted_class": "rosette_virus",
    "confidence": 0.9979,
    "low_confidence": true,
    "diagnosis_status": "EXPERT_VERIFICATION_REQUIRED"
  },
  "requires_expert_review": true
}
```

A normal prediction has `"diagnosis_status": null` and `"advisory_message": null`.

`GET /v1/knowledge/crops/groundnut/classes/rosette_virus`:

```json
{
  "kb_version": "1.2.0",
  "expert_review_status": "pending",
  "crop": "groundnut",
  "class_name": "rosette_virus",
  "mapping_status": "label_disputed",
  "diagnosis_status": "EXPERT_VERIFICATION_REQUIRED",
  "advisory_message": "Possible viral symptoms detected. ...",
  "diseases": [
    {"disease_id": "GROUNDNUT_ROSETTE", "display_name": "Groundnut rosette", "regional_relevance": "not_reported"},
    {"disease_id": "GROUNDNUT_BUD_NECROSIS", "display_name": "Peanut bud necrosis disease", "regional_relevance": "high"},
    {"disease_id": "GROUNDNUT_PEANUT_CLUMP", "display_name": "Peanut clump disease", "regional_relevance": "unverified"}
  ]
}
```

## Backward compatibility

What the AI service keeps stable:

- All existing endpoints, fields, class names and class order.
- New fields are optional and can be ignored.
- **One behaviour change:** `low_confidence` is always `true` for `rosette_virus`, whatever the confidence. Do not assume it means "below 0.70"; read `confidence` for the number.
- V2 stays off by default.

What we ask the backend to keep:

- The `/api/v1/intelligence` paths and response fields that the app uses.
- The backend keys, because saved predictions contain them. Store the knowledge base ID beside the key; do not replace it.
- Old saved rosette predictions. Show the safe message when they are viewed, without rewriting history.

## Readiness

| Item | State |
| --- | --- |
| Knowledge API | Ready and tested |
| ID mapping | Ready. A test checks that every backend key exists in the seed file |
| Rosette flag | Ready in the AI service. V1 is already downgraded by the current backend |
| Backend changes 1 to 3 | Waiting for Member 2 |
| Decision on which text the app shows | Waiting for the team |
| Expert approval | Not started |
