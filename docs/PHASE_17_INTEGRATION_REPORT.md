# Smart Crop Health — Phase 17 Shared Integration Verification Report

## 1. Purpose

This document tracks the integration boundary and verification state between **Member 1** (ML models, PyTorch evaluation, Knowledge Base, Crop Advisory, FastAPI inference service) and **Member 2** (Node.js/Express backend, PostgreSQL/Prisma, React SPA, S3/Local storage, IoT device management, MQTT ingestion worker, Virtual Sensor Simulator, CI/CD, Docker Compose).

---

## 2. Verified Software Integration Contracts (Mocked / Isolated Verification)

| Integration Boundary | Contract File / Endpoint | Verification Status | Evidence |
| :--- | :--- | :---: | :--- |
| Disease Classification (V1 & V2) | `POST /predict/{crop}`, `POST /v2/predict/{crop}` (`X-API-Key`, `X-Request-ID`) | VERIFIED (Mocked HTTP) | `ai-integration.test.ts`, `ai-reliability-v2.test.ts`, `ai-reliability-hardening.test.ts` |
| Image Sanitization & Upload Privacy | `backend/src/services/image-sanitizer.service.ts` + `storage.service.ts` | VERIFIED (Unit + Integration) | `image-sanitizer.test.ts`, `upload-sanitization.test.ts`, `storage-reliability.test.ts` |
| Agentic Advisory & Opt-in Integration | `backend/src/integrations/advisory/advisory.client.ts` | VERIFIED (Mocked HTTP) | `advisory.test.ts`, `prediction-decision.test.ts` |
| Agricultural Intelligence & Recommendations | `backend/src/services/agricultural-intelligence.service.ts` | VERIFIED (Mocked DB) | `agricultural-intelligence.test.ts`, `intelligence.test.ts` |
| Member 1 Environmental Risk Assessment | `POST /v1/disease-risk-assessments` (`diagnosisConfirmed: false`) | VERIFIED (Mocked HTTP) | `alerts.test.ts`, `shared-contract-smoke.test.ts` |
| IoT MQTT Ingestion, Dedup & Alerts | `v1/farms/{farmId}/devices/{deviceKey}/telemetry\|status\|commands\|ack` | VERIFIED (Unit + Integration) | `mqtt-telemetry.test.ts`, `devices.test.ts`, `telemetry.test.ts`, `shared-contract-smoke.test.ts` |
| Multi-Tenant Farm/Device/Data Isolation | All farmer endpoints (`FARMER A` vs `FARMER B` -> `HTTP 403`) | VERIFIED (Integration) | `security-audit.test.ts`, `devices.test.ts`, `alerts.test.ts`, `shared-contract-smoke.test.ts` |

---

## 3. Joint Live Environment Verification Required With Member 1

Because local macOS verification ran without live shared PostgreSQL/Mosquitto daemons or Member 1's downloaded `.pt` model checkpoints, complete the following live joint checklist together during team integration:

1. Start full stack cleanly with shared database credentials and FastAPI model artifacts:
   ```bash
   docker compose --profile simulator up --build -d
   ```
2. Verify Member 1 FastAPI loads trained Cotton & Groundnut checkpoints (`GET http://localhost:8000/ready` -> `"ready": true`).
3. Execute a live farmer journey (register -> farm -> crop -> compressed leaf upload -> real FastAPI classification -> intelligence guidance -> virtual simulator telemetry -> live dashboard SSE updates -> offline/reconnect alert -> environmental risk check -> logout).
4. Confirm post-deploy smoke script exits 0 against staging URL:
   ```bash
   ./scripts/ops/smoke-test.sh http://127.0.0.1:8080
   ```
