import { afterEach, describe, expect, it, vi } from "vitest";
import { parseEnv } from "../../src/config/env.js";
import { AppError } from "../../src/errors/AppError.js";
import {
  aiInferenceResponseSchema,
  FastApiAiClient,
  MockAiClient,
} from "../../src/integrations/ai/index.js";
import { getAiServiceStatus, runDiseaseInference } from "../../src/services/ai.service.js";

const SAMPLE_BUFFER = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

describe("AI environment validation", () => {
  it("requires AI_SERVICE_URL when AI_PROVIDER=fastapi", () => {
    expect(() => parseEnv({ AI_PROVIDER: "fastapi" })).toThrowError(/AI_SERVICE_URL/);

    const valid = parseEnv({
      AI_PROVIDER: "fastapi",
      AI_SERVICE_URL: "http://localhost:8000",
      AI_SERVICE_TIMEOUT_MS: "5000",
      AI_FALLBACK_TO_MOCK: "true",
    });

    expect(valid.AI_PROVIDER).toBe("fastapi");
    expect(valid.AI_SERVICE_URL).toBe("http://localhost:8000");
    expect(valid.AI_FALLBACK_TO_MOCK).toBe(true);
  });
});

describe("MockAiClient", () => {
  it("returns deterministic schema-valid predictions and healthy status", async () => {
    const client = new MockAiClient();
    const input = {
      imageBuffer: SAMPLE_BUFFER,
      filename: "tomato-leaf.png",
      mimeType: "image/png",
      cropName: "Tomato",
    };

    const first = await client.predictDisease(input);
    const second = await client.predictDisease(input);

    expect(first.inferenceSource).toBe("MOCK");
    expect(first.predictedDisease).toBe(second.predictedDisease);
    expect(first.confidence).toBe(second.confidence);
    expect(first.recommendations.length).toBeGreaterThan(0);
    expect(aiInferenceResponseSchema.safeParse(first).success).toBe(true);

    const health = await client.checkHealth();
    expect(health).toEqual({
      available: true,
      provider: "MOCK",
      details: "Mock AI predictor is active",
    });
  });
});

describe("FastApiAiClient", () => {
  const originalFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.fetch = originalFetch;
  });

  it("sends multipart form-data with optional API key and validates response schema", async () => {
    const mockFetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          predictedDisease: "Potato Late Blight",
          isHealthy: false,
          confidence: 0.93,
          severity: "HIGH",
          modelName: "resnet50-crop",
          modelVersion: "2.1.0",
          processingTimeMs: 85,
          recommendations: [
            {
              title: "Apply fungicide",
              category: "TREATMENT",
              description: "Apply recommended treatment.",
              priority: "HIGH",
              isVerified: true,
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000/",
      apiKey: "secret-key",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "potato.png",
      mimeType: "image/png",
      cropName: "Potato",
    });

    expect(mockFetch).toHaveBeenCalledWith(
      "http://ai-service.local:8000/predict",
      expect.objectContaining({
        method: "POST",
        headers: { "X-API-Key": "secret-key" },
      }),
    );
    expect(result.inferenceSource).toBe("FASTAPI");
    expect(result.predictedDisease).toBe("Potato Late Blight");
    expect(result.confidence).toBe(0.93);
  });

  it("throws 502 AppError on upstream HTTP failure, invalid contract, or network error", async () => {
    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    globalThis.fetch = vi
      .fn()
      .mockResolvedValueOnce(
        new Response("Upstream error", { status: 503 }),
      ) as unknown as typeof fetch;
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "leaf.png",
        mimeType: "image/png",
      }),
    ).rejects.toMatchObject({ statusCode: 502, code: "EXTERNAL_SERVICE_ERROR" });

    globalThis.fetch = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ invalid: true }), { status: 200 }),
      ) as unknown as typeof fetch;
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "leaf.png",
        mimeType: "image/png",
      }),
    ).rejects.toBeInstanceOf(AppError);

    globalThis.fetch = vi
      .fn()
      .mockRejectedValueOnce(new Error("ECONNREFUSED")) as unknown as typeof fetch;
    const health = await client.checkHealth();
    expect(health.available).toBe(false);
    expect(health.provider).toBe("FASTAPI");
  });

  it("supports Member 1 crop-specific FastAPI endpoints (/predict/cotton, /predict/groundnut)", async () => {
    const mockFetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          success: true,
          crop: "cotton",
          predicted_class: "bacterial_blight",
          confidence: 0.9973,
          low_confidence: false,
          top_3: [{ class: "bacterial_blight", confidence: 0.9973 }],
          model_name: "cotton_efficientnet_b0",
          inference_time_ms: 24.51,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "cotton-leaf.png",
      mimeType: "image/png",
      cropName: "Cotton",
    });

    expect(mockFetch).toHaveBeenCalledWith(
      "http://ai-service.local:8000/predict/cotton",
      expect.objectContaining({ method: "POST" }),
    );
    expect(result).toMatchObject({
      predictedDisease: "Cotton - Bacterial Blight",
      isHealthy: false,
      confidence: 0.9973,
      severity: "HIGH",
      modelName: "cotton_efficientnet_b0",
      inferenceSource: "FASTAPI",
      processingTimeMs: 25,
    });
    expect(result.recommendations.length).toBeGreaterThan(0);
  });
});

describe("ai.service orchestration & fallback", () => {
  it("falls back to MockAiClient only when allowFallback=true", async () => {
    const failingFastApi = {
      source: "FASTAPI" as const,
      predictDisease: vi.fn().mockRejectedValue(AppError.externalService("Down")),
      checkHealth: vi.fn().mockResolvedValue({ available: false, provider: "FASTAPI" as const }),
    };

    const input = {
      imageBuffer: SAMPLE_BUFFER,
      filename: "rice.png",
      mimeType: "image/png",
      cropName: "Rice",
    };

    await expect(runDiseaseInference(input, failingFastApi, false)).rejects.toThrowError(/Down/);

    const fallbackResult = await runDiseaseInference(input, failingFastApi, true);
    expect(fallbackResult.inferenceSource).toBe("MOCK");
    expect(fallbackResult.predictedDisease).toContain("Rice");

    const status = await getAiServiceStatus(failingFastApi);
    expect(status.configuredProvider).toBe("mock");
    expect(status.health.available).toBe(false);
  });
});
