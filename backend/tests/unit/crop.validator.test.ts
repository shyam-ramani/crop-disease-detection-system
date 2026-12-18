import { describe, expect, it } from "vitest";
import {
  createCropBodySchema,
  cropIdParamsSchema,
  listCropsQuerySchema,
  updateCropBodySchema,
} from "../../src/validators/crop.validator.js";

const VALID_UUID = "550e8400-e29b-41d4-a716-446655440000";

describe("Crop validators", () => {
  it("validates crop creation payload and planting/harvest date order", () => {
    const valid = createCropBodySchema.safeParse({
      farmId: VALID_UUID,
      cropName: "Tomato",
      varietyName: "Roma",
      plantedAt: "2026-12-01T00:00:00.000Z",
      expectedHarvestAt: "2027-02-15T00:00:00.000Z",
      areaHectares: "1.5",
    });

    expect(valid.success).toBe(true);
    if (valid.success) {
      expect(valid.data.status).toBe("ACTIVE");
      expect(valid.data.areaHectares).toBe(1.5);
    }

    const invertedDates = createCropBodySchema.safeParse({
      farmId: VALID_UUID,
      cropName: "Tomato",
      plantedAt: "2026-12-15T00:00:00.000Z",
      expectedHarvestAt: "2026-12-01T00:00:00.000Z",
    });
    expect(invertedDates.success).toBe(false);
  });

  it("validates partial crop updates and rejects empty payloads", () => {
    expect(updateCropBodySchema.safeParse({ status: "HARVESTED" }).success).toBe(true);
    expect(updateCropBodySchema.safeParse({}).success).toBe(false);
    expect(
      updateCropBodySchema.safeParse({
        plantedAt: "2026-12-15T00:00:00.000Z",
        actualHarvestAt: "2026-12-10T00:00:00.000Z",
      }).success,
    ).toBe(false);
  });

  it("validates query filters and UUID route params", () => {
    const query = listCropsQuerySchema.safeParse({
      page: "1",
      limit: "20",
      farmId: VALID_UUID,
      status: "ACTIVE",
      search: "roma",
    });
    expect(query.success).toBe(true);
    expect(cropIdParamsSchema.safeParse({ id: VALID_UUID }).success).toBe(true);
    expect(cropIdParamsSchema.safeParse({ id: "invalid" }).success).toBe(false);
  });
});
