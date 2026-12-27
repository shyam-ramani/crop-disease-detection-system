# Smart Crop Health — IoT Database Schema Design (Phase 5)

This document details every IoT database entity in `backend/prisma/schema.prisma`, building incrementally on existing `IotDevice`, `Sensor`, `SensorReading`, and `Alert` tables introduced in Phase 1.2.

---

## 1. Existing & Extended Entities

### 1.1 `IotDevice` (`iot_devices`)
- **Purpose:** Represents a virtual simulator node or physical ESP32 hardware gateway bound to a single `Farm`.
- **Attributes & Keys:**
  - `id` (`UUID`, PK)
  - `farmId` (`UUID`, FK -> `farms.id`, `ON DELETE CASCADE`)
  - `registeredById` (`UUID?`, FK -> `users.id`, `ON DELETE SET NULL`)
  - `deviceKey` (`String`, **UNIQUE**, formatted `dev_<16hex>`)
  - `name` (`String`)
  - `deviceType` (`DeviceKind`: `VIRTUAL | PHYSICAL`, default `VIRTUAL`)
  - `firmwareVersion` (`String?`), `hardwareModel` (`String?`), `serialNumber` (`String?`)
  - `metadata` (`Json?`)
  - `status` (`IotDeviceStatus`: `PROVISIONED | ONLINE | OFFLINE | MAINTENANCE | DEACTIVATED`)
  - `isActive` (`Boolean`, default `true`)
  - `deactivatedAt` (`DateTime?`)
  - `lastSeenAt` (`DateTime?`)
  - `createdAt`, `updatedAt` (`DateTime`)
- **Indexes:** `[farmId]`, `[farmId, isActive]`, `[status]`.
- **Deletion & Retention:** Prefer soft deactivation (`POST /devices/:id/deactivate`) so historical `SensorReading` and `Alert` telemetry remain intact. Farm cascade deletion cleans up orphaned device metadata.

### 1.2 `DeviceCredential` (`device_credentials`)
- **Purpose:** Per-device cryptographic authentication credentials enabling independent rotation and immediate revocation without any global shared key.
- **Attributes & Keys:**
  - `id` (`UUID`, PK)
  - `deviceId` (`UUID`, FK -> `iot_devices.id`, `ON DELETE CASCADE`)
  - `keyPrefix` (`String`) — non-secret prefix (`dsec_xxxxxxxx`) for operator identification
  - `secretHash` (`String`) — SHA-256 hex digest of the raw credential; raw secret is **never persisted**
  - `label` (`String?`) — e.g., `"Initial provisioning"` or `"Q1 rotation"`
  - `isRevoked` (`Boolean`, default `false`)
  - `revokedAt` (`DateTime?`)
  - `expiresAt` (`DateTime?`)
  - `lastUsedAt` (`DateTime?`)
  - `createdAt` (`DateTime`)
- **Constraints & Indexes:** `UNIQUE(deviceId, keyPrefix)`, `INDEX(deviceId, isRevoked)`.

### 1.3 `Sensor` (`sensors`)
- **Purpose:** Physical or simulated probe attached to an `IotDevice`.
- **Attributes & Keys:**
  - `id` (`UUID`, PK)
  - `deviceId` (`UUID`, FK -> `iot_devices.id`, `ON DELETE CASCADE`)
  - `sensorType` (`SensorType`: `TEMPERATURE | HUMIDITY | SOIL_MOISTURE | SOIL_TEMPERATURE | SOIL_PH | LIGHT_INTENSITY | LEAF_WETNESS | RAINFALL`)
  - `unit` (`String`) — e.g. `°C`, `%`, `lux`, `pH`, `mm`
  - `label` (`String?`)
  - `calibrationOffset` (`Float?`)
  - `minThreshold` (`Float?`), `maxThreshold` (`Float?`)
  - `isActive` (`Boolean`, default `true`)
- **Indexes:** `[deviceId]`, `[sensorType]`.

---

## 2. Telemetry, Commands & Alerting Entities (Phases 7 & 10 Extension Plan)

### 2.1 `SensorReading` (`sensor_readings`)
- **Current Columns (Phase 1.2):** `id (PK)`, `sensorId (FK -> sensors.id ON DELETE CASCADE)`, `value (Float)`, `recordedAt (DateTime)`.
- **Phase 7 Extension Columns:**
  - `messageId` (`String?`, nullable unique paired with `sensorId`: `UNIQUE(sensorId, messageId)` for idempotent MQTT QoS-1 deduplication).
  - `deviceRecordedAt` (`DateTime?`) alongside server ingestion timestamp `recordedAt` (`DateTime`) to tolerate clock skew safely.
- **Retention:** Keep raw readings for >= 90 days; hourly rollups can aggregate older history in Phase 12.

### 2.2 `DeviceCommand` (`device_commands`, Planned Phase 7)
- **Purpose:** Track downlink commands sent to ESP32/simulators (`REBOOT`, `SET_INTERVAL`, `CALIBRATE`) and delivery acknowledgements.
- **Columns:** `id (PK)`, `deviceId (FK -> iot_devices.id CASCADE)`, `issuedById (FK -> users.id SET NULL)`, `commandType`, `payload (Json)`, `status (PENDING | SENT | ACKED | FAILED | EXPIRED)`, `correlationId (UNIQUE)`, `issuedAt`, `ackedAt`.

### 2.3 `Alert` & `NotificationPreference` (`alerts`, Phase 10)
- **Existing Table (`alerts`):** Already includes `userId`, `farmId`, `cropId`, `deviceId`, `severity (INFO | WARNING | CRITICAL)`, `title`, `message`, `isAcknowledged`, `acknowledgedAt`, `createdAt` with indexes `[userId, isAcknowledged]` and `[farmId]`.
- **Phase 10 Extension:** Add `alertType`, `resolvedAt`, `dedupKey` + cooldown tracking, and `NotificationPreference` per user (`offlineAlerts`, `environmentalRiskAlerts`, `cooldownMinutes`).
