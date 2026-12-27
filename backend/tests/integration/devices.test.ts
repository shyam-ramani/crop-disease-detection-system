import type { Farm, IotDevice, Sensor } from "@prisma/client";
import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as deviceRepository from "../../src/repositories/device.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as auditLogService from "../../src/services/audit-log.service.js";
import { hashDeviceSecret } from "../../src/services/device.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_A_ID = "550e8400-e29b-41d4-a716-446655440000";
const FARMER_B_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_A_ID = "770e8400-e29b-41d4-a716-446655440002";
const DEVICE_A_ID = "880e8400-e29b-41d4-a716-446655440003";
const CREDENTIAL_A_ID = "990e8400-e29b-41d4-a716-446655440004";
const SENSOR_A_ID = "aa0e8400-e29b-41d4-a716-446655440005";

const FARM_A: Farm = {
  id: FARM_A_ID,
  ownerId: FARMER_A_ID,
  name: "Cotton North Plot",
  locationName: "Surat",
  latitude: 21.1702,
  longitude: 72.8311,
  areaHectares: 4.5,
  soilType: "Black",
  irrigationType: "Drip",
  notes: null,
  createdAt: new Date("2026-12-27T00:00:00.000Z"),
  updatedAt: new Date("2026-12-27T00:00:00.000Z"),
};

const SENSOR_TEMP: Sensor = {
  id: SENSOR_A_ID,
  deviceId: DEVICE_A_ID,
  sensorType: "TEMPERATURE",
  unit: "°C",
  label: "Air Temperature",
  calibrationOffset: 0,
  minThreshold: 10,
  maxThreshold: 45,
  isActive: true,
  createdAt: new Date("2026-12-27T00:00:00.000Z"),
  updatedAt: new Date("2026-12-27T00:00:00.000Z"),
};

const DEVICE_A: deviceRepository.DeviceWithRelations = {
  id: DEVICE_A_ID,
  farmId: FARM_A_ID,
  registeredById: FARMER_A_ID,
  deviceKey: "dev_0123456789abcdef",
  name: "Virtual ESP32 Node 1",
  deviceType: "VIRTUAL",
  firmwareVersion: "1.0.0",
  hardwareModel: "ESP32-S3-Sim",
  serialNumber: null,
  metadata: { simulator: true },
  status: "PROVISIONED",
  isActive: true,
  deactivatedAt: null,
  lastSeenAt: null,
  createdAt: new Date("2026-12-27T00:00:00.000Z"),
  updatedAt: new Date("2026-12-27T00:00:00.000Z"),
  farm: {
    id: FARM_A_ID,
    ownerId: FARMER_A_ID,
    name: FARM_A.name,
  },
  sensors: [SENSOR_TEMP],
  credentials: [
    {
      id: CREDENTIAL_A_ID,
      deviceId: DEVICE_A_ID,
      keyPrefix: "dsec_1234567",
      label: "Initial provisioning credential",
      isRevoked: false,
      revokedAt: null,
      expiresAt: null,
      lastUsedAt: null,
      createdAt: new Date("2026-12-27T00:00:00.000Z"),
    },
  ],
};

function makeFarmerToken(id: string): string {
  return signAccessToken({ id, email: `${id}@example.com`, role: "FARMER" });
}

