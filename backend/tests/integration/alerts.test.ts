import type { Alert, Farm, NotificationPreference } from "@prisma/client";
import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import * as alertRepository from "../../src/repositories/alert.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as telemetryRepository from "../../src/repositories/telemetry.repository.js";
import {
  emitDeduplicatedAlert,
  notifyDeviceReconnected,
} from "../../src/services/alert.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_A_ID = "550e8400-e29b-41d4-a716-446655440000";
const FARMER_B_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_A_ID = "770e8400-e29b-41d4-a716-446655440002";
const DEVICE_A_ID = "880e8400-e29b-41d4-a716-446655440003";
const ALERT_A_ID = "990e8400-e29b-41d4-a716-446655440004";

const SAMPLE_PREFS: NotificationPreference = {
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
  createdAt: new Date("2026-12-28T00:00:00.000Z"),
  updatedAt: new Date("2026-12-28T00:00:00.000Z"),
};

const SAMPLE_ALERT: Alert = {
  id: ALERT_A_ID,
  userId: FARMER_A_ID,
  farmId: FARM_A_ID,
  cropId: null,
  deviceId: DEVICE_A_ID,
  alertType: "DEVICE_OFFLINE",
  severity: "WARNING",
  dedupKey: `device-offline:${DEVICE_A_ID}`,
  title: "Sensor device offline",
  message: "No heartbeat received.",
  metadata: null,
  isRead: false,
  readAt: null,
  isAcknowledged: false,
  acknowledgedAt: null,
  isResolved: false,
  resolvedAt: null,
  createdAt: new Date("2026-12-28T01:00:00.000Z"),
};

function makeFarmerToken(id: string): string {
  return signAccessToken({ id, email: `${id}@example.com`, role: "FARMER" });
}

