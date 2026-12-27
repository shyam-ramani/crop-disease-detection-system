# 8. Integration notes for Member 2

For Member 2. 26 December 2026. **We changed nothing in the backend, frontend or database.** Everything here is for you to decide and build.

## In short

After saving a prediction, the backend can call `POST /v1/recommendations` and show `message` and `warnings`. Today no answer contains advice. The [contract](05_API_CONTRACT.md) has the fields.

## What the integration needs

1. Send values from the stored AI response (`rawResponse`), never from the app.
2. For V2, the class is in `disease_prediction.predicted_class`. For a rejected photo, send null.
3. Send `low_confidence`. In V2, read the top-level field.
4. Send `state` only if you know it. `Farm` has a free-text `locationName`, but no state. Do not guess it.
5. Show items only when `recommendation_status` is `AVAILABLE`. Treat anything unknown as "no advice".
6. Set a short time limit. If the call fails, keep the prediction and show no advice.
7. If you store the answer, also store `recommendation_id`, `knowledge_base_version` and `engine_version`.
8. Keep the prediction and the recommendation in separate parts of the screen. A recommendation does not confirm the disease.

## One decision to make together

The backend already has an engine that gives advice from its own data. If both run, a farmer could read "no approved advice" and see disease-specific steps on the same page.

| Option | Effect |
| --- | --- |
| A. Use this engine for disease advice, and keep the backend's "consult an expert" text (our suggestion) | One rule for approval. Farmers see less advice for now |
| B. Keep the backend engine only | No integration work. Its "verified" does not mean expert approval |
| C. Run both | We advise against this |

## Things we noticed in the backend

| Finding | Where |
| --- | --- |
| Uncertain results still include the disease-specific advice after a warning. This is roadmap item HIGH-2 | [recommendation-engine.service.ts](../../../backend/src/services/recommendation-engine.service.ts), end of `buildEvidenceBackedRecommendations` |
| Rosette is marked verified in the seed data | [Earlier notes](../12_BACKEND_INTEGRATION_READINESS.md) |

## Mapping to your database

| Engine type | Your `RecommendationCategory` |
| --- | --- |
| `MONITORING` | `MONITORING` |
| `WATER_MANAGEMENT` | `IRRIGATION` |
| `NUTRITION` | `NUTRITION` |
| `CULTURAL_PRACTICE`, `FIELD_SANITATION` | `PREVENTION` |

This is a suggestion. Set `isVerified` to true only for items with `verification_status: EXPERT_APPROVED`.

## Still open between us

- API key for the AI service (roadmap CRIT-4).
- Whether farms should store a state or district.
- Who translates the messages into Gujarati, and who checks them.