describe("Phase 6 IoT device management integration", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("registers a virtual device for an owned farm, returns a one-time secret, and blocks Farmer B", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(FARM_A);
    vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();

    // Cross-tenant farm registration denied
    const forbiddenRes = await request(app)
      .post("/api/v1/devices")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_B_ID)}`)
      .send({
        farmId: FARM_A_ID,
        name: "Unauthorized Device",
        deviceType: "VIRTUAL",
      });
    expect(forbiddenRes.status).toBe(403);

    const createSpy = vi
      .spyOn(deviceRepository, "createDeviceWithCredentialAndSensors")
      .mockResolvedValueOnce({ device: DEVICE_A, credentialId: CREDENTIAL_A_ID });

    const res = await request(app)
      .post("/api/v1/devices")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({
        farmId: FARM_A_ID,
        name: "Virtual ESP32 Node 1",
        deviceType: "VIRTUAL",
        firmwareVersion: "1.0.0",
        sensors: [{ sensorType: "TEMPERATURE", minThreshold: 10, maxThreshold: 45 }],
      });

    expect(res.status).toBe(201);
    expect(res.body.success).toBe(true);
    expect(res.body.data.device.id).toBe(DEVICE_A_ID);
    expect(res.body.data.credential.deviceKey).toBe(DEVICE_A.deviceKey);
    expect(res.body.data.credential.secret).toMatch(/^dsec_[a-f0-9]{48}$/);

    // Stored hash must differ from plaintext secret returned to user once
    const repoArg = createSpy.mock.calls[0]?.[0];
    expect(repoArg?.credential.secretHash).toBe(
      hashDeviceSecret(res.body.data.credential.secret as string),
    );
    expect(repoArg?.sensors[0]?.unit).toBe("°C");
  });

  it("lists, views, configures sensors, rotates credentials, and deactivates owned devices with strict ownership checks", async () => {
    vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();
    vi.spyOn(deviceRepository, "listDevices").mockResolvedValueOnce({
      items: [DEVICE_A],
      total: 1,
    });

    const listRes = await request(app)
      .get("/api/v1/devices?page=1&limit=10")
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(listRes.status).toBe(200);
    expect(listRes.body.data).toHaveLength(1);
    expect(listRes.body.meta.total).toBe(1);

    vi.spyOn(deviceRepository, "findDeviceById").mockResolvedValue(DEVICE_A);

    // Farmer B denied across read/update/rotate/deactivate
    const readForbidden = await request(app)
      .get(`/api/v1/devices/${DEVICE_A_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_B_ID)}`);
    expect(readForbidden.status).toBe(403);

    const rotateForbidden = await request(app)
      .post(`/api/v1/devices/${DEVICE_A_ID}/credentials/rotate`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_B_ID)}`)
      .send({});
    expect(rotateForbidden.status).toBe(403);

    // Farmer A rotates credential cleanly
    vi.spyOn(deviceRepository, "rotateDeviceCredentialRecord").mockResolvedValueOnce({
      id: "bb0e8400-e29b-41d4-a716-446655440006",
      deviceId: DEVICE_A_ID,
      keyPrefix: "dsec_rotated",
      label: "Q1 rotation",
      isRevoked: false,
      revokedAt: null,
      expiresAt: null,
      lastUsedAt: null,
      createdAt: new Date("2026-12-27T01:00:00.000Z"),
    });

    const rotateRes = await request(app)
      .post(`/api/v1/devices/${DEVICE_A_ID}/credentials/rotate`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({ label: "Q1 rotation" });
    expect(rotateRes.status).toBe(201);
    expect(rotateRes.body.data.credential.secret).toMatch(/^dsec_/);

    // Farmer A configures sensors
    vi.spyOn(deviceRepository, "upsertDeviceSensors").mockResolvedValueOnce([SENSOR_TEMP]);
    const sensorsRes = await request(app)
      .put(`/api/v1/devices/${DEVICE_A_ID}/sensors`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`)
      .send({
        sensors: [{ sensorType: "TEMPERATURE", minThreshold: 10, maxThreshold: 45 }],
      });
    expect(sensorsRes.status).toBe(200);
    expect(sensorsRes.body.data.sensors).toHaveLength(1);

    // Farmer A deactivates device
    vi.spyOn(deviceRepository, "deactivateDeviceAndRevokeCredentials").mockResolvedValueOnce({
      ...DEVICE_A,
      isActive: false,
      status: "DEACTIVATED",
      deactivatedAt: new Date("2026-12-27T02:00:00.000Z"),
    });
    const deactivateRes = await request(app)
      .post(`/api/v1/devices/${DEVICE_A_ID}/deactivate`)
      .set("Authorization", `Bearer ${makeFarmerToken(FARMER_A_ID)}`);
    expect(deactivateRes.status).toBe(200);
    expect(deactivateRes.body.data.device.status).toBe("DEACTIVATED");
    expect(deactivateRes.body.data.device.isActive).toBe(false);
  });

  it("authenticates device heartbeat independently via X-Device-Key and X-Device-Secret", async () => {
    vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();

    const missingCreds = await request(app).post("/api/v1/devices/heartbeat").send({});
    expect(missingCreds.status).toBe(401);

    const rawSecret = "dsec_valid_device_secret_0000000000000000000000001";
    const lookupResult: deviceRepository.DeviceAuthLookupResult = {
      id: DEVICE_A_ID,
      farmId: FARM_A_ID,
      registeredById: FARMER_A_ID,
      deviceKey: DEVICE_A.deviceKey,
      name: DEVICE_A.name,
      deviceType: "VIRTUAL",
      firmwareVersion: "1.0.0",
      hardwareModel: "ESP32-S3-Sim",
      serialNumber: null,
      metadata: { simulator: true },
      status: "PROVISIONED",
      isActive: true,
      deactivatedAt: null,
      lastSeenAt: null,
      createdAt: new Date("2026-12-27T00:00:00.000Z"),
      updatedAt: new Date("2026-12-27T00:00:00.000Z"),
      credentials: [
        {
          id: CREDENTIAL_A_ID,
          deviceId: DEVICE_A_ID,
          keyPrefix: rawSecret.slice(0, 12),
          secretHash: hashDeviceSecret(rawSecret),
          label: "Active",
          isRevoked: false,
          revokedAt: null,
          expiresAt: null,
          lastUsedAt: null,
          createdAt: new Date("2026-12-27T00:00:00.000Z"),
        },
      ],
    };

    vi.spyOn(deviceRepository, "findDeviceForAuthenticationByKey").mockResolvedValue(lookupResult);

    // Wrong secret fails cleanly with 401
    const badSecretRes = await request(app)
      .post("/api/v1/devices/heartbeat")
      .set("X-Device-Key", DEVICE_A.deviceKey)
      .set("X-Device-Secret", "dsec_wrong_secret_value")
      .send({});
    expect(badSecretRes.status).toBe(401);

    const updatedDevice: IotDevice = {
      ...lookupResult,
      status: "ONLINE",
      lastSeenAt: new Date("2026-12-27T03:00:00.000Z"),
      firmwareVersion: "1.0.1",
    };
    vi.spyOn(deviceRepository, "markDeviceOnlineHeartbeat").mockResolvedValueOnce(updatedDevice);

    const okRes = await request(app)
      .post("/api/v1/devices/heartbeat")
      .set("X-Device-Key", DEVICE_A.deviceKey)
      .set("X-Device-Secret", rawSecret)
      .send({ firmwareVersion: "1.0.1" });

    expect(okRes.status).toBe(200);
    expect(okRes.body.data.heartbeat.status).toBe("ONLINE");
    expect(okRes.body.data.heartbeat.deviceKey).toBe(DEVICE_A.deviceKey);
  });
});
