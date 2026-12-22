# 02 — Evidence-Backed Recommendation Engine & Integration Plan

## 1. Existing System Conflict Analysis (Audit Alignment)

Per `docs/ai-audit/09_AGRICULTURAL_RECOMMENDATION_AUDIT.md`, the adapter in `backend/src/integrations/ai/fastapi-ai.client.ts` contains two audit defects:
1. `inferSeverity(isHealthy, confidence)` sets `severity` from softmax confidence (`>= 0.9 -> HIGH`, `>= 0.7 -> MEDIUM`).
2. `buildCropServiceRecommendations()` returns hardcoded generic text (`"Inspect field for ..."`, `"Reduce prolonged leaf wetness"`) marked `isVerified: true` with `source: "FastAPI Inference Guidance"` regardless of pathogen/pest/abiotic type.

### Conflict Report & Interface-Based Alternative
- `backend/src/integrations/ai/fastapi-ai.client.ts` and `backend/tests/unit/ai-integration.test.ts` were updated in Member 1's PR #15 (`ffbb2a5`), and `tests/unit/ai-integration.test.ts` directly asserts `severity: "HIGH"` / `"MEDIUM"` on `FastApiAiClient.predictDisease()`.
- **Interface-based resolution:** Rather than modifying Member 1's `ai-service/` or breaking `FastApiAiClient` unit contract expectations, `prediction.service.ts` treats the AI adapter (`ai.service.ts`) strictly as an **ML classification transport** returning `(predictedDisease, isHealthy, confidence, rawResponse)` and delegates all severity scoring, verified recommendation resolution, and farmer explanation to Member 2's **Agricultural Intelligence Layer** (`agricultural-intelligence.service.ts`).
- Persisted `Prediction` and `Recommendation` records in PostgreSQL **never** store confidence-derived severity or unverified hardcoded `FastAPI Inference Guidance` templates.

---

## 2. Retrieval & Verification Rules

Given `(crop, predictedDisease, isHealthy, confidence, rawResponse, region?, fieldEvidence?)`:

1. **Normalize Crop & Disease Keys:** Extract canonical `(crop, diseaseKey)` from `rawResponse.crop` / `rawResponse.predicted_class` (when present) or parse `"Crop - Disease"` strings into snake_case keys (e.g., `"Cotton - Bacterial Blight"` → `crop="cotton"`, `diseaseKey="bacterial_blight"`).
2. **PostgreSQL Knowledge Lookup:** Fetch `DiseaseKnowledge` including `sources`, `recommendations`, and optional `regionalGuidance` (filtered by farmer/farm `region` when supplied).
3. **Low-Confidence Gate:** If `rawResponse.low_confidence === true` or `confidence < 0.70`, emit a monitoring precaution recommending a clear close-up re-capture and expert inspection before any field intervention, while keeping verified knowledge attached only as reference context (`verificationStatus: "UNVERIFIED"`).
4. **Source & Verification Gate:**
   - Verified guidance **must** have `template.isVerified === true`, `knowledge.isVerified === true`, a non-empty `sourceTitle` (with parent `DiseaseReference`), `actionSteps.length > 0`, and `safetyPrecautions.length > 0`.
   - Any candidate recommendation missing a trusted source or failing verification is **rejected** from verified status.
5. **Mandatory Fallback When Reliable Evidence Is Unavailable:**
   When a disease is unknown, unsupported, unverified (`mixed_or_uncertain`), or lacks trusted sourced recommendations, the engine returns an unverified fallback recommendation whose message is strictly:
   > `"Verified recommendation is currently unavailable. Consult a qualified agricultural expert."`

---

## 3. Farmer-Friendly Explanation Service (`explanation.service.ts`)

Uses deterministic, grounded templates populated exclusively from verified DB fields (no external LLM API calls or paid dependencies):
- `whatItIs`: Plain-language summary of crop, condition, and causal agent (plus confidence caveat).
- `visibleSymptoms`: Observable field symptoms for farmer cross-checking.
- `whyInspectionMatters`: Why a single leaf photo cannot confirm whole-field cause/severity.
- `recommendedActions`: Grounded preventive/monitoring steps from verified guidance.
- `doNotDoWithoutExpert`: Explicit safety warnings against unverified chemical sprays, unlabelled mixes, or treatment on uncertain predictions.
