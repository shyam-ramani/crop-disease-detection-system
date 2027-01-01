import type { Farm } from "@prisma/client";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as telemetryRepository from "../../src/repositories/telemetry.repository.js";
import {
  getOwnedAggregatedTelemetry,
  purgeExpiredTelemetryReadings,
  queryOwnedTelemetryReadings,
} from "../../src/services/telemetry.service.js";
import type { AuthenticatedUser } from "../../src/types/express.d.js";

const OWNER: AuthenticatedUser = {
  id: "550e8400-e29b-41d4-a716-446655440000",
  email: "farmer@example.com",
  role: "FARMER",
};
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";

const FARM: Farm = {
  id: FARM_ID,
  ownerId: OWNER.id,
  name: "Cotton Plot",
  locationName: "Surat",
  latitude: null,
  longitude: null,
  areaHectares: null,
  soilType: null,
  irrigationType: null,
  notes: null,
  createdAt: new Date(),
  updatedAt: new Date(),
};

describe("Phase 12 scalability: cursor pagination, aggregation, and data retention", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("forwards cursor pagination and exposes nextCursor cleanly", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(FARM);
    const repoSpy = vi
      .spyOn(telemetryRepository, "querySensorReadingsHistory")
      .mockResolvedValueOnce({
        items: [],
        total: 120,
        nextCursor: "990e8400-e29b-41d4-a716-446655440099",
        summary: { count: 120, min: 20, max: 35, avg: 27.5 },
      });

    const cursorId = "110e8400-e29b-41d4-a716-446655440001";
    const result = await queryOwnedTelemetryReadings(OWNER, {
      farmId: FARM_ID,
      cursor: cursorId,
      limit: 20,
    });

    expect(result.nextCursor).toBe("990e8400-e29b-41d4-a716-446655440099");
    expect(repoSpy).toHaveBeenCalledWith(expect.objectContaining({ cursor: cursorId, take: 20 }));
  });

  it("aggregates historical telemetry rows into hourly min/avg/max buckets", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(FARM);
    vi.spyOn(telemetryRepository, "listSensorReadingsForAggregation").mockResolvedValueOnce([
      {
        value: 26.0,
        recordedAt: new Date("2026-12-28T10:15:00.000Z"),
        deviceRecordedAt: new Date("2026-12-28T10:15:00.000Z"),
      },
      {
        value: 30.0,
        recordedAt: new Date("2026-12-28T10:45:00.000Z"),
        deviceRecordedAt: new Date("2026-12-28T10:45:00.000Z"),
      },
      {
        value: 33.0,
        recordedAt: new Date("2026-12-28T11:05:00.000Z"),
        deviceRecordedAt: new Date("2026-12-28T11:05:00.000Z"),
      },
    ]);

    const agg = await getOwnedAggregatedTelemetry(OWNER, {
      farmId: FARM_ID,
      sensorType: "TEMPERATURE",
      bucket: "hour",
      range: "24h",
    });

    expect(agg.buckets).toEqual([
      {
        bucketStart: "2026-12-28T10:00:00.000Z",
        count: 2,
        min: 26,
        avg: 28,
        max: 30,
      },
      {
        bucketStart: "2026-12-28T11:00:00.000Z",
        count: 1,
        min: 33,
        avg: 33,
        max: 33,
      },
    ]);
  });

  it("enforces at least a 7-day retention floor during cleanup", async () => {
    const deleteSpy = vi
      .spyOn(telemetryRepository, "deleteSensorReadingsBefore")
      .mockResolvedValueOnce(42);

    const beforeCall = Date.now();
    const deleted = await purgeExpiredTelemetryReadings(1);
    expect(deleted).toBe(42);

    const cutoffArg = deleteSpy.mock.calls[0]?.[0];
    expect(cutoffArg).toBeInstanceOf(Date);
    const daysAgo = (beforeCall - (cutoffArg?.getTime() ?? beforeCall)) / (24 * 60 * 60 * 1000);
    expect(daysAgo).toBeGreaterThanOrEqual(6.9);
  });
});
