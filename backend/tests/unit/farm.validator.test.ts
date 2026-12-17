import { describe, expect, it } from "vitest";
import {
  createFarmBodySchema,
  farmIdParamsSchema,
  listFarmsQuerySchema,
  updateFarmBodySchema,
} from "../../src/validators/farm.validator.js";

describe("Farm validators", () => {
  it("validates farm creation payload and paired coordinates", () => {
    const valid = createFarmBodySchema.safeParse({
      name: "Green Valley Plot",
      locationName: "Pune North",
      latitude: "18.5204",
      longitude: "73.8567",
      areaHectares: "3.5",
      soilType: "Loamy",
      irrigationType: "Drip",
    });

    expect(valid.success).toBe(true);
    if (valid.success) {
      expect(valid.data.latitude).toBe(18.5204);
      expect(valid.data.longitude).toBe(73.8567);
      expect(valid.data.areaHectares).toBe(3.5);
    }

    const unpairedCoords = createFarmBodySchema.safeParse({
      name: "Green Valley Plot",
      latitude: 18.5204,
    });
    expect(unpairedCoords.success).toBe(false);

    const negativeArea = createFarmBodySchema.safeParse({
      name: "Green Valley Plot",
      areaHectares: -2,
    });
    expect(negativeArea.success).toBe(false);
  });

  it("validates partial farm updates and rejects empty payloads", () => {
    expect(updateFarmBodySchema.safeParse({ name: "Updated Plot" }).success).toBe(true);
    expect(updateFarmBodySchema.safeParse({ latitude: null, longitude: null }).success).toBe(true);
    expect(updateFarmBodySchema.safeParse({}).success).toBe(false);
    expect(updateFarmBodySchema.safeParse({ latitude: 18.5 }).success).toBe(false);
  });

  it("validates list query parameters and UUID params", () => {
    const query = listFarmsQuerySchema.safeParse({
      page: "2",
      limit: "25",
      search: "valley",
      soilType: "Loamy",
    });
    expect(query.success).toBe(true);
    if (query.success) {
      expect(query.data).toEqual({
        page: 2,
        limit: 25,
        search: "valley",
        soilType: "Loamy",
      });
    }

    expect(
      farmIdParamsSchema.safeParse({ id: "550e8400-e29b-41d4-a716-446655440000" }).success,
    ).toBe(true);
    expect(farmIdParamsSchema.safeParse({ id: "bad-id" }).success).toBe(false);
  });
});
