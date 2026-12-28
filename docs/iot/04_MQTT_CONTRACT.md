# Smart Crop Health — MQTT & ESP32 Hardware Contract (Phase 5)

This contract governs all MQTT telemetry exchange for **Virtual Sensor Simulators** (Phase 8) and future **physical ESP32 sensor nodes**, ensuring physical hardware can drop in cleanly without backend changes.

---

## 1. Broker & Authentication

- **Broker:** Eclipse Mosquitto (TLS/MQTTS on port `8883` in staging/production; `1883` for isolated local Docker dev).
- **Client Identity:** MQTT `clientId` matches `deviceKey` (e.g., `dev_4e9a1c02b7d48811`).
- **Authentication:** Username = `deviceKey`, Password = active device credential `secret` (`dsec_...`). Single global shared credentials are strictly forbidden.
- **Topic ACLs:** Each device is authorized strictly to `v1/farms/{assignedFarmId}/devices/{deviceId}/#`.

---

## 2. Approved Topic Hierarchy

| Topic | Direction | QoS | Retain | Purpose |
| :--- | :--- | :---: | :---: | :--- |
| `v1/farms/{farmId}/devices/{deviceId}/telemetry` | Device -> Backend | `1` | `false` | Periodic sensor measurements batch |
| `v1/farms/{farmId}/devices/{deviceId}/status` | Device -> Backend | `1` | `true` | Heartbeat, boot notification, and LWT `offline` payload |
| `v1/farms/{farmId}/devices/{deviceId}/commands` | Backend -> Device | `1` | `false` | Downlink control instructions (`SET_INTERVAL`, `REBOOT`) |
| `v1/farms/{farmId}/devices/{deviceId}/ack` | Device -> Backend | `1` | `false` | Command execution acknowledgement (`correlationId`) |

Last Will and Testament (LWT) must publish `{ "status": "OFFLINE", "reason": "unexpected_disconnect" }` on `.../status` with QoS `1` and `retain: true`.

---

## 3. Telemetry Payload Specification (`schemaVersion: "1.0"`)

```json
{
  "schemaVersion": "1.0",
  "messageId": "9f8c2a1b-4d10-4b22-a311-9b81e2c5f001",
  "deviceKey": "dev_4e9a1c02b7d48811",
  "timestamp": "2026-12-27T10:30:00Z",
  "readings": {
    "temperature": 28.5,
    "humidity": 75.2,
    "soilMoisture": 42.8,
    "soilTemperature": 25.3,
    "lightIntensity": 12000,
    "leafWetness": 65.0
  }
}
```

### Canonical Units & Stale Threshold Alignment (`ai-service/.env.example`)

| Reading Key | Prisma `SensorType` | Unit | Expected Valid Range | Stale Age Default |
| :--- | :--- | :--- | :--- | :--- |
| `temperature` | `TEMPERATURE` | `°C` | `-20` .. `70` | 30 min |
| `humidity` | `HUMIDITY` | `%` | `0` .. `100` | 30 min |
| `soilMoisture` | `SOIL_MOISTURE` | `%` | `0` .. `100` | 180 min |
| `soilTemperature` | `SOIL_TEMPERATURE` | `°C` | `-10` .. `65` | 120 min |
| `lightIntensity` | `LIGHT_INTENSITY` | `lux` | `0` .. `150000` | 15 min |
| `leafWetness` | `LEAF_WETNESS` | `%` | `0` .. `100` | 30 min |

---

## 4. Ordering, Clock Skew & Deduplication Semantics

1. **Timestamps:** All timestamps MUST be UTC ISO-8601 (`Z` suffix). Devices further ahead of server UTC than `SENSOR_CLOCK_TOLERANCE_SECONDS` (`120s`) are rejected/clamped safely.
2. **Idempotency:** MQTT QoS `1` provides *at-least-once* delivery; backend ingestion deduplicates at PostgreSQL level using `(sensorId, messageId)`.
3. **Out-of-Order Tolerance:** Delayed telemetry persists chronologically by `deviceRecordedAt` without regressing `IotDevice.lastSeenAt` or overwriting newer readings on live cards.
4. **Partial Sensor Payloads:** Missing optional keys in `readings` skip missing sensors gracefully without failing sibling valid measurements in the same message.
