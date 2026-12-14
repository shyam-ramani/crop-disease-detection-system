# Smart Crop Health

Smart Crop Health is a web application in development for managing farms, tracking planting cycles and assessing crop health from leaf photos. Later releases will add reviewed crop guidance and field sensor data.

**Status — Phase 1.** Candidate datasets have been downloaded for chilli, tomato, cotton, groundnut and wheat. Dataset quality and model performance are pending evaluation. The architecture, endpoints and setup below describe the planned implementation.

[Architecture](#system-design) · [Local setup](#local-setup) · [API contract](#api-contract) · [Roadmap](#roadmap) · [Testing](#testing) · [Contributing](#contributing)

## First release

A farmer signs in, creates a farm, adds a crop, uploads a photo and sees a clearly labelled demo result. After refreshing the page, the farmer can reopen that result in history. A second account cannot access the first farmer's records or images. This demo should work with the AI service and all hardware offline.

## Repository structure

| Directory | Purpose |
|---|---|
| `frontend/` | Responsive interface built with React, Vite, TypeScript, Tailwind CSS, shadcn/ui and TanStack Query |
| `backend/` | Node.js and Express API, TypeScript, Prisma and PostgreSQL migrations |
| `ai-service/` | Python and FastAPI inference service |
| `ml/` | Dataset audits, PyTorch training, evaluation and model metadata |
| `docs/contracts/` | Versioned request, response and telemetry examples |
| `iot/simulator/` | Virtual devices and MQTT test scenarios |
| `iot/firmware/` | ESP32 firmware and sensor drivers |
| `iot/calibration/` | Calibration procedures and field validation records |

## System design

The diagram includes planned components. The dashed connections are reserved for later phases.

```mermaid
flowchart TD
    Web["Farmer web app"] --> API["Express API"]
    API --> DB[("PostgreSQL")]
    API --> Store["Private image storage"]
    API --> Adapter["Prediction adapter"]
    Adapter --> Mock["Local demo fixture"]
    Adapter -.-> AI["FastAPI inference"]
    API -.-> Advice["Reviewed crop guidance"]
    Sim["Sensor simulator"] -.-> Broker["MQTT broker"]
    Device["ESP32"] -.-> Broker
    Broker -.-> Worker["Telemetry ingestion"]
    Worker -.-> DB
```

The browser talks to Express. Express checks access, stores the photo privately and sends the image to the selected prediction adapter. Only the application backend writes farmer records. The AI service returns a prediction and model version. The application keeps the original result when models change.

### Backend conventions

Keep every router in **`backend/src/routes/`**. Group the remaining files by responsibility using the same feature name across layers.

| Location under `backend/` | Example | Responsibility |
|---|---|---|
| `src/routes/` | `farm.routes.ts` | HTTP methods, paths and middleware order |
| `src/middlewares/` | `validate.middleware.ts` | Shared request handling, authentication and errors |
| `src/validators/` | `farm.validator.ts` | Zod schemas and inferred input types |
| `src/controllers/` | `farm.controller.ts` | Translate validated requests and service results into HTTP responses |
| `src/services/` | `farm.service.ts` | Ownership checks, business rules and transactions |
| `src/repositories/` | `farm.repository.ts` | Prisma queries scoped to the authenticated owner |
| `src/integrations/` | `ai/`, `storage/` | External clients, local mocks, timeouts and error handling |
| `src/config/` | `env.ts`, `logger.ts` | Validated settings, database connection and Pino logging |
| `src/errors/`, `src/utils/` | `AppError.ts`, `api-response.ts` | Error codes and consistent responses |
| `prisma/` | `schema.prisma`, `migrations/` | Database schema and reviewed migrations |
| `tests/` | `unit/`, `integration/` | Isolated behavior and API tests |

Create and export the Express app in `src/app.ts`. Start the listener and handle shutdown in `src/server.ts`. Tests should import the app without opening a production listener.

## Roadmap

### Phase 1 — Build the first working demo

#### Data and AI service

- [ ] Audit extracted files, image readability, labels, class balance and licensing.
- [ ] Flag duplicate groups and possible overlap across sources and existing splits.
- [ ] Recommend two initial crops and list supported class IDs.
- [ ] Provide mock responses and a FastAPI contract test for each agreed outcome.

#### Application milestones

| ID | Deliverable | Acceptance check |
|---|---|---|
| 1.1 | Express foundation | Liveness returns 200. Readiness returns 503 when PostgreSQL is unavailable. Build, lint and tests pass. |
| 1.2 | PostgreSQL and Prisma | Review ER diagram, constraints, indexes and deletion rules. Apply migrations to an empty development database. |
| 1.3 | Authentication | Register, sign in, sign out and verify session expiry. Test cookie and CSRF controls. |
| 1.4 | Farmer profile | A farmer can read and update only their profile. |
| 1.5 | Farm management | Create, list, edit and archive farms. Test access with two accounts. |
| 1.6 | Crop management | Track crop, variety and sowing date per planting cycle. Preserve past cycles. |
| 1.7 | Private photo uploads | Reject invalid or oversized files. Enforce ownership when retrieving images. |
| 1.8 | Mock prediction | Submit a photo without FastAPI. Show a persistent demo label and handle a simulated failure. |
| 1.9 | Prediction history | Paginate by owner and retain timestamp, model version and mock status. |
| 1.10 | Frontend foundation | Configure routing, typed API calls, session handling and mobile layout. |
| 1.11 | Farmer screens | Complete the first demo on mobile and desktop, including empty and error states. |
| 1.12 | Integrated demo | Run CI, document local setup and deploy a private staging demo with mock results clearly labelled. |

**Database design for 1.2:** A user owns farms. Each farm has planting cycles linked to a crop catalog. A cycle can have many prediction requests. Each request can reference several images and ranked results. Decide which records to archive, retain or delete before creating migrations. Keep photo bytes in private storage and storage keys in PostgreSQL.

### Phases 2–7 — From the demo to a field pilot

| Phase | Work | Completion criteria |
|---|---|---|
| 2 · Model integration | Compare MobileNetV3 and EfficientNet-B0. Connect versioned FastAPI inference and handle timeouts. | Record per-class recall, macro F1 and a confusion matrix on independent field images. Check results against documented targets. |
| 3 · Crop guidance | Connect reviewed crop guidance to supported predictions and track revisions. | Every recommendation has a source and review date. Uncertain results show no product advice. |
| 4 · Virtual IoT | Build a device registry, MQTT simulator, telemetry storage and dashboard. | Tests cover duplicate messages, missing readings, device outages and farm isolation. |
| 5 · Software release | Exercise deployment, monitoring, backup restoration and model rollback. | End-to-end tests pass with simulated devices. Recovery procedures are documented and tested. |
| 6 · Physical sensors | Connect ESP32 firmware to the telemetry contract and calibrate sensors. | Compare readings with reference instruments and verify reconnection after outages. |
| 7 · Field pilot | Review prediction errors, reliability and feedback collected with consent. | Publish a pilot report with limitations, unresolved issues and release criteria. |

**Hardware starts in Phase 6.** Begin with soil moisture, air temperature and humidity. Add soil temperature and leaf wetness after validating the first sensors. Environmental conditions provide context and cannot confirm an infection.

## Local setup

The commands below are the intended setup after the corresponding module lands. Check each module's README and package scripts before running them. A missing manifest means that module still needs setup.

### Backend

Install Node.js LTS, npm, Git and PostgreSQL. Create a local development database named `smart_crop_health`. From the repository root, once the backend package and lockfile exist, run the following.

```sh
cd backend
npm ci
npm run
```

For a first setup without a lockfile, use `npm install` and review the generated lockfile. If `.env` is missing, copy `.env.example` once.

- PowerShell — `Copy-Item .env.example .env`
- macOS or Linux — `cp .env.example .env`

Set `DATABASE_URL` to your local PostgreSQL connection string. Use `PORT=5000`, `CLIENT_URL=http://localhost:5173` and `API_PREFIX=/api/v1` for the planned defaults. Keep local credentials out of Git.

```sh
npm run prisma:validate
npm run prisma:generate
npm run dev
```

After Phase 1.2, apply reviewed migrations to the local development database using the backend migration instructions before starting the app. Never reset a shared database to fix a local setup issue.

| Local check | Expected behavior after 1.1 |
|---|---|
| [Liveness](http://localhost:5000/api/v1/health) | HTTP 200 while the API process is running |
| [Readiness](http://localhost:5000/api/v1/health/ready) | HTTP 200 with PostgreSQL available, otherwise 503 |
| [Swagger UI](http://localhost:5000/api-docs) | Development documentation for implemented endpoints |

### AI service

Use a separate Python environment. Once the service provides `requirements.txt` and `app/main.py`, run from the repository root.

```sh
cd ai-service
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux. Use `python3` to create the environment if your system requires it.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8001
```

Check [FastAPI docs](http://localhost:8001/docs). Keep training dependencies separate from the mock service.

### Frontend · Phase 1.10 onward

Run in another terminal from the repository root once the frontend lockfile exists.

```sh
cd frontend
npm ci
npm run dev
```

Open [the local web app](http://localhost:5173). Configure its public API base URL as `http://localhost:5000/api/v1`. Never put credentials or signing keys in frontend environment variables.

## API contract

This proposed contract supports independent testing of the API and inference service. Keep examples in `docs/contracts/` and update both clients' contract tests in the same change when the format evolves.

| Caller | Endpoint | Input or purpose |
|---|---|---|
| Web → Express | `POST /api/v1/predictions` | Multipart fields `cropCycleId` and `image` |
| Express → FastAPI | `POST /api/v1/predict` | Multipart fields `crop` and `image`. Resolve crop from the authorized cycle. |
| Web → Express | `GET /api/v1/predictions` | Paginated history for the current farmer |
| Web → Express | `GET /api/v1/predictions/:id` | One owner-authorized result |

Example adapter response for a demo upload, before Express adds its public response wrapper and database ID.

```json
{
  "crop": "tomato",
  "status": "success",
  "isMock": true,
  "disease": { "id": "demo_only", "name": "Demo result" },
  "confidence": null,
  "modelVersion": "mock-1",
  "requiresExpertReview": false
}
```

- Keep `isMock` on saved records and show **Demo only** in results and history. Never display treatment advice for a mock.
- Agree on `uncertain` and `unsupported_crop` examples before real integration. Allow a null disease. Document confidence as a score from 0 to 1 when available.
- On a real service timeout, show a retryable failure. Never silently substitute a mock result.
- Keep environmental risk, image predictions and reviewed treatment guidance separate. A model output alone should never trigger a pesticide recommendation.

### Future telemetry agreement

Use `agriculture/v1/devices/{deviceId}/telemetry` for both simulator and hardware. Agree on a message ID, schema version, device ID, UTC observation time, values, units and quality flags. Resolve the farm from the authenticated device registry. Deduplicate by device and message ID. Label simulated data visibly.

## Dataset handling

Store original files under `ml/datasets/raw/<crop>/<source>/`. Keep multi-crop sources such as PlantDoc separate. Write derived files to `ml/datasets/processed/` and summaries to `ml/datasets/reports/`.

1. Record source URL, author, version, license, attribution and counts per class. Mark missing evidence as unverified.
2. Check readability and exact duplicates. Review visually similar groups before deciding whether they share an original.
3. Preserve published splits for comparison. Keep photos of the same plant and derived versions of the same photo together when designing a new split.
4. Apply augmentation to training data only. Keep an independent field test set for final evaluation.
5. Record the split manifest, model version, preprocessing and class mapping for every released model.

Keep raw images, processed datasets, model weights, private uploads, sensitive reports and secrets out of Git. Commit reusable scripts, non-sensitive summaries, dependency lockfiles and migrations. Record each dataset's license separately from the project's code license.

## Testing

For the backend, run these checks from `backend/` after milestone 1.1.

```sh
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
```

Use Vitest and Supertest for backend tests. Report mocked database checks separately from live PostgreSQL checks. Exercise the upload flow with valid and invalid photos, a second account, an unavailable inference service and a saved demo result.

## Contributing

1. Create a short-lived branch for one change.
2. Add tests for the expected behavior and relevant failure cases.
3. Update API examples, migration notes and setup instructions when affected.
4. Check the staged diff for credentials, private images and generated artifacts.
5. Open a pull request with the change summary, verification results and any remaining limitations.

## License

The project code license is unspecified. Dataset licenses and attribution requirements apply separately. Record them in the dataset source reports before redistribution.
