import type { Alert, Farm, NotificationPreference, Sensor } from "@prisma/client";
import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import { subscribeToFarmTelemetry } from "../../src/integrations/mqtt/telemetry-stream.js";
import * as alertRepository from "../../src/repositories/alert.repository.js";
import * as deviceRepository from "../../src/repositories/device.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as telemetryRepository from "../../src/repositories/telemetry.repository.js";
import * as auditLogService from "../../src/services/audit-log.service.js";
import {
  ingestMqttStatusMessage,
  ingestMqttTelemetryMessage,
} from "../../src/services/telemetry.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_A_ID = "550e8400-e29b-41d4-a716-446655440000";
const FARMER_B_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_A_ID = "770e8400-e29b-41d4-a716-446655440002";
const DEVICE_A_ID = "880e8400-e29b-41d4-a716-446655440003";
const SENSOR_HUM_ID = "990e8400-e29b-41d4-a716-446655440004";
const ALERT_ID = "aa0e8400-e29b-41d4-a716-446655440005";

const FARM_A: Farm = {
  id: FARM_A_ID,
  ownerId: FARMER_A_ID,
  name: "Shared Integration Cotton Farm",
  locationName: "Rajkot",
  latitude: 22.3039,
  longitude: 70.8022,
  areaHectares: 6.0,
  soilType: "Black Cotton",
  irrigationType: "Drip",
  notes: null,
  createdAt: new Date("2027-01-01T00:00:00.000Z"),
  updatedAt: new Date("2027-01-01T00:00:00.000Z"),
};

const SENSOR_HUM: Sensor = {
  id: SENSOR_HUM_ID,
  deviceId: DEVICE_A_ID,
  sensorType: "HUMIDITY",
  unit: "%",
  label: "Canopy RH",
  calibrationOffset: null,
  minThreshold: 20,
  maxThreshold: 90,
  isActive: true,
  createdAt: new Date("2027-01-01T00:00:00.000Z"),
  updatedAt: new Date("2027-01-01T00:00:00.000Z"),
};

const DEVICE_A: deviceRepository.DeviceWithRelations = {
  id: DEVICE_A_ID,
  farmId: FARM_A_ID,
  registeredById: FARMER_A_ID,
  deviceKey: "dev_shared_int_0001",
  name: "Cotton Canopy Sim Node",
  deviceType: "VIRTUAL",
  firmwareVersion: "1.0.0-sim",
  hardwareModel: "ESP32-S3-Sim",
  serialNumber: null,
  metadata: null,
  status: "ONLINE",
  isActive: true,
  deactivatedAt: null,
  lastSeenAt: new Date("2027-01-01T01:00:00.000Z"),
  createdAt: new Date("2027-01-01T00:00:00.000Z"),
  updatedAt: new Date("2027-01-01T01:00:00.000Z"),
  farm: { id: FARM_A_ID, ownerId: FARMER_A_ID, name: FARM_A.name },
  sensors: [SENSOR_HUM],
  credentials: [
    {
      id: "bb0e8400-e29b-41d4-a716-446655440006",
      deviceId: DEVICE_A_ID,
      keyPrefix: "dsec_shared0",
      label: "Provisioned",
      isRevoked: false,
      revokedAt: null,
      expiresAt: null,
      lastUsedAt: null,
      createdAt: new Date("2027-01-01T00:00:00.000Z"),
    },
  ],
};

function tokenFor(id: string): string {
  return signAccessToken({ id, email: `${id}@example.com`, role: "FARMER" });
}

