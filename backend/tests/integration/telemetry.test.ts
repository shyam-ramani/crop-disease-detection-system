import type { Farm } from "@prisma/client";
import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as deviceRepository from "../../src/repositories/device.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as telemetryRepository from "../../src/repositories/telemetry.repository.js";
import * as auditLogService from "../../src/services/audit-log.service.js";
import { registerCommandPublisher } from "../../src/services/telemetry.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_A_ID = "550e8400-e29b-41d4-a716-446655440000";
const FARMER_B_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_A_ID = "770e8400-e29b-41d4-a716-446655440002";
const DEVICE_A_ID = "880e8400-e29b-41d4-a716-446655440003";

const FARM_A: Farm = {
  id: FARM_A_ID,
  ownerId: FARMER_A_ID,
  name: "Cotton Plot North",
  locationName: "Surat",
  latitude: 21.1702,
  longitude: 72.8311,
  areaHectares: 4.5,
  soilType: "Black",
  irrigationType: "Drip",
  notes: null,
  createdAt: new Date("2026-12-28T00:00:00.000Z"),
  updatedAt: new Date("2026-12-28T00:00:00.000Z"),
};

function makeFarmerToken(id: string): string {
  return signAccessToken({ id, email: `${id}@example.com`, role: "FARMER" });
}

describe("Phase 7 telemetry query & device command endpoints integration", () => {
  afterEach(() => {
    registerCommandPublisher(null);
    vi.restoreAllMocks();
  });

  it("enforces farm ownership on latest & historical telemetry and computes trends/staleness", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(FARM_A);

    const forbidden = await request(app)
      .get(`/api/v1/sensors/farms/${FARM_A_ID}/latest`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_B_ID)}`);
    expect(forbidden.status).toBe(403);

    const now = new Date();
    const tenSecondsAgo = new Date(now.getTime() - 10_000);
    const twoMinutesAgo = new Date(now.getTime() - 120_000);

    vi.spyOn(telemetryRepository, "getFarmDevicesWithLatestReadings").mockResolvedValueOnce([
      {
        id: DEVICE_A_ID,
        farmId: FARM_A_ID,
        registeredById: FARMER_A_ID,
        deviceKey: "dev_0123456789abcdef",
        name: "Virtual Node 1",
        deviceType: "VIRTUAL",
        firmwareVersion: "1.0.0",
        hardwareModel: null,
        serialNumber: null,
        metadata: null,
        status: "ONLINE",
        isActive: true,
        deactivatedAt: null,
        lastSeenAt: tenSecondsAgo,
        createdAt: twoMinutesAgo,
        updatedAt: tenSecondsAgo,
        sensors: [
          {
            id: "110e8400-e29b-41d4-a716-446655440011",
            deviceId: DEVICE_A_ID,
            sensorType: "TEMPERATURE",
            unit: "°C",
            label: "Temperature",
            calibrationOffset: null,
            minThreshold: 10,
            maxThreshold: 45,
            isActive: true,
            createdAt: twoMinutesAgo,
            updatedAt: twoMinutesAgo,
            readings: [
              {
                id: "r2",
                sensorId: "110e8400-e29b-41d4-a716-446655440011",
                messageId: "m2",
                value: 30.2,
                deviceRecordedAt: tenSecondsAgo,
                recordedAt: tenSecondsAgo,
              },
              {
                id: "r1",
                sensorId: "110e8400-e29b-41d4-a716-446655440011",
                messageId: "m1",
                value: 28.4,
                deviceRecordedAt: twoMinutesAgo,
                recordedAt: twoMinutesAgo,
              },
            ],
          },
        ],
      },
    ]);

    const latestRes = await request(app)
      .get(`/api/v1/sensors/farms/${FARM_A_ID}/latest`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(latestRes.status).toBe(200);
    expect(latestRes.body.data.sensors[0]).toMatchObject({
      sensorType: "TEMPERATURE",
      value: 30.2,
      previousValue: 28.4,
      trend: "UP",
      isStale: false,
    });

    vi.spyOn(telemetryRepository, "querySensorReadingsHistory").mockResolvedValueOnce({
      items: [],
      total: 0,
      summary: { count: 0, min: null, max: null, avg: null },
    });
    const historyRes = await request(app)
      .get(`/api/v1/sensors/readings?farmId=${FARM_A_ID}&range=24h&sensorType=TEMPERATURE`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(historyRes.status).toBe(200);
    expect(historyRes.body.data.summary).toEqual({ count: 0, min: null, max: null, avg: null });
  });

  it("issues downlink MQTT device commands cleanly with audit logging", async () => {
    vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();
    vi.spyOn(deviceRepository, "findDeviceById").mockResolvedValue({
      id: DEVICE_A_ID,
      farmId: FARM_A_ID,
      registeredById: FARMER_A_ID,
      deviceKey: "dev_0123456789abcdef",
      name: "Virtual Node 1",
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
      farm: { id: FARM_A_ID, ownerId: FARMER_A_ID, name: FARM_A.name },
      sensors: [],
      credentials: [],
    });

    const pubMock = vi.fn().mockResolvedValueOnce(true);
    registerCommandPublisher(pubMock);

    const createCmdSpy = vi
      .spyOn(telemetryRepository, "createDeviceCommandRecord")
      .mockResolvedValueOnce({
        id: "cmd-uuid-1",
        deviceId: DEVICE_A_ID,
        issuedById: FARMER_A_ID,
        commandType: "SET_INTERVAL",
        payload: { intervalMs: 10000 },
        status: "SENT",
        correlationId: "corr-1234",
        ackPayload: null,
        issuedAt: new Date(),
        ackedAt: null,
      });

    const res = await request(app)
      .post(`/api/v1/devices/${DEVICE_A_ID}/commands`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({ commandType: "SET_INTERVAL", payload: { intervalMs: 10000 } });

    expect(res.status).toBe(201);
    expect(pubMock).toHaveBeenCalledWith(
      `v1/farms/${FARM_A_ID}/devices/dev_0123456789abcdef/commands`,
      expect.objectContaining({ commandType: "SET_INTERVAL" }),
    );
    expect(createCmdSpy).toHaveBeenCalledWith(
      expect.objectContaining({ status: "SENT", commandType: "SET_INTERVAL" }),
    );
  });
});
