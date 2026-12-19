import { describe, expect, it } from "vitest";
import {
  createPredictionBodySchema,
  listPredictionsQuerySchema,
  predictionIdParamsSchema,
} from "../../src/validators/prediction.validator.js";

const VALID_UUID = "550e8400-e29b-41d4-a716-446655440000";

describe("Prediction validators", () => {
  it("accepts single imageId or imageIds array and rejects missing image references", () => {
    expect(createPredictionBodySchema.safeParse({ imageId: VALID_UUID }).success).toBe(true);
    expect(
      createPredictionBodySchema.safeParse({ imageIds: [VALID_UUID], cropName: "Tomato" }).success,
    ).toBe(true);
    expect(createPredictionBodySchema.safeParse({ cropName: "Tomato" }).success).toBe(false);
    expect(createPredictionBodySchema.safeParse({ imageIds: [] }).success).toBe(false);
  });

  it("parses prediction list query filters including boolean isHealthy", () => {
    const res = listPredictionsQuerySchema.safeParse({
      page: "2",
      limit: "15",
      isHealthy: "false",
      status: "COMPLETED",
      search: "Blight",
    });

    expect(res.success).toBe(true);
    if (res.success) {
      expect(res.data).toEqual({
        page: 2,
        limit: 15,
        isHealthy: false,
        status: "COMPLETED",
        search: "Blight",
      });
    }

    expect(predictionIdParamsSchema.safeParse({ id: VALID_UUID }).success).toBe(true);
    expect(predictionIdParamsSchema.safeParse({ id: "bad-id" }).success).toBe(false);
  });
});
