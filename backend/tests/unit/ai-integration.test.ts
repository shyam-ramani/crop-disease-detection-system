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

function makeCottonResponse(overrides: Record<string, unknown> = {}) {
  return {
    success: true,
    crop: "cotton",
    predicted_class: "bacterial_blight",
    prediction_status: "ACCEPTED",
    displayable_class: "bacterial_blight",
    model_version: "1.0.0",
    confidence: 0.9521,
    low_confidence: false,
    confidence_note:
      "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness.",
    top_3: [
      { class: "bacterial_blight", confidence: 0.9521 },
      { class: "leaf_reddening", confidence: 0.0312 },
      { class: "healthy", confidence: 0.0167 },
    ],
    model_name: "cotton_efficientnet_b0",
    inference_time_ms: 431.09,
    ...overrides,
  };
}

function makeGroundnutResponse(overrides: Record<string, unknown> = {}) {
  return {
    success: true,
    crop: "groundnut",
    predicted_class: "early_leaf_spot",
    prediction_status: "ACCEPTED",
    displayable_class: "early_leaf_spot",
    model_version: "1.0.0",
    confidence: 0.8842,
    low_confidence: false,
    confidence_note:
      "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness.",
    top_3: [
      { class: "early_leaf_spot", confidence: 0.8842 },
      { class: "late_leaf_spot", confidence: 0.0911 },
      { class: "healthy_leaf", confidence: 0.0247 },
    ],
    model_name: "groundnut_efficientnet_b0",
    inference_time_ms: 398.5,
    ...overrides,
  };
}

describe("AI environment validation", () => {
  it("requires AI_SERVICE_URL when AI_PROVIDER=fastapi", () => {
    expect(() => parseEnv({ AI_PROVIDER: "fastapi" })).toThrowError(/AI_SERVICE_URL/);

    const valid = parseEnv({
      AI_PROVIDER: "fastapi",
      AI_SERVICE_URL: "http://127.0.0.1:8000",
      AI_SERVICE_TIMEOUT_MS: "15000",
      AI_FALLBACK_TO_MOCK: "false",
    });

    expect(valid.AI_PROVIDER).toBe("fastapi");
    expect(valid.AI_SERVICE_URL).toBe("http://127.0.0.1:8000");
    expect(valid.AI_SERVICE_TIMEOUT_MS).toBe(15000);
    expect(valid.AI_FALLBACK_TO_MOCK).toBe(false);
  });
});

