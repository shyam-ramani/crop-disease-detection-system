# Smart Crop Health — IoT System Architecture (Phase 5)

## 1. Purpose & Design Scope

This architecture defines the hardware-independent IoT subsystem for **Smart Crop Health**. It allows farmers and agronomists to onboard **virtual sensor simulators** immediately and later connect **physical ESP32 nodes** over the exact same MQTT broker topics, device authentication contracts, and HTTP management APIs without architectural changes.

Agricultural disease-risk scoring and agronomic interpretation remain exclusively owned by **Member 1** (`ai-service`); Member 2 owns telemetry ingestion, multi-tenant device/farm authorization, persistence, connectivity tracking, and operational alerting.

---

## 2. High-Level Design (HLD)

```mermaid
flowchart LR
  Farmer["Farmer Web Client (React)"] -->|HTTPS + JWT| Express["Node.js / Express API"]
  ESP32["Physical ESP32 / Virtual Sensor Simulator"] -->|MQTTS / MQTT (X-Device-Key + Secret)| Broker["Eclipse Mosquitto Broker"]
  Broker -->|Subscribed Topics v1/farms/+/devices/+/+| Worker["Backend Telemetry Ingestion Worker"]
  Express -->|Prisma ORM| Postgres[("PostgreSQL")]
  Worker -->|Prisma ORM (Deduplicated Batch)| Postgres
  Express -.->|Optional Environment Risk Query| FastAPI["Member 1 FastAPI Intelligence"]
  ESP32 -.->|Optional HTTP Heartbeat Fallback| Express
```

### Architectural Boundaries
1. **Control Plane (HTTPS / Express):** Farmers authenticate with User JWTs, manage devices assigned to their owned farms, rotate/revoke per-device credentials, inspect connectivity, and query telemetry history.
2. **Data Plane (MQTT / Mosquitto):** Devices authenticate independently with per-device `deviceKey` + hashed secret (`DeviceCredential`), never with farmer JWTs, and never write directly to PostgreSQL.
3. **Storage & Separation:** Telemetry writes deduplicate at the database level via `(sensorId, deviceMessageId)` / `(deviceId, messageId)` and retain separate device timestamps and server ingestion timestamps.

---

## 3. Entity Relationship Overview

```mermaid
erDiagram
  FARM ||--o{ IOT_DEVICE : "owns"
  IOT_DEVICE ||--o{ DEVICE_CREDENTIAL : "authenticates via"
  IOT_DEVICE ||--o{ SENSOR : "hosts"
  IOT_DEVICE ||--o{ DEVICE_COMMAND : "receives"
  IOT_DEVICE ||--o{ ALERT : "triggers"
  SENSOR ||--o{ SENSOR_READING : "records"
  USER ||--o{ ALERT : "receives"

  IOT_DEVICE {
    uuid id PK
    uuid farm_id FK
    string device_key UK
    string name
    enum device_type "VIRTUAL | PHYSICAL"
    enum status "PROVISIONED | ONLINE | OFFLINE | MAINTENANCE | DEACTIVATED"
    boolean is_active
    datetime last_seen_at
  }

  DEVICE_CREDENTIAL {
    uuid id PK
    uuid device_id FK
    string key_prefix
    string secret_hash
    boolean is_revoked
    datetime expires_at
    datetime last_used_at
  }

  SENSOR {
    uuid id PK
    uuid device_id FK
    enum sensor_type
    string unit
    float min_threshold
    float max_threshold
    boolean is_active
  }

  SENSOR_READING {
    uuid id PK
    uuid sensor_id FK
    float value
    datetime recorded_at
  }
```

---

## 4. Sequence Flows

### 4.1 Device Registration Flow

```mermaid
sequenceDiagram
  autonumber
  actor Farmer
  participant API as Express API
  participant DB as PostgreSQL

  Farmer->>API: POST /api/v1/devices { farmId, name, deviceType, sensors }
  API->>DB: Verify Farm.ownerId === Farmer.id (403 if not owned)
  API->>API: Generate deviceKey + CSPRNG rawSecret + SHA-256(rawSecret)
  API->>DB: $transaction: insert IotDevice + DeviceCredential + Sensor[]
  API->>DB: Insert AuditLog (DEVICE_REGISTERED, never logs rawSecret)
  API-->>Farmer: 201 Created { device, initialCredential: { deviceKey, secret } }
```

