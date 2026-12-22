# 01 — Disease Knowledge Base Design

## 1. Purpose

Replace hardcoded TypeScript disease templates with a normalized, PostgreSQL-backed **Disease Knowledge Base** (`disease_knowledge_base`) managed by Member 2 independently of Member 1's ML training pipeline.

Every entry separates:
1. Verified disease pathology and visual cross-check symptoms
2. Non-chemical prevention and field inspection methods
3. Evidence-backed management actions (without fabricated chemical dosages)
4. Explicit verification state, trusted institution references, and regional applicability

---

## 2. Normalized Relational Schema (`backend/prisma/schema.prisma`)

### New Enum
- `CausalAgentType`: `FUNGAL | BACTERIAL | VIRAL | PEST | ABIOTIC | NUTRIENT | MIXED | HEALTHY`

### New Models

| Table | Prisma Model | Key Fields & Purpose |
| --- | --- | --- |
| `disease_knowledge_base` | `DiseaseKnowledge` | Unique `(crop, diseaseKey)`, `diseaseName`, optional `scientificName` (only when verified), `causalAgentType`, `summary`, `symptoms[]`, `affectedPlantParts[]`, `causes`, `favorableConditions`, `preventionMethods[]`, `inspectionGuidance[]`, `treatmentLimitations[]`, `isVerified`, `verifiedBy`, `lastVerifiedAt` |
| `disease_references` | `DiseaseReference` | Normalized references per disease (`diseaseKnowledgeId` FK), `title`, `organization`, `url`, `publishedYear`, `notes` |
| `disease_recommendation_templates` | `DiseaseRecommendationTemplate` | Normalized grounded guidance (`diseaseKnowledgeId` FK), `title`, `category` (`PREVENTION \| MONITORING \| TREATMENT \| IRRIGATION \| NUTRITION`), `priority`, `explanation`, `actionSteps[]`, `safetyPrecautions[]`, `limitations`, `sourceTitle`, `sourceUrl`, `isVerified`, `lastVerifiedAt` |
| `regional_disease_guidance` | `RegionalDiseaseGuidance` | Geographic applicability (`diseaseKnowledgeId` FK, unique `[diseaseKnowledgeId, region]`), `region`, `season`, `guidanceNotes`, `regulatoryNote`, `sourceTitle`, `sourceUrl`, `isVerified` |

### Additive Updates to Existing Tables
- **`predictions` (`Prediction`):**
  - `severityAssessment Json?` (`severity_assessment`) — structured evidence-based assessment object (`status`, `severity`, `basis`, `message`, `canDetermineFieldSeverity`, `evidenceSummary`). Existing nullable `severity DiseaseSeverity?` column is preserved and populated **only** from disease evidence (never from model confidence).
  - `farmerExplanation Json?` (`farmer_explanation`) — deterministic, grounded farmer-friendly explanation snapshot saved with the diagnosis.
- **`recommendations` (`Recommendation`):**
  - Keeps existing `id`, `predictionId`, `title`, `category`, `description`, `priority`, `isVerified`, `source`, `createdAt`.
  - Adds nullable/normalized metadata: `knowledgeId` (`disease_knowledge_base.id` FK, `onDelete: SetNull`), `explanation`, `actionSteps Json?`, `safetyPrecautions Json?`, `sourceUrl`, `applicableCrop`, `applicableDisease`.

---

## 3. Verification & Safety Discipline

1. **No hardcoded `isVerified: true` without a source:** A `DiseaseRecommendationTemplate` is only treated as verified when `isVerified === true`, `sourceTitle` is non-empty, and the parent `DiseaseKnowledge` entry is verified (`isVerified === true`) with at least one `DiseaseReference`.
2. **Mixed / Uncertain ML Classes (`leaf_reddening`, `leaf_variegation`):** As documented in `ml/datasets/reports/label-mapping.md`, these visual symptoms have multiple possible causes (jassid feeding, magnesium/nitrogen stress, moisture/thermal stress, or viral/abiotic factors). They are explicitly flagged `causalAgentType: MIXED` and `isVerified: false` for autonomous treatment advice, directing farmers to inspect plant parts and consult a qualified agricultural expert.
3. **No invented dosages:** Chemical interventions are never fabricated with ad-hoc dosages; any chemical option notes only that licensed extension or regulatory label advice (e.g., CIB&RC / state agricultural university) must be followed.

---

## 4. Planned Implementation Files (Phase 2.3 – 2.7)

### To Create
- `backend/prisma/migrations/20261222000000_agricultural_intelligence/migration.sql`
- `backend/prisma/knowledge-seed.ts`
- `backend/src/repositories/disease-knowledge.repository.ts`
- `backend/src/services/agricultural-intelligence.service.ts`
- `backend/src/services/severity-assessment.service.ts`
- `backend/src/services/recommendation-engine.service.ts`
- `backend/src/services/explanation.service.ts`
- `backend/src/validators/intelligence.validator.ts`
- `backend/src/controllers/intelligence.controller.ts`
- `backend/src/routes/intelligence.routes.ts`
- `backend/tests/unit/agricultural-intelligence.test.ts`
- `backend/tests/integration/intelligence.test.ts`
- `frontend/src/services/intelligence.service.js`
- `docs/agricultural-intelligence/05_TESTING_REPORT.md`

### To Modify
- `backend/prisma/schema.prisma`, `backend/prisma/seed.ts`
- `backend/src/validators/prediction.validator.ts`
- `backend/src/repositories/prediction.repository.ts`
- `backend/src/services/prediction.service.ts`
- `backend/src/routes/index.ts`, `backend/src/docs/openapi.ts`
- `backend/tests/integration/predictions.test.ts`, `backend/tests/integration/e2e-flow.test.ts`, `backend/tests/unit/seed.test.ts`
- `frontend/src/pages/DiagnosePage.jsx`, `frontend/src/pages/HistoryPage.jsx`
