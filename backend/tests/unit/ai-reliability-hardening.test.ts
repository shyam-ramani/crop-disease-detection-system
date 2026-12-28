import type { CropImage, Farm } from "@prisma/client";
import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { FastApiAiClient } from "../../src/integrations/ai/fastapi-ai.client.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import * as aiService from "../../src/services/ai.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const SAMPLE_BUFFER = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function makeCottonPayload() {
  return {
    success: true,
    crop: "cotton",
    predicted_class: "healthy",
    prediction_status: "ACCEPTED",
    displayable_class: "healthy",
    confidence: 0.96,
    low_confidence: false,
    top_3: [{ class: "healthy", confidence: 0.96 }],
    model_name: "cotton_efficientnet_b0",
    inference_time_ms: 42,
  };
}

describe("Phase 4 FastAPI AI reliability hardening", () => {
  const originalFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("propagates sanitized X-Request-ID and retries transient 503 failures with backoff", async () => {
    const mockFetch = vi
      .fn()
      .mockResolvedValueOnce(new Response("transient overload", { status: 503 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify(makeCottonPayload()), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      apiKey: "test-api-key",
      timeoutMs: 5000,
      maxRetries: 2,
      retryBaseDelayMs: 10,
      circuitBreakerThreshold: 3,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "cotton.png",
      mimeType: "image/png",
      cropName: "cotton",
      requestId: "req_abc-123",
    });

    expect(mockFetch).toHaveBeenCalledTimes(2);
    const [, init] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(init.headers).toEqual({
      "X-API-Key": "test-api-key",
      "X-Request-ID": "req_abc-123",
    });
    expect(result.isHealthy).toBe(true);
    expect(result.predictedDisease).toBe("Cotton - Healthy");
  });

  it("opens the circuit breaker across repeated 503 failures and maps 401 cleanly", async () => {
    globalThis.fetch = vi
      .fn()
      .mockResolvedValue(new Response("unavailable", { status: 503 })) as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
      maxRetries: 0,
      circuitBreakerThreshold: 2,
      circuitResetMs: 60_000,
    });

    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 503 });

    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 503 });

    // Third call trips open circuit without invoking fetch again
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toThrowError(/circuit breaker/i);
    expect(globalThis.fetch).toHaveBeenCalledTimes(2);

    const authClient = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });
    globalThis.fetch = vi
      .fn()
      .mockResolvedValueOnce(
        new Response("unauthorized", { status: 401 }),
      ) as unknown as typeof fetch;

    await expect(
      authClient.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 502, code: "EXTERNAL_SERVICE_ERROR" });
  });

  it("reports unavailable health when FastAPI reports unhealthy model loading", async () => {
    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "unhealthy",
          models_loaded: { cotton: false, groundnut: false },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    ) as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 3000,
    });
    const status = await client.checkHealth();
    expect(status.available).toBe(false);
    expect(status.details).toContain("unhealthy");
  });

  it("deduplicates prediction requests when Idempotency-Key matches an existing prediction", async () => {
    const FARMER_ID = "550e8400-e29b-41d4-a716-446655440000";
    const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
    const CROP_ID = "880e8400-e29b-41d4-a716-446655440003";
    const IMAGE_ID = "990e8400-e29b-41d4-a716-446655440004";
    const PREDICTION_ID = "aa0e8400-e29b-41d4-a716-446655440005";

    const existingFarm: Farm = {
      id: FARM_ID,
      ownerId: FARMER_ID,
      name: "Cotton Plot",
      locationName: null,
      latitude: null,
      longitude: null,
      areaHectares: null,
      soilType: null,
      irrigationType: null,
      notes: null,
      createdAt: new Date("2026-12-27T00:00:00.000Z"),
      updatedAt: new Date("2026-12-27T00:00:00.000Z"),
    };
    const existingImage: CropImage = {
      id: IMAGE_ID,
      uploadedById: FARMER_ID,
      farmId: FARM_ID,
      cropId: CROP_ID,
      predictionId: PREDICTION_ID,
      storageProvider: "LOCAL",
      storageKey: "crops/img.png",
      publicUrl: `/api/v1/uploads/${IMAGE_ID}/file`,
      originalFilename: "img.png",
      mimeType: "image/png",
      sizeBytes: 120,
      width: 256,
      height: 256,
      checksum: "abc",
      createdAt: new Date("2026-12-27T00:00:00.000Z"),
    };
    const existingPrediction: predictionRepository.PredictionWithRelations = {
      id: PREDICTION_ID,
      farmerId: FARMER_ID,
      farmId: FARM_ID,
      cropId: CROP_ID,
      idempotencyKey: "pred-req-key-12345",
      status: "COMPLETED",
      predictedDisease: "Cotton - Healthy",
      isHealthy: true,
      confidence: 0.95,
      severity: "NONE",
      severityAssessment: null,
      farmerExplanation: null,
      modelName: "cotton_efficientnet_b0",
      modelVersion: "1.0.0",
      inferenceSource: "MOCK",
      rawResponse: {},
      processingTimeMs: 5,
      errorMessage: null,
      predictedAt: new Date("2026-12-27T00:00:00.000Z"),
      createdAt: new Date("2026-12-27T00:00:00.000Z"),
      updatedAt: new Date("2026-12-27T00:00:00.000Z"),
      images: [existingImage],
      recommendations: [],
    };

    const idempSpy = vi
      .spyOn(predictionRepository, "findPredictionByIdempotencyKey")
      .mockResolvedValueOnce(existingPrediction);
    const inferenceSpy = vi.spyOn(aiService, "runDiseaseInference");
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(existingFarm);
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValue(null);

    const token = signAccessToken({ id: FARMER_ID, email: "farmer@example.com", role: "FARMER" });
    const res = await request(app)
      .post("/api/v1/predictions")
      .set("Authorization", `Bearer ${token}`)
      .set("Idempotency-Key", "pred-req-key-12345")
      .send({ imageId: IMAGE_ID, farmId: FARM_ID });

    expect(res.status).toBe(201);
    expect(res.body.data.prediction.id).toBe(PREDICTION_ID);
    expect(idempSpy).toHaveBeenCalledWith(FARMER_ID, "pred-req-key-12345");
    expect(inferenceSpy).not.toHaveBeenCalled();
  });
});