### 4.2 Device Authentication & Heartbeat Flow

```mermaid
sequenceDiagram
  autonumber
  participant Device as ESP32 / Virtual Simulator
  participant API as Express / MQTT Auth
  participant DB as PostgreSQL

  Device->>API: Connect / Heartbeat (X-Device-Key, X-Device-Secret)
  API->>DB: Lookup IotDevice by deviceKey + active DeviceCredential
  alt Device missing / inactive / deactivated
    API-->>Device: 401 / 403 Unauthorized Device
  else Digest mismatch via timingSafeEqual / expired / revoked
    API->>DB: Insert AuditLog (DEVICE_HEARTBEAT_AUTH_FAILED)
    API-->>Device: 401 Invalid device credentials
  else Verified
    API->>DB: Update IotDevice (status=ONLINE, lastSeenAt=now) + credential.lastUsedAt
    API-->>Device: 200 OK { status: ONLINE, serverTime }
  end
```

### 4.3 MQTT Telemetry Ingestion Flow (Phase 7 Blueprint)

```mermaid
sequenceDiagram
  autonumber
  participant Device as ESP32 / Simulator
  participant Broker as Mosquitto MQTT (QoS 1)
  participant Ingest as Ingestion Worker
  participant DB as PostgreSQL

  Device->>Broker: PUBLISH v1/farms/{farmId}/devices/{deviceId}/telemetry
  Broker-->>Device: PUBACK
  Broker->>Ingest: Deliver payload { schemaVersion, messageId, timestamp, readings }
  Ingest->>Ingest: Validate Zod schema + check clock skew tolerance
  Ingest->>DB: Verify device belongs to farmId & isActive
  Ingest->>DB: Insert SensorReading (ON CONFLICT DO NOTHING on messageId)
  Ingest->>DB: Update IotDevice.lastSeenAt = serverNow (only if newer reading)
```

### 4.4 Failure Recovery Flow

| Failure Mode | Detection | Recovery Strategy |
| :--- | :--- | :--- |
| Broker temporary outage | MQTT client `offline` / `error` event | Exponential backoff reconnect + bounded in-memory device buffer on simulator/ESP32 |
| PostgreSQL transient error | Prisma connection / timeout exception | Bounded retry with backoff on ingestion worker; drop poisoned malformed JSON cleanly to error logs |
| Duplicate QoS-1 delivery | `(sensorId, messageId)` unique conflict | Treat conflict as idempotent ACK without duplicating telemetry rows |
| Out-of-order / stale clock reading | `deviceTimestamp` older than `device.lastSeenAt` | Persist historical reading row with original timestamp without overwriting latest reading / `lastSeenAt` |
| Compromised device key | Farmer rotates or revokes credential | Transactionally set `isRevoked = true`; new `dsec_*` issued immediately without deleting telemetry history |

---

## 5. Low-Level Backend Module Structure

Implemented strictly in Smart Crop Health's **Layered Modular Monolith**:

- `backend/src/validators/device.validator.ts` — Zod schemas for registration, updates, sensor config, credential rotation, heartbeat headers, and pagination.
- `backend/src/repositories/device.repository.ts` — Transactional Prisma queries for devices, credentials, and sensors, scoped strictly by owner where required.
- `backend/src/services/device.service.ts` — Ownership checks, key generation/hashing (`node:crypto`), constant-time device authentication, and security audit event emission.
- `backend/src/middlewares/auth-device.middleware.ts` — Independent `authenticateDevice` middleware verifying `X-Device-Key` / `X-Device-Secret`.
- `backend/src/controllers/device.controller.ts` — Thin HTTP request/response translation.
- `backend/src/routes/device.routes.ts` — Route definitions under `/api/v1/devices`.
