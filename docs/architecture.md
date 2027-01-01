# Smart Crop Health — System Architecture Overview

## 1. Platform Overview

Smart Crop Health uses a **Layered Modular Monolith** backend in Node.js/Express + TypeScript paired with a lazy-loaded React 19 SPA, PostgreSQL 16 (Prisma 7), Eclipse Mosquitto MQTT broker, private local/S3 image storage, and Member 1's independent Python FastAPI inference & agricultural intelligence service.

```mermaid
flowchart LR
  Farmer["Farmer Web App (React SPA)"] -->|HTTPS + JWT / SSE| Caddy["Caddy / Nginx Reverse Proxy"]
  Caddy -->|/api/v1/*| Express["Node.js + Express API"]
  Express -->|Prisma ORM| PG[("PostgreSQL 16")]
  Express -->|Private Read/Write| Store["Local / S3-SigV4 Storage"]
  Express -->|X-API-Key + X-Request-ID| FastAPI["Member 1 FastAPI AI Service"]
  ESP32["ESP32 / Virtual Simulator"] -->|MQTTS QoS 1| Mosquitto["Eclipse Mosquitto"]
  Mosquitto -->|"v1/farms/+/devices/+/+"| Express
```

## 2. Backend Layer Boundaries (`backend/src/`)

| Layer | Directory | Strict Responsibility |
| :--- | :--- | :--- |
| Routes | `routes/` | HTTP methods, middleware ordering, URL registration (`/api/v1/*`) |
| Middlewares | `middlewares/` | Auth (`JWT` + per-device `X-Device-Key`/`X-Device-Secret`), Zod validation, CSRF origin check, rate limits, error normalization |
| Validators | `validators/` | Zod schemas for body, query, params, and MQTT payloads |
| Controllers | `controllers/` | Parse validated inputs, invoke services, return standardized response envelopes |
| Services | `services/` | Multi-tenant ownership enforcement, business rules, transactions, audit logging, metrics |
| Repositories | `repositories/` | Prisma queries & aggregations; never handles HTTP objects |
| Integrations | `integrations/` | Isolated clients for FastAPI (`ai/`), Local/S3 SigV4 (`storage/`), Advisory (`advisory/`), and Mosquitto (`mqtt/`) |

## 3. Related Design Documents

- IoT Architecture & Flows: [docs/iot/01_SYSTEM_ARCHITECTURE.md](./iot/01_SYSTEM_ARCHITECTURE.md)
- Backup & Recovery: [docs/operations/BACKUP_AND_RECOVERY.md](./operations/BACKUP_AND_RECOVERY.md)
- Production Deployment: [docs/deployment/PRODUCTION_DEPLOYMENT.md](./deployment/PRODUCTION_DEPLOYMENT.md)
- ESP32 Hardware Readiness: [docs/ESP32_HARDWARE_READINESS.md](./ESP32_HARDWARE_READINESS.md)