describe("Phase 17 final shared contract verification across farm, IoT, MQTT, alerts, and Member 1 AI risk", () => {
  const originalFetch = globalThis.fetch;
  const origProvider = env.AI_PROVIDER;
  const origAiUrl = env.AI_SERVICE_URL;

  afterEach(() => {
    globalThis.fetch = originalFetch;
    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = origProvider;
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = origAiUrl;
    vi.restoreAllMocks();
  });

  it("executes cross-subsystem farm -> device -> telemetry -> alert -> Member 1 risk flow while enforcing Farmer B isolation", async () => {
    const tokenA = tokenFor(FARMER_A_ID);
    const tokenB = tokenFor(FARMER_B_ID);

    vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(FARM_A);
    vi.spyOn(deviceRepository, "findDeviceById").mockResolvedValue(DEVICE_A);
    vi.spyOn(deviceRepository, "createDeviceWithCredentialAndSensors").mockResolvedValueOnce({
      device: DEVICE_A,
      credentialId: DEVICE_A.credentials[0]!.id,
    });

    // 1. Register virtual device
    const regRes = await request(app)
      .post("/api/v1/devices")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({
        farmId: FARM_A_ID,
        name: DEVICE_A.name,
        deviceType: "VIRTUAL",
        sensors: [{ sensorType: "HUMIDITY" }],
      });
    expect(regRes.status).toBe(201);
    expect(regRes.body.data.credential.secret).toMatch(/^dsec_/);

    // 2. Farmer B blocked from accessing Farmer A farm telemetry or devices
    const blockedFarmRead = await request(app)
      .get(`/api/v1/sensors/farms/${FARM_A_ID}/latest`)
      .set("Authorization", `Bearer ${tokenB}`);
    expect(blockedFarmRead.status).toBe(403);

    const blockedDeviceRead = await request(app)
      .get(`/api/v1/devices/${DEVICE_A_ID}`)
      .set("Authorization", `Bearer ${tokenB}`);
    expect(blockedDeviceRead.status).toBe(403);

    // 3. MQTT telemetry ingestion -> SSE event + DB deduplication
    const sseEvents: unknown[] = [];
    const unsubscribe = subscribeToFarmTelemetry(FARM_A_ID, (ev) => sseEvents.push(ev));

    const telemetryTarget: telemetryRepository.DeviceTelemetryTarget = {
      ...DEVICE_A,
      sensors: [SENSOR_HUM],
    };
    vi.spyOn(telemetryRepository, "findDeviceForTelemetry").mockResolvedValue(telemetryTarget);
    vi.spyOn(telemetryRepository, "insertDeduplicatedReadings")
      .mockResolvedValueOnce({ insertedCount: 1 })
      .mockResolvedValueOnce({ insertedCount: 0 });
    vi.spyOn(telemetryRepository, "updateDeviceConnectivityIfNewer").mockResolvedValue();

    const topic = `v1/farms/${FARM_A_ID}/devices/${DEVICE_A.deviceKey}/telemetry`;
    const msg = JSON.stringify({
      schemaVersion: "1.0",
      messageId: "shared-msg-001",
      deviceKey: DEVICE_A.deviceKey,
      timestamp: new Date().toISOString(),
      readings: { humidity: 89.2 },
    });

    const first = await ingestMqttTelemetryMessage(topic, msg);
    const replay = await ingestMqttTelemetryMessage(topic, msg);
    expect(first).toMatchObject({ accepted: true, insertedCount: 1, deduplicatedCount: 0 });
    expect(replay).toMatchObject({ accepted: true, insertedCount: 0, deduplicatedCount: 1 });
    expect(sseEvents).toHaveLength(1);
    unsubscribe();

    // 4. Device offline LWT -> alert created -> reconnect auto-resolves alert
    const prefs: NotificationPreference = {
      id: "pref-1",
      userId: FARMER_A_ID,
      inAppEnabled: true,
      emailEnabled: false,
      pushEnabled: false,
      offlineAlerts: true,
      missingTelemetryAlerts: true,
      malfunctionAlerts: true,
      environmentalRiskAlerts: true,
      cooldownMinutes: 30,
      createdAt: new Date(),
      updatedAt: new Date(),
    };
    const offlineAlert: Alert = {
      id: ALERT_ID,
      userId: FARMER_A_ID,
      farmId: FARM_A_ID,
      cropId: null,
      deviceId: DEVICE_A_ID,
      alertType: "DEVICE_OFFLINE",
      severity: "WARNING",
      dedupKey: `device-offline:${DEVICE_A_ID}`,
      title: "Offline",
      message: "Disconnected",
      metadata: null,
      isRead: false,
      readAt: null,
      isAcknowledged: false,
      acknowledgedAt: null,
      isResolved: false,
      resolvedAt: null,
      createdAt: new Date(),
    };
    vi.spyOn(alertRepository, "getOrCreatePreferences").mockResolvedValue(prefs);
    vi.spyOn(alertRepository, "findRecentAlertByDedupKey").mockResolvedValue(null);
    const createAlertSpy = vi
      .spyOn(alertRepository, "createAlertRecord")
      .mockResolvedValue(offlineAlert);
    const resolveAlertsSpy = vi
      .spyOn(alertRepository, "resolveOpenAlertsByDedupKey")
      .mockResolvedValueOnce(1);

    await ingestMqttStatusMessage(
      `v1/farms/${FARM_A_ID}/devices/${DEVICE_A.deviceKey}/status`,
      JSON.stringify({ status: "OFFLINE", reason: "unexpected_disconnect" }),
    );
    expect(createAlertSpy).toHaveBeenCalledTimes(1);

    await ingestMqttStatusMessage(
      `v1/farms/${FARM_A_ID}/devices/${DEVICE_A.deviceKey}/status`,
      JSON.stringify({ status: "ONLINE", reason: "device_reconnected" }),
    );
    expect(resolveAlertsSpy).toHaveBeenCalledWith(FARMER_A_ID, `device-offline:${DEVICE_A_ID}`);

    // 5. Member 1 Environmental Risk integration preserves diagnosisConfirmed=false
    vi.spyOn(telemetryRepository, "getFarmDevicesWithLatestReadings").mockResolvedValueOnce([
      {
        ...DEVICE_A,
        sensors: [
          {
            ...SENSOR_HUM,
            readings: [
              {
                id: "r-hum-1",
                sensorId: SENSOR_HUM_ID,
                messageId: "shared-msg-001",
                value: 89.2,
                deviceRecordedAt: new Date(),
                recordedAt: new Date(),
              },
            ],
          },
        ],
      },
    ]);

    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = "fastapi";
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = "http://ai-service:8000";
    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          assessment_id: "shared-risk-01",
          assessment_status: "ASSESSMENT_AVAILABLE",
          diagnosis_confirmed: false,
          risk_category: "NOT_AVAILABLE",
          statement: "Sustained canopy humidity documented in cotton blight literature.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    ) as unknown as typeof fetch;

    const riskRes = await request(app)
      .post("/api/v1/alerts/environmental-risk")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({ farmId: FARM_A_ID, crop: "cotton" });

    expect(riskRes.status).toBe(200);
    expect(riskRes.body.data.diagnosisConfirmed).toBe(false);
    expect(riskRes.body.data.status).toBe("ASSESSMENT_AVAILABLE");
  });
});
