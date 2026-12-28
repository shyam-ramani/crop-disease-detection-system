import type { IotDevice, Sensor } from "@prisma/client";
import { afterEach, describe, expect, it, vi } from "vitest";
import { subscribeToFarmTelemetry } from "../../src/integrations/mqtt/telemetry-stream.js";
import { buildDeviceTopic, parseDeviceTopic } from "../../src/integrations/mqtt/topic-parser.js";
import * as telemetryRepository from "../../src/repositories/telemetry.repository.js";
import {
  ingestMqttAckMessage,
  ingestMqttStatusMessage,
  ingestMqttTelemetryMessage,
} from "../../src/services/telemetry.service.js";

const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
const DEVICE_ID = "880e8400-e29b-41d4-a716-446655440003";

const SENSORS: Sensor[] = [
  {
    id: "110e8400-e29b-41d4-a716-446655440011",
    deviceId: DEVICE_ID,
    sensorType: "TEMPERATURE",
    unit: "°C",
    label: "Air Temp",
    calibrationOffset: null,
    minThreshold: 10,
    maxThreshold: 45,
    isActive: true,
    createdAt: new Date("2026-12-28T00:00:00.000Z"),
    updatedAt: new Date("2026-12-28T00:00:00.000Z"),
  },
  {
    id: "220e8400-e29b-41d4-a716-446655440022",
    deviceId: DEVICE_ID,
    sensorType: "HUMIDITY",
    unit: "%",
    label: "Air Humidity",
    calibrationOffset: 0.5,
    minThreshold: 20,
    maxThreshold: 95,
    isActive: true,
    createdAt: new Date("2026-12-28T00:00:00.000Z"),
    updatedAt: new Date("2026-12-28T00:00:00.000Z"),
  },
];

const ACTIVE_DEVICE: IotDevice & { sensors: Sensor[] } = {
  id: DEVICE_ID,
  farmId: FARM_ID,
  registeredById: "550e8400-e29b-41d4-a716-446655440000",
  deviceKey: "dev_0123456789abcdef",
  name: "Plot Node 1",
  deviceType: "VIRTUAL",
  firmwareVersion: "1.0.0",
  hardwareModel: "ESP32-S3",
  serialNumber: null,
  metadata: null,
  status: "ONLINE",
  isActive: true,
  deactivatedAt: null,
  lastSeenAt: null,
  createdAt: new Date("2026-12-28T00:00:00.000Z"),
  updatedAt: new Date("2026-12-28T00:00:00.000Z"),
  sensors: SENSORS,
};

