# Smart Crop Health — Versioned REST & Streaming API Reference

All REST endpoints are mounted under `/api/v1` and return standard JSON envelopes (`{ success, message, data, meta?, requestId? }`). In non-production (`NODE_ENV !== "production"`), interactive Swagger UI is served at `/api-docs`.

## Endpoint Groups

| Route Prefix | Module | Auth Required | Summary |
| :--- | :--- | :--- | :--- |
| `/api/v1/health` | `health.routes.ts` | `/`, `/ready`: Public; `/metrics`: `ADMIN` / `AGRONOMIST` | Liveness, PostgreSQL readiness, runtime metrics & dependency health |
| `/api/v1/auth` | `auth.routes.ts` | Public (`register`, `login`, `refresh`) / Bearer (`me`, `logout`) | JWT + `HttpOnly` refresh cookie rotation & reuse detection |
| `/api/v1/users` | `user.routes.ts` | Bearer JWT | Farmer profile, language preference, password updates |
| `/api/v1/farms` | `farm.routes.ts` | Bearer JWT (owner isolated) | Multi-farm CRUD with pagination & filtering |
| `/api/v1/crops` | `crop.routes.ts` | Bearer JWT (owner isolated) | Crop catalog & planting cycle management |
| `/api/v1/uploads` | `upload.routes.ts` | Bearer JWT (owner isolated) | Re-encoded/sanitized image uploads, bounds check, private retrieval |
| `/api/v1/predictions` | `prediction.routes.ts` | Bearer JWT (owner isolated) | AI diagnosis (`Idempotency-Key`), summary KPIs, recommendation history, advisory |
| `/api/v1/intelligence` | `intelligence.routes.ts` | Bearer JWT | Grounded disease knowledge lookup & evidence severity engine |
| `/api/v1/devices` | `device.routes.ts` | Farmer JWT (`CRUD` / `rotate` / `commands`) or `X-Device-Key` + `X-Device-Secret` (`/heartbeat`) | Virtual/physical device onboarding, sensor thresholds, key rotation, commands |
| `/api/v1/sensors` | `sensor.routes.ts` | Bearer JWT (farm owner) | Latest sensor cards, cursor-paginated history, `/readings/aggregated`, live SSE `/farms/:farmId/stream` |
| `/api/v1/alerts` | `alert.routes.ts` | Bearer JWT (user isolated) | Alert center, mark read, acknowledge, notification preferences, Member 1 risk check |

Detailed IoT REST & MQTT specifications:
- [docs/iot/03_API_CONTRACTS.md](./iot/03_API_CONTRACTS.md)
- [docs/iot/04_MQTT_CONTRACT.md](./iot/04_MQTT_CONTRACT.md)
