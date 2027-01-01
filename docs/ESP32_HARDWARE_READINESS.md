# Smart Crop Health — Physical ESP32 Hardware Integration Guide (Phase 18)

Physical hardware is outside the current software development phase, but the platform is designed so ESP32 nodes drop directly into the same MQTT, authentication, and telemetry contracts already validated with the virtual simulator.

---

## 1. Device Registration & Credential Provisioning

1. Sign into the Farmer Web App (`/iot`) or call `POST /api/v1/devices` with:
   - `"deviceType": "PHYSICAL"`
   - `"hardwareModel": "ESP32-S3"` (or your board identifier)
   - `"sensors": [...]` matching the attached physical probes.
2. Save the returned one-time credentials securely (e.g. ESP32 NVS encrypted flash partition — **never hardcode into Git firmware repositories**):
   - `deviceKey` (`dev_...`) — serves as both MQTT `clientId` and `username`
   - `secret` (`dsec_...`) — serves as MQTT `password` and `X-Device-Secret` for HTTP heartbeat fallback

For staging/production Mosquitto, hash and provision the credential into Mosquitto `pwfile` and verify ACL permissions under [iot/mosquitto/config/acl.conf.example](../iot/mosquitto/config/acl.conf.example).

---

## 2. MQTTS Broker Configuration & Network Requirements

- **Protocol:** MQTT v3.1.1 / v5 over TLS 1.2 (`mqtts://your-domain:8883`)
- **CA Trust:** Pin your broker root/Let's Encrypt CA certificate in ESP32 TLS config
- **NTP Time Synchronization:** Sync ESP32 RTC via SNTP before publishing telemetry. Backend rejects readings more than `SENSOR_CLOCK_TOLERANCE_SECONDS` (`120` seconds) ahead of UTC.

---

## 3. Topic Hierarchy & QoS Rules

| Channel | Topic | Direction | QoS | Retain |
| :--- | :--- | :--- | :---: | :---: |
| Telemetry | `v1/farms/{farmId}/devices/{deviceKey}/telemetry` | ESP32 -> Broker | `1` | `false` |
| Status / LWT | `v1/farms/{farmId}/devices/{deviceKey}/status` | ESP32 -> Broker | `1` | `true` |
| Commands | `v1/farms/{farmId}/devices/{deviceKey}/commands` | Backend -> ESP32 | `1` | `false` |
| Command ACK | `v1/farms/{farmId}/devices/{deviceKey}/ack` | ESP32 -> Broker | `1` | `false` |

Configure Last Will & Testament (LWT) at MQTT `CONNECT` time:
```json
Topic:   v1/farms/{farmId}/devices/{deviceKey}/status
QoS:     1
Retain:  true
Payload: {"status":"OFFLINE","reason":"unexpected_disconnect"}
```

---

## 4. Telemetry Payload & Measurement Units (`schemaVersion: "1.0"`)

```json
{
  "schemaVersion": "1.0",
  "messageId": "<unique-uuid-or-monotonic-device-id>",
  "deviceKey": "dev_0123456789abcdef",
  "timestamp": "2027-01-01T08:15:00Z",
  "readings": {
    "temperature": 28.4,
    "humidity": 71.2,
    "soilMoisture": 44.6,
    "soilTemperature": 24.9,
    "lightIntensity": 14200,
    "leafWetness": 58.0
  }
}
```

- **Units:** `temperature` (`°C`), `humidity` (`% RH`), `soilMoisture` (`% volumetric`), `soilTemperature` (`°C`), `lightIntensity` (`lux`), `leafWetness` (`%`).
- **Missing Probes:** Omit failed or unconnected sensor keys rather than sending `NaN` or dummy `0` values so partial valid measurements ingest cleanly and stale indicators remain honest.

---

## 5. Frequencies, Heartbeats, Reconnection & Command ACKs

- **Telemetry Publish Interval:** Default `30s–300s` (configurable via downlink `SET_INTERVAL`).
- **Heartbeat:** Publish `{ "status": "ONLINE", "firmwareVersion": "1.x.y", "timestamp": "<UTC>" }` on boot and every `<= 5 minutes` (or `POST /api/v1/devices/heartbeat` with `X-Device-Key` + `X-Device-Secret`).
- **Reconnection:** Use truncated exponential backoff (`2s -> 4s -> 8s -> ... max 60s`) with jitter on Wi-Fi/MQTTS drops. Retain unique `messageId` per reading batch across QoS-1 retries so backend deduplication prevents duplicate rows.
- **Downlink Commands:** Subscribe to `.../commands`, execute supported actions (`SET_INTERVAL`, `REBOOT`, `CALIBRATE`, `PING`), and immediately publish `{ "correlationId": "<id>", "status": "ACKED", "result": {} }` to `.../ack`.

---

## 6. Sensor Calibration Guidance

Validate each physical sensor against a calibrated reference probe prior to field deployment (`iot/calibration/`):
- Dry-point / saturated-point capacitance baseline for `soilMoisture`
- Salt/wet-bulb sanity check for `humidity` and `leafWetness`
- Store fixed zero-point drift corrections on the backend via `PUT /api/v1/devices/:id/sensors` (`calibrationOffset`) rather than hardcoding magic constants inside firmware.
