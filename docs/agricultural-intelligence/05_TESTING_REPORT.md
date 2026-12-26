# 05 — Phase 2 Testing & Verification Report

This report documents the automated verification executed for **Phase 2 — Member 2: Agricultural Intelligence & Recommendation Engine** on branch `ramit` (synced with `origin/main` commit `5dc7ac0`).

---

## 1. Execution Summary

| Check | Command | Outcome | Observed Result |
| --- | --- | --- | --- |
| Prisma Schema Validation | `cd backend && npm run prisma:validate` | **PASS** | Schema at `prisma/schema.prisma` valid |
| Prisma Client Generation | `cd backend && npm run prisma:generate` | **PASS** | Generated Prisma Client v7.10.1 |
| Backend TypeScript Check | `cd backend && npm run typecheck` | **PASS** | Strict mode (`tsc --noEmit`), 0 errors |
| Backend ESLint | `cd backend && npm run lint` | **PASS** | 0 errors, 0 warnings |
| Backend Vitest Suite | `cd backend && npm test` | **PASS** | **24 / 24** test files, **115 / 115** tests passed (mocked repositories) |
| Backend Production Build | `cd backend && npm run build` | **PASS** | `tsc -p tsconfig.build.json` compiled cleanly |
| Frontend ESLint | `cd frontend && npm run lint` | **PASS** | 0 errors, 0 warnings |
| Frontend Unit Tests | `cd frontend && npm test` | **PASS** | **2 / 2** suites, **7 / 7** tests passed (`node --test`) |
| Frontend Production Build | `cd frontend && npm run build` | **PASS** | Vite built `dist/` (`367ms`) |
| Live PostgreSQL E2E | — | **NOT RUN LOCALLY** | Vitest tests mock Prisma repositories; live PostgreSQL 16 migration & seed execution runs in GitHub Actions (`backend-ci`) |

---

## 2. Phase 2 Required Scenario Coverage Matrix

| # | Required Test Scenario | Automated Test File(s) | Verified Assertion |
| --- | --- | --- | --- |
| 1 | **Known disease with verified knowledge** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/integration/intelligence.test.ts` | Verified `cotton/bacterial_blight` returns `Xanthomonas citri pv. malvacearum`, `isVerified: true`, TNAU source citation, `actionSteps`, `safetyPrecautions`, and `India` regional context |
| 2 | **Unknown disease** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/integration/intelligence.test.ts` | Returns `verificationStatus: "UNAVAILABLE"`, `isVerified: false`, and exact fallback `"Verified recommendation is currently unavailable. Consult a qualified agricultural expert."` |
| 3 | **Missing recommendation source** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/unit/seed.test.ts` | Rejects knowledge entries with `sources: []` from verified recommendations and validates all seeded recommendations contain non-empty `sourceTitle` |
| 4 | **Unverified treatment (`MIXED` / `isVerified: false`)** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/unit/seed.test.ts` | `cotton/leaf_reddening` (`MIXED`, `isVerified: false`) is excluded from autonomous verified guidance and falls back safely; seed assertions verify zero fabricated chemical dosages |
| 5 | **Invalid crop / disease combination** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/integration/intelligence.test.ts` | Unknown/invalid pair returns `"Verified recommendation is currently unavailable. Consult a qualified agricultural expert."` from `/assess` and HTTP `404 NOT_FOUND` from `GET /diseases/:crop/:diseaseKey` |
| 6 | **Missing severity evidence** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/integration/intelligence.test.ts`, `backend/tests/integration/predictions.test.ts` | Photo-only high-confidence prediction (`0.99`), `lowConfidence: true`, and conflicting healthy/systemic observations all return `severity: null`, `status: "UNDETERMINED"`, and exact message `"Severity cannot be reliably determined from the available information."`; structured `fieldEvidence` assesses severity independently of confidence |
| 7 | **Farmer-friendly explanation** | `backend/tests/unit/agricultural-intelligence.test.ts`, `backend/tests/integration/predictions.test.ts` | Verifies deterministic `whatItIs`, `visibleSymptoms`, `whyInspectionMatters`, `recommendedActions`, and `doNotDoWithoutExpert` across normal, low-confidence, and unknown cases |
| 8 | **Authorization & data access** | `backend/tests/integration/intelligence.test.ts`, `backend/tests/integration/predictions.test.ts`, `backend/tests/integration/e2e-flow.test.ts` | Enforces `401 Unauthorized` without JWT across all `/api/v1/intelligence/*` endpoints and `403 Forbidden` when another farmer accesses owned farms, crops, images, or predictions |

---

## 3. Verified Agricultural Sources Used

- **Tamil Nadu Agricultural University (TNAU) Agritech Portal** (`https://agritech.tnau.ac.in`): Cotton diseases (Bacterial Blight, Alternaria Leaf Spot, Fusarium Wilt, Verticillium Wilt, Leaf Curl Virus), Cotton pests (Leafhopper / Jassids), and Groundnut diseases (Early Leaf Spot, Late Leaf Spot, Rust, Alternaria Leaf Disease, Rosette Disease).
- **Member 1 Dataset & AI Audit Artifacts** (`ml/datasets/reports/label-mapping.md`, `docs/ai-audit/09_AGRICULTURAL_RECOMMENDATION_AUDIT.md`, `docs/ai-audit/14_AI_FAILURE_ANALYSIS.md`, `docs/ai-audit/17_AI_RELIABILITY_ARCHITECTURE.md`): Canonical Cotton (10) & Groundnut (8) class keys and mixed/uncertain class separation (`leaf_reddening`, `leaf_variegation`).

---

## 4. Remaining Limitations & Integration Boundary Notes

1. **No Autonomous Dosage Prescriptions:** By safety design, no specific pesticide/fungicide dosage rates (`ml/L`, `g/acre`) are prescribed automatically; chemical actions direct farmers to licensed extension personnel or approved regional labels.
2. **Mixed Symptom Labels:** `cotton/leaf_reddening` and `cotton/leaf_variegation` remain intentionally marked `isVerified: false` until physical field inspection or finer-grained models distinguish pest burn vs nutrient/abiotic stress.
3. **Member 1 `FastApiAiClient` Boundary:** Member 1's `backend/src/integrations/ai/fastapi-ai.client.ts` still contains `inferSeverity()` and `buildCropServiceRecommendations()` tested directly by `backend/tests/unit/ai-integration.test.ts`. `backend/src/services/prediction.service.ts` resolves this via an interface boundary, discarding adapter severity/templates and persisting only grounded PostgreSQL knowledge, evidence-based severity, and deterministic explanations.
4. **Prettier Format Check:** Two files from Member 1's earlier PR #15 (`backend/src/errors/AppError.ts` and `backend/src/integrations/ai/fastapi-ai.client.ts`) were intentionally left untouched and have minor Prettier style warnings under repo-wide `npm run format:check`.
