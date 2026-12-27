# Smart Crop Health — Versioned IoT HTTP API Contracts (Phase 5)

Base URL prefix: `/api/v1`

Standard response envelope matches all Smart Crop Health REST APIs (`success`, `message`, `data`, optional `meta`, or structured `error` + `requestId`).

---

## 1. Authentication & Authorization Model

- **Farmer Management Endpoints (`/api/v1/devices/*` except `/heartbeat`):**
  - Require `Authorization: Bearer <accessToken>` (User JWT).
  - Enforce multi-tenant ownership: `farm.ownerId === req.user.id` (or `ADMIN` for administrative read access). Farmers can never read, modify, deactivate, or rotate credentials for another farmer's farm or device (`HTTP 403`).
- **Device Machine-to-Machine Endpoints (`/api/v1/devices/heartbeat`):**
  - Require `X-Device-Key` + `X-Device-Secret` headers verified independently against hashed `DeviceCredential` records (`timingSafeEqual`).
  - Farmer JWTs are never required on machine endpoints, and device credentials cannot invoke farmer CRUD endpoints.

---

## 2. Phase 6 Implemented Endpoints

### 2.1 `POST /api/v1/devices` — Register Virtual or Physical Device
- **Auth:** Farmer JWT (`FARMER` or `ADMIN`).
- **Request Body:**
```json
{
  "farmId": "770e8400-e29b-41d4-a716-446655440002",
  "name": "Cotton North Plot Sensor Node 1",
  "deviceType": "VIRTUAL",
  "firmwareVersion": "1.0.0",
  "hardwareModel": "ESP32-S3-Sim",
  "sensors": [
    { "sensorType": "TEMPERATURE", "unit": "°C", "minThreshold": 10, "maxThreshold": 45 },
    { "sensorType": "HUMIDITY", "unit": "%", "minThreshold": 20, "maxThreshold": 95 }
  ]
}
```
- **Response (`201 Created`):**
  Returns `data.device` (with sensors & non-secret credential metadata) plus `data.credential` containing the plaintext `deviceKey` and one-time `secret` (`dsec_...`). Plaintext `secret` is never returned again in subsequent GET requests.
- **Errors:** `400` validation error, `401` unauthenticated, `403` farm not owned by requester, `404` farm not found.

### 2.2 `GET /api/v1/devices` — List Owned Devices
- **Query Parameters:** `page`, `limit`, `farmId`, `status`, `deviceType` (`VIRTUAL | PHYSICAL`), `isActive` (`true | false`), `search`.
- **Response (`200 OK`):** Paginated list of owned devices (`meta: { page, limit, total, totalPages }`).

### 2.3 `GET /api/v1/devices/:id` — Get Device Details
- **Response (`200 OK`):** Full device details including farm summary, configured sensors, connectivity status (`status`, `lastSeenAt`), and redacted credential summaries (`id`, `keyPrefix`, `label`, `isRevoked`, `lastUsedAt`, `expiresAt`). `secretHash` is stripped before serialization.

### 2.4 `PATCH /api/v1/devices/:id` — Update Device Metadata
- **Request Body:** Partial `{ name, firmwareVersion, hardwareModel, serialNumber, status, metadata }`. (`DEACTIVATED` state must use `/deactivate`.)

### 2.5 `POST /api/v1/devices/:id/deactivate` — Deactivate Device & Revoke Active Credentials
- **Behavior:** Marks `isActive = false`, sets `status = DEACTIVATED`, stamps `deactivatedAt`, revokes all active credentials, and writes a `DEVICE_DEACTIVATED` audit event. Historical telemetry is preserved.

### 2.6 `PUT /api/v1/devices/:id/sensors` — Configure Sensors
- **Request Body:** `{ sensors: [{ sensorType, unit?, label?, minThreshold?, maxThreshold?, calibrationOffset?, isActive? }] }` (1–16 sensors; validates `minThreshold <= maxThreshold`).

### 2.7 `POST /api/v1/devices/:id/credentials/rotate` — Rotate Device Credential
- **Behavior:** Revokes active credentials in a single transaction, creates a new hashed `DeviceCredential`, records `DEVICE_CREDENTIAL_ROTATED`, and returns `{ credentialId, keyPrefix, deviceKey, secret, expiresAt }` once.

### 2.8 `DELETE /api/v1/devices/:id/credentials/:credentialId` — Revoke Specific Credential
- **Behavior:** Marks the targeted credential `isRevoked = true` and emits `DEVICE_CREDENTIAL_REVOKED`.

### 2.9 `POST /api/v1/devices/heartbeat` — Device-Authenticated Heartbeat
- **Headers:** `X-Device-Key`, `X-Device-Secret`.
- **Optional Body:** `{ firmwareVersion?: string }`.
- **Response (`200 OK`):** `{ deviceId, deviceKey, status: "ONLINE", lastSeenAt, serverTimestamp }`.

---

## 3. Planned Phase 7 / 9 / 10 Endpoints (Design Contract)

| Method & Path | Purpose | Phase |
| :--- | :--- | :--- |
| `GET /api/v1/sensors/:sensorId/readings` | Paginated/time-range historical telemetry + min/max/avg stats | Phase 7 / 9 |
| `GET /api/v1/farms/:farmId/telemetry/latest` | Latest reading per sensor across all active farm devices | Phase 7 / 9 |
| `POST /api/v1/devices/:id/commands` | Dispatch MQTT downlink command (`SET_INTERVAL`, `REBOOT`) | Phase 7 |
| `GET /api/v1/alerts` | List paginated offline, missing telemetry & Member 1 risk alerts | Phase 10 |
| `PATCH /api/v1/alerts/:id/acknowledge` | Farmer alert acknowledgement with audit timestamp | Phase 10 |