describe("Phase 7 MQTT topic parser and telemetry ingestion reliability", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("parses and builds contract-compliant MQTT topics", () => {
    const topic = buildDeviceTopic(FARM_ID, "dev_0123456789abcdef", "telemetry");
    expect(topic).toBe(`v1/farms/${FARM_ID}/devices/dev_0123456789abcdef/telemetry`);
    expect(parseDeviceTopic(topic)).toEqual({
      version: "v1",
      farmId: FARM_ID,
      deviceIdentifier: "dev_0123456789abcdef",
      channel: "telemetry",
    });
    expect(parseDeviceTopic("v2/other/topic")).toBeNull();
  });

  it("rejects malformed JSON and future clock skew beyond tolerance", async () => {
    const topic = buildDeviceTopic(FARM_ID, ACTIVE_DEVICE.deviceKey, "telemetry");
    const serverNow = new Date("2026-12-28T10:00:00.000Z");

    const malformed = await ingestMqttTelemetryMessage(topic, "{bad-json", serverNow);
    expect(malformed.accepted).toBe(false);
    expect(malformed.reason).toBe("Malformed JSON payload");

    const futureSkew = await ingestMqttTelemetryMessage(
      topic,
      JSON.stringify({
        schemaVersion: "1.0",
        messageId: "msg-future-1",
        deviceKey: ACTIVE_DEVICE.deviceKey,
        timestamp: "2026-12-28T10:30:00.000Z", // 30m ahead (>120s tolerance)
        readings: { temperature: 28.4 },
      }),
      serverNow,
    );
    expect(futureSkew.accepted).toBe(false);
    expect(futureSkew.reason).toContain("tolerance");
  });

  it("ingests valid telemetry, handles missing sensors & duplicates, and pushes live SSE events", async () => {
    const topic = buildDeviceTopic(FARM_ID, ACTIVE_DEVICE.deviceKey, "telemetry");
    const serverNow = new Date("2026-12-28T10:00:00.000Z");

    vi.spyOn(telemetryRepository, "findDeviceForTelemetry").mockResolvedValue(ACTIVE_DEVICE);
    const insertSpy = vi
      .spyOn(telemetryRepository, "insertDeduplicatedReadings")
      .mockResolvedValueOnce({ insertedCount: 2 })
      .mockResolvedValueOnce({ insertedCount: 0 });
    const touchSpy = vi
      .spyOn(telemetryRepository, "updateDeviceConnectivityIfNewer")
      .mockResolvedValue();

    const receivedEvents: unknown[] = [];
    const unsubscribe = subscribeToFarmTelemetry(FARM_ID, (ev) => receivedEvents.push(ev));

    const payload = JSON.stringify({
      schemaVersion: "1.0",
      messageId: "msg-dedup-001",
      deviceKey: ACTIVE_DEVICE.deviceKey,
      timestamp: "2026-12-28T09:59:50.000Z",
      readings: {
        temperature: 29.0,
        humidity: 70.0,
        soilMoisture: 44.2, // Not configured on ACTIVE_DEVICE -> skipped cleanly
      },
    });

    const first = await ingestMqttTelemetryMessage(topic, payload, serverNow);
    expect(first.accepted).toBe(true);
    expect(first.insertedCount).toBe(2);
    expect(first.deduplicatedCount).toBe(0);
    expect(first.skippedSensorKeys).toEqual(["soilMoisture"]);
    expect(insertSpy.mock.calls[0]?.[0]?.[1]?.value).toBe(70.5); // Includes calibrationOffset
    expect(touchSpy).toHaveBeenCalledTimes(1);
    expect(receivedEvents).toHaveLength(1);

    // Duplicate messageId returns deduplicatedCount=2 and does not emit duplicate SSE event
    const duplicate = await ingestMqttTelemetryMessage(topic, payload, serverNow);
    expect(duplicate.accepted).toBe(true);
    expect(duplicate.insertedCount).toBe(0);
    expect(duplicate.deduplicatedCount).toBe(2);
    expect(receivedEvents).toHaveLength(1);

    unsubscribe();
  });

  it("handles status updates (LWT OFFLINE) and command ack payloads", async () => {
    vi.spyOn(telemetryRepository, "findDeviceForTelemetry").mockResolvedValueOnce(ACTIVE_DEVICE);
    const statusSpy = vi
      .spyOn(telemetryRepository, "updateDeviceConnectivityIfNewer")
      .mockResolvedValueOnce();

    const statusOk = await ingestMqttStatusMessage(
      buildDeviceTopic(FARM_ID, ACTIVE_DEVICE.deviceKey, "status"),
      JSON.stringify({ status: "OFFLINE", reason: "unexpected_disconnect" }),
    );
    expect(statusOk).toBe(true);
    expect(statusSpy).toHaveBeenCalledWith(DEVICE_ID, "OFFLINE", expect.any(Date), undefined);

    const ackSpy = vi
      .spyOn(telemetryRepository, "updateDeviceCommandStatusByCorrelation")
      .mockResolvedValueOnce({
        id: "cmd-1",
        deviceId: DEVICE_ID,
        issuedById: null,
        commandType: "SET_INTERVAL",
        payload: {},
        status: "ACKED",
        correlationId: "corr-12345",
        ackPayload: { ok: true },
        issuedAt: new Date(),
        ackedAt: new Date(),
      });

    const ackOk = await ingestMqttAckMessage(
      buildDeviceTopic(FARM_ID, ACTIVE_DEVICE.deviceKey, "ack"),
      JSON.stringify({ correlationId: "corr-12345", status: "ACKED", result: { ok: true } }),
    );
    expect(ackOk).toBe(true);
    expect(ackSpy).toHaveBeenCalledWith("corr-12345", "ACKED", { ok: true }, expect.any(Date));
  });
});