describe("MockAiClient (isolated test helper)", () => {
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

  it("sends multipart form-data with field name 'file' to /predict/cotton", async () => {
    const mockFetch = vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify(makeCottonResponse()), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000/",
      apiKey: "secret-key",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "cotton-leaf.png",
      mimeType: "image/png",
      cropName: "Cotton",
    });

    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [calledUrl, calledInit] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(calledUrl).toBe("http://ai-service.local:8000/predict/cotton");
    expect(calledInit.method).toBe("POST");
    expect(calledInit.headers).toEqual({ "X-API-Key": "secret-key" });
    expect(calledInit.body).toBeInstanceOf(FormData);
    const formData = calledInit.body as FormData;
    const uploadedFile = formData.get("file");
    expect(uploadedFile).toBeTruthy();

    expect(result).toMatchObject({
      predictedDisease: "Cotton - Bacterial Blight",
      isHealthy: false,
      confidence: 0.9521,
      severity: "HIGH",
      modelName: "cotton_efficientnet_b0",
      inferenceSource: "FASTAPI",
      processingTimeMs: 431,
    });
    expect(result.rawResponse.top_3).toHaveLength(3);
    expect(result.recommendations.length).toBeGreaterThan(0);
  });

  it("sends multipart form-data with field name 'file' to /predict/groundnut", async () => {
    const mockFetch = vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify(makeGroundnutResponse()), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "groundnut-leaf.png",
      mimeType: "image/png",
      cropName: "groundnut",
    });

    const [calledUrl, calledInit] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(calledUrl).toBe("http://ai-service.local:8000/predict/groundnut");
    expect((calledInit.body as FormData).get("file")).toBeTruthy();
    expect(result).toMatchObject({
      predictedDisease: "Groundnut - Early Leaf Spot",
      isHealthy: false,
      confidence: 0.8842,
      severity: "MEDIUM",
      modelName: "groundnut_efficientnet_b0",
      inferenceSource: "FASTAPI",
      processingTimeMs: 399,
    });
  });

  it("handles low-confidence responses with monitoring guidance", async () => {
    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify(
          makeCottonResponse({
            confidence: 0.42,
            low_confidence: true,
          }),
        ),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    ) as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "blurry.png",
      mimeType: "image/png",
      cropName: "cotton",
    });

    expect(result.rawResponse.low_confidence).toBe(true);
    expect(result.confidence).toBe(0.42);
    expect(result.recommendations[0]?.title).toMatch(/Retake/i);
  });

  it("rejects unsupported crops and empty image buffers with 400", async () => {
    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "wheat.png",
        mimeType: "image/png",
        cropName: "wheat",
      }),
    ).rejects.toMatchObject({ statusCode: 400, code: "BAD_REQUEST" });

    await expect(
      client.predictDisease({
        imageBuffer: Buffer.alloc(0),
        filename: "empty.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 400, code: "BAD_REQUEST" });
  });

  it("maps upstream HTTP error statuses (400, 413, 415, 503, 504) accurately", async () => {
    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const cases = [
      { upstream: 400, expected: 400, code: "BAD_REQUEST" },
      { upstream: 413, expected: 413, code: "PAYLOAD_TOO_LARGE" },
      { upstream: 415, expected: 415, code: "UNSUPPORTED_MEDIA_TYPE" },
      { upstream: 503, expected: 503, code: "SERVICE_UNAVAILABLE" },
      { upstream: 504, expected: 504, code: "GATEWAY_TIMEOUT" },
      { upstream: 500, expected: 502, code: "EXTERNAL_SERVICE_ERROR" },
    ];

    for (const c of cases) {
      globalThis.fetch = vi
        .fn()
        .mockResolvedValueOnce(
          new Response("sensitive internal traceback", { status: c.upstream }),
        ) as unknown as typeof fetch;

      await expect(
        client.predictDisease({
          imageBuffer: SAMPLE_BUFFER,
          filename: "leaf.png",
          mimeType: "image/png",
          cropName: "cotton",
        }),
      ).rejects.toMatchObject({ statusCode: c.expected, code: c.code });
    }
  });

  it("maps timeout to 504 and network unavailability to 503", async () => {
    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const timeoutErr = new DOMException("Timed out", "TimeoutError");
    globalThis.fetch = vi.fn().mockRejectedValueOnce(timeoutErr) as unknown as typeof fetch;
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "leaf.png",
        mimeType: "image/png",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 504, code: "GATEWAY_TIMEOUT" });

    globalThis.fetch = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("fetch failed")) as unknown as typeof fetch;
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "leaf.png",
        mimeType: "image/png",
        cropName: "groundnut",
      }),
    ).rejects.toMatchObject({ statusCode: 503, code: "SERVICE_UNAVAILABLE" });
  });

  it("rejects malformed JSON and invalid response payloads", async () => {
    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    globalThis.fetch = vi
      .fn()
      .mockResolvedValueOnce(new Response("not-json", { status: 200 })) as unknown as typeof fetch;
    await expect(
      client.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "leaf.png",
        mimeType: "image/png",
        cropName: "cotton",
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
        cropName: "cotton",
      }),
    ).rejects.toBeInstanceOf(AppError);

    globalThis.fetch = vi
      .fn()
      .mockRejectedValueOnce(new Error("ECONNREFUSED")) as unknown as typeof fetch;
    const health = await client.checkHealth();
    expect(health.available).toBe(false);
    expect(health.provider).toBe("FASTAPI");
  });

  it("routes tomato to /experimental/predict/tomato with empty recommendations, null severity, and expert review required", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          success: true,
          crop: "tomato",
          predicted_class: "yellow_leaf_curl_virus",
          displayable_class: "yellow_leaf_curl_virus",
          prediction_status: "PREDICTED_PROVISIONAL",
          confidence: 0.91,
          low_confidence: false,
          top_3: [{ class: "yellow_leaf_curl_virus", confidence: 0.91 }],
          model_name: "tomato_efficientnet_b0",
          model_version: "exp-1.0.0",
          inference_time_ms: 42,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "tomato.jpg",
      mimeType: "image/jpeg",
      cropName: "tomato",
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("http://ai-service.local:8000/experimental/predict/tomato");
    expect(result.predictedDisease).toBe("Tomato - Yellow Leaf Curl Virus");
    expect(result.isHealthy).toBe(false);
    expect(result.severity).toBeNull();
    expect(result.recommendations).toEqual([]);
    expect(result.requiresExpertReview).toBe(true);
  });

  it("holds back tomato displayable_class when prediction_status is UNCERTAIN", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          success: true,
          crop: "tomato",
          predicted_class: "early_blight",
          displayable_class: null,
          prediction_status: "UNCERTAIN",
          confidence: 0.42,
          low_confidence: true,
          model_name: "tomato_efficientnet_b0",
          model_version: "exp-1.0.0",
          inference_time_ms: 35,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    const result = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "tomato.jpg",
      mimeType: "image/jpeg",
      cropName: "tomato",
    });

    expect(result.predictedDisease).toBeNull();
    expect(result.isHealthy).toBeNull();
    expect(result.severity).toBeNull();
    expect(result.recommendations).toEqual([]);
    expect(result.requiresExpertReview).toBe(true);
  });

  it("rejects tomato on predictDiseaseV2 without calling /v2/predict/tomato", async () => {
    const fetchMock = vi.fn();
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
    });

    await expect(
      client.predictDiseaseV2({
        imageBuffer: SAMPLE_BUFFER,
        filename: "tomato.jpg",
        mimeType: "image/jpeg",
        cropName: "tomato",
      }),
    ).rejects.toMatchObject({ statusCode: 400, code: "BAD_REQUEST" });

    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("retries transient 503 responses and opens circuit breaker after repeated failures", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("unavailable", { status: 503 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            success: true,
            crop: "cotton",
            predicted_class: "healthy",
            displayable_class: "healthy",
            prediction_status: "ACCEPTED",
            confidence: 0.96,
            low_confidence: false,
            model_name: "cotton_efficientnet_b0",
            model_version: "1.0.0",
            inference_time_ms: 20,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const client = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
      maxRetries: 1,
      retryBaseDelayMs: 10,
      circuitBreakerThreshold: 2,
      circuitResetMs: 5000,
    });

    const recovered = await client.predictDisease({
      imageBuffer: SAMPLE_BUFFER,
      filename: "cotton.jpg",
      mimeType: "image/jpeg",
      cropName: "cotton",
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(recovered.predictedDisease).toBe("Cotton - Healthy");
    expect(recovered.recommendations.length).toBeGreaterThan(0);

    // Exhaust circuit breaker with 2 consecutive 503 responses (no retries).
    const failClient = new FastApiAiClient({
      baseUrl: "http://ai-service.local:8000",
      timeoutMs: 5000,
      maxRetries: 0,
      circuitBreakerThreshold: 2,
      circuitResetMs: 30_000,
    });
    const failFetch = vi
      .fn()
      .mockResolvedValue(new Response("unavailable", { status: 503 }));
    globalThis.fetch = failFetch as unknown as typeof fetch;

    await expect(
      failClient.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.jpg",
        mimeType: "image/jpeg",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 503 });
    await expect(
      failClient.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.jpg",
        mimeType: "image/jpeg",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({ statusCode: 503 });

    const callsBeforeOpen = failFetch.mock.calls.length;
    await expect(
      failClient.predictDisease({
        imageBuffer: SAMPLE_BUFFER,
        filename: "cotton.jpg",
        mimeType: "image/jpeg",
        cropName: "cotton",
      }),
    ).rejects.toMatchObject({
      statusCode: 503,
      message: expect.stringMatching(/circuit breaker/i),
    });
    expect(failFetch.mock.calls.length).toBe(callsBeforeOpen);
  });
});

describe("ai.service orchestration (no silent mock fallback)", () => {
  it("propagates FastAPI errors without falling back to MockAiClient", async () => {
    const failingFastApi = {
      source: "FASTAPI" as const,
      predictDisease: vi
        .fn()
        .mockRejectedValue(AppError.aiServiceUnavailable("AI service unavailable")),
      checkHealth: vi.fn().mockResolvedValue({ available: false, provider: "FASTAPI" as const }),
    };

    const input = {
      imageBuffer: SAMPLE_BUFFER,
      filename: "cotton.png",
      mimeType: "image/png",
      cropName: "cotton",
    };

    await expect(runDiseaseInference(input, failingFastApi)).rejects.toMatchObject({
      statusCode: 503,
      code: "SERVICE_UNAVAILABLE",
    });

    const status = await getAiServiceStatus(failingFastApi);
    expect(status.fallbackEnabled).toBe(false);
    expect(status.health.available).toBe(false);
  });
});
