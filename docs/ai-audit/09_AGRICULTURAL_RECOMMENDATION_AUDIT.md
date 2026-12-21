# 09 — Agricultural Recommendation Engine Audit

> **Status:** Verified directly from `backend/src/integrations/ai/fastapi-ai.client.ts` and `backend/prisma/schema.prisma`.

## 1. Current Recommendation Implementation Audit

In `backend/src/integrations/ai/fastapi-ai.client.ts` (`buildCropServiceRecommendations()`):

| Audit Question | Verified Answer |
| --- | --- |
| **Hardcoded or dynamic?** | **Hardcoded generic templates** inside `fastapi-ai.client.ts` (TypeScript code, not database-driven). |
| **Linked to specific disease classes?** | **No.** All diseased predictions receive the exact same two generic recommendations (`"Inspect field for ${diseaseLabel}"` and `"Reduce prolonged leaf wetness"`), regardless of whether the disease is fungal, bacterial, viral, pest damage, or herbicide injury! |
| **Does severity affect recommendations?** | **No.** Severity (`LOW`/`MEDIUM`/`HIGH`/`NONE`) is computed solely from confidence thresholds (`>= 0.9` → `HIGH`, `>= 0.7` → `MEDIUM`, `< 0.7` → `LOW`), which is **clinically incorrect** (high confidence ≠ high disease severity!). |
| **Are regional agricultural conditions considered?** | **No.** No country, state, climate, soil, growth stage, or local regulatory rules are factored in. |
| **Are credible agricultural sources linked?** | **No.** Every recommendation currently sets `source: "FastAPI Inference Guidance"` and `isVerified: true` — **misleading**, because the text is not verified by an agronomist or linked to an extension bulletin! |

## 2. Critical Semantic Bugs Found

1. **Confidence ≠ Severity:** Mapping `confidence >= 0.90` to `severity = "HIGH"` means a mild, early-stage leaf spot detected with 95% confidence is labeled `HIGH` severity, while a severe disease photographed slightly out of focus (65% confidence) is labeled `LOW`.
2. **Wrong treatment advice for non-fungal/abiotic classes:** Recommending *"Avoid overhead watering to reduce leaf wetness"* is irrelevant for `herbicide_growth_damage` (abiotic), `leaf_hopper_jassids` (insect pest), or `nutrition_deficiency`.
3. **Hardcoded `isVerified: true`:** Generic fallback text should **never** be marked `isVerified: true`.

## 3. Recommended Architecture for a Credible Knowledge Base

Replace hardcoded code templates with a **structured, versioned PostgreSQL table** (`disease_knowledge_base`) seeded from peer-reviewed agricultural extension sources:

- **Fields per `(crop, disease_class, region?)`:**
  - `causal_agent_type`: `FUNGAL | BACTERIAL | VIRAL | PEST | ABIOTIC | NUTRIENT | HEALTHY`
  - `symptoms_summary`: Verified visual description for farmer cross-checking.
  - `cultural_practices`: Non-chemical first-line management (sanitation, spacing, rotation, resistant varieties).
  - `monitoring_steps`: What to check next in the field (e.g., underside of leaves for jassids, vascular discoloration for Fusarium wilt).
  - `chemical_guidance_note`: **Do NOT invent doses.** Reference consulting a licensed local agronomist / government-approved label (e.g., CIBRC in India, EPA in US).
  - `source_title` + `source_url` (e.g., ICAR, ICRISAT, university extension bulletins).
  - `reviewed_by` + `reviewed_at` + `is_verified` (defaults to `false` until agronomist sign-off).

## 4. Separating Severity from Confidence

- Rename current confidence-derived urgency to `predictionConfidenceLevel` (or keep severity as `UNKNOWN / NOT_ASSESSED` until a real lesion-area segmentation model or user-reported severity input is implemented).
- Clearly distinguish **how sure the model is** from **how badly the plant is infected**.