describe("Phase 10 alerts, deduplication, auto-resolution, and Member 1 risk integration", () => {
  const originalFetch = globalThis.fetch;
  const origProvider = env.AI_PROVIDER;
  const origAiUrl = env.AI_SERVICE_URL;

  afterEach(() => {
    globalThis.fetch = originalFetch;
    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = origProvider;
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = origAiUrl;
    vi.restoreAllMocks();
  });

  it("suppresses duplicate alerts inside cooldown window and auto-resolves on device reconnect", async () => {
    vi.spyOn(alertRepository, "getOrCreatePreferences").mockResolvedValue(SAMPLE_PREFS);
    const recentSpy = vi
      .spyOn(alertRepository, "findRecentAlertByDedupKey")
      .mockResolvedValueOnce(null)
      .mockResolvedValueOnce(SAMPLE_ALERT);
    const createSpy = vi
      .spyOn(alertRepository, "createAlertRecord")
      .mockResolvedValue(SAMPLE_ALERT);

    const first = await emitDeduplicatedAlert({
      userId: FARMER_A_ID,
      farmId: FARM_A_ID,
      deviceId: DEVICE_A_ID,
      alertType: "DEVICE_OFFLINE",
      severity: "WARNING",
      dedupKey: `device-offline:${DEVICE_A_ID}`,
      title: "Offline",
      message: "Lost connection",
    });
    expect(first.created).toBe(true);
    expect(createSpy).toHaveBeenCalledTimes(1);

    const duplicate = await emitDeduplicatedAlert({
      userId: FARMER_A_ID,
      farmId: FARM_A_ID,
      deviceId: DEVICE_A_ID,
      alertType: "DEVICE_OFFLINE",
      severity: "WARNING",
      dedupKey: `device-offline:${DEVICE_A_ID}`,
      title: "Offline",
      message: "Lost connection",
    });
    expect(duplicate.created).toBe(false);
    expect(duplicate.suppressedReason).toBe("cooldown_deduplicated");
    expect(recentSpy).toHaveBeenCalledTimes(2);

    vi.spyOn(alertRepository, "resolveOpenAlertsByDedupKey").mockResolvedValueOnce(1);
    vi.spyOn(alertRepository, "findRecentAlertByDedupKey").mockResolvedValueOnce(null);

    const reconn = await notifyDeviceReconnected({
      userId: FARMER_A_ID,
      farmId: FARM_A_ID,
      deviceId: DEVICE_A_ID,
      deviceName: "Node 1",
    });
    expect(reconn.resolvedCount).toBe(1);
  });

  it("lists alerts, updates preferences, and blocks Farmer B from acknowledging Farmer A alerts", async () => {
    vi.spyOn(alertRepository, "listAlertsForUser").mockResolvedValueOnce({
      items: [SAMPLE_ALERT],
      total: 1,
      unreadCount: 1,
      nextCursor: null,
    });

    const listRes = await request(app)
      .get("/api/v1/alerts")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(listRes.status).toBe(200);
    expect(listRes.body.data.unreadCount).toBe(1);

    vi.spyOn(alertRepository, "findAlertById").mockResolvedValue(SAMPLE_ALERT);

    const forbiddenAck = await request(app)
      .patch(`/api/v1/alerts/${ALERT_A_ID}/acknowledge`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_B_ID)}`);
    expect(forbiddenAck.status).toBe(403);

    vi.spyOn(alertRepository, "acknowledgeAlertRecord").mockResolvedValueOnce({
      ...SAMPLE_ALERT,
      isRead: true,
      isAcknowledged: true,
    });
    const okAck = await request(app)
      .patch(`/api/v1/alerts/${ALERT_A_ID}/acknowledge`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(okAck.status).toBe(200);
    expect(okAck.body.data.alert.isAcknowledged).toBe(true);

    vi.spyOn(alertRepository, "upsertPreferences").mockResolvedValueOnce({
      ...SAMPLE_PREFS,
      cooldownMinutes: 60,
    });
    const prefRes = await request(app)
      .patch("/api/v1/alerts/preferences")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({ cooldownMinutes: 60 });
    expect(prefRes.status).toBe(200);
    expect(prefRes.body.data.preferences.cooldownMinutes).toBe(60);
  });

  it("consumes Member 1 environmental risk intelligence without confirming a disease diagnosis", async () => {
    const farm: Farm = {
      id: FARM_A_ID,
      ownerId: FARMER_A_ID,
      name: "Cotton Plot",
      locationName: "Surat",
      latitude: 21.17,
      longitude: 72.83,
      areaHectares: 4,
      soilType: "Black",
      irrigationType: "Drip",
      notes: null,
      createdAt: new Date(),
      updatedAt: new Date(),
    };
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(farm);
    vi.spyOn(telemetryRepository, "getFarmDevicesWithLatestReadings").mockResolvedValueOnce([
      {
        id: DEVICE_A_ID,
        farmId: FARM_A_ID,
        registeredById: FARMER_A_ID,
        deviceKey: "dev_abc123",
        name: "Node 1",
        deviceType: "VIRTUAL",
        firmwareVersion: "1.0.0",
        hardwareModel: null,
        serialNumber: null,
        metadata: null,
        status: "ONLINE",
        isActive: true,
        deactivatedAt: null,
        lastSeenAt: new Date(),
        createdAt: new Date(),
        updatedAt: new Date(),
        sensors: [
          {
            id: "110e8400-e29b-41d4-a716-446655440011",
            deviceId: DEVICE_A_ID,
            sensorType: "HUMIDITY",
            unit: "%",
            label: "Humidity",
            calibrationOffset: null,
            minThreshold: null,
            maxThreshold: null,
            isActive: true,
            createdAt: new Date(),
            updatedAt: new Date(),
            readings: [
              {
                id: "r1",
                sensorId: "110e8400-e29b-41d4-a716-446655440011",
                messageId: "m1",
                value: 88,
                deviceRecordedAt: new Date(),
                recordedAt: new Date(),
              },
            ],
          },
        ],
      },
    ]);

    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = "fastapi";
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = "http://ai-service.local:8000";

    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          assessment_id: "a1b2",
          assessment_status: "ASSESSMENT_AVAILABLE",
          diagnosis_confirmed: false,
          risk_category: "NOT_AVAILABLE",
          statement: "High relative humidity observed within documented comparison band.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    ) as unknown as typeof fetch;

    vi.spyOn(alertRepository, "getOrCreatePreferences").mockResolvedValueOnce(SAMPLE_PREFS);
    vi.spyOn(alertRepository, "findRecentAlertByDedupKey").mockResolvedValueOnce(null);
    vi.spyOn(alertRepository, "createAlertRecord").mockResolvedValueOnce(SAMPLE_ALERT);

    const res = await request(app)
      .post("/api/v1/alerts/environmental-risk")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({ farmId: FARM_A_ID, crop: "cotton" });

    expect(res.status).toBe(200);
    expect(res.body.data.diagnosisConfirmed).toBe(false);
    expect(res.body.data.advisoryDisclaimer).toMatch(/NEVER confirms a disease diagnosis/);
    expect(res.body.data.status).toBe("ASSESSMENT_AVAILABLE");
  });
});
