import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { env } from "../../src/config/env.js";
import { logger } from "../../src/config/logger.js";
import {
  createAiClient,
  FastApiAiClient,
  resetAiClientCache,
  type AiInferenceInput,
} from "../../src/integrations/ai/index.js";
import { extractLowConfidenceFlag, runDiseaseInference } from "../../src/services/ai.service.js";

const BASE_INPUT: AiInferenceInput = {
  imageBuffer: Buffer.from([0xff, 0xd8, 0xff, 0xe0]),
  filename: "leaf.jpg",
  mimeType: "image/jpeg",
  cropName: "cotton",
};

function makeAcceptedV2(conf: number, lowConf: boolean) {
  return {
    success: true,
    crop: "cotton",
    gate_status: "ACCEPTED",
    prediction_status: "ACCEPTED",
    displayable_class: "bacterial_blight",
    detected_crop: "cotton_leaf",
    gate_confidence: 0.99,
    gate_margin: 0.98,
    rejection_reason: null,
    quality_flags: null,
    disease_prediction: {
      predicted_class: "bacterial_blight",
      confidence: conf,
      low_confidence: lowConf,
      top_3: [{ class: "bacterial_blight", confidence: conf }],
    },
    ood_metrics: null,
    model_versions: { disease: "cotton_e3a" },
    requires_expert_review: lowConf,
    inference_time_ms: 21.0,
  };
}

describe("E5-B7.4 Targeted Backend V2 Fixes", () => {
  const origProvider = env.AI_PROVIDER;
  const origUrl = env.AI_SERVICE_URL;
  const origFlag = env.ENABLE_AI_RELIABILITY_V2;
  const origThresh = env.AI_CIRCUIT_BREAKER_THRESHOLD;

  beforeEach(() => {
    resetAiClientCache();
  });

  afterEach(() => {
    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = origProvider;
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = origUrl;
    (env as { ENABLE_AI_RELIABILITY_V2: boolean }).ENABLE_AI_RELIABILITY_V2 = origFlag;
    (env as { AI_CIRCUIT_BREAKER_THRESHOLD: number }).AI_CIRCUIT_BREAKER_THRESHOLD = origThresh;
    resetAiClientCache();
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("Finding 1: createAiClient() returns a shared process-level FastApiAiClient and accumulates failures across requests", async () => {
    (env as { AI_PROVIDER: "mock" | "fastapi" }).AI_PROVIDER = "fastapi";
    (env as { AI_SERVICE_URL?: string }).AI_SERVICE_URL = "http://127.0.0.1:8000";
    (env as { ENABLE_AI_RELIABILITY_V2: boolean }).ENABLE_AI_RELIABILITY_V2 = true;
    (env as { AI_CIRCUIT_BREAKER_THRESHOLD: number }).AI_CIRCUIT_BREAKER_THRESHOLD = 2;

    const c1 = createAiClient();
    const c2 = createAiClient();
    expect(c1).toBe(c2);

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response("{}", { status: 503 }));

    await expect(runDiseaseInference(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    await expect(runDiseaseInference(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    expect(fetchSpy).toHaveBeenCalledTimes(2);

    // 3rd independent service invocation sees open circuit without calling fetch
    await expect(runDiseaseInference(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });

  it("Finding 1: deterministic 422 rejections do not trip breaker, while recovery resets failure count", async () => {
    vi.useFakeTimers();
    const client = new FastApiAiClient({
      baseUrl: "http://127.0.0.1:8000",
      timeoutMs: 5000,
      circuitBreakerThreshold: 2,
      circuitResetMs: 10_000,
    });

    // Deterministic 422 (HTTP 200 REJECTED_NON_PLANT) never accumulates failures
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      Promise.resolve(
        new Response(
          JSON.stringify({
            success: false,
            crop: "cotton",
            gate_status: "REJECTED_NON_PLANT",
            rejection_reason: "Non-plant",
            disease_prediction: null,
            model_versions: {},
            requires_expert_review: false,
            inference_time_ms: 8.0,
          }),
          { status: 200 },
        ),
      ),
    );
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 422 });
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 422 });
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 422 });

    // Now simulate 2 transient 503s -> opens circuit
    vi.restoreAllMocks();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 503 }));
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });

    // Advance past circuitResetMs and recover with ACCEPTED
    vi.advanceTimersByTime(10_001);
    vi.restoreAllMocks();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(makeAcceptedV2(0.92, false)), { status: 200 }),
    );
    const recovered = await client.predictDiseaseV2(BASE_INPUT);
    expect(recovered.gateStatus).toBe("ACCEPTED");
  });

  it("Finding 2: V2 accepted predictions return severity=null regardless of confidence while V1 preserves inferSeverity", async () => {
    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });

    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify(makeAcceptedV2(0.96, false)), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify(makeAcceptedV2(0.55, true)), { status: 200 }),
      );

    const highConfRes = await client.predictDiseaseV2(BASE_INPUT);
    const lowConfRes = await client.predictDiseaseV2(BASE_INPUT);
    expect(highConfRes.severity).toBeNull();
    expect(lowConfRes.severity).toBeNull();

    // V1 remains unchanged
    vi.restoreAllMocks();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          success: true,
          crop: "cotton",
          predicted_class: "bacterial_blight",
          prediction_status: "ACCEPTED",
          displayable_class: "bacterial_blight",
          confidence: 0.95,
          low_confidence: false,
          model_name: "cotton_efficientnet_b0",
          inference_time_ms: 15,
        }),
        { status: 200 },
      ),
    );
    const v1Res = await client.predictDisease(BASE_INPUT);
    expect(v1Res.severity).toBe("HIGH");
  });

  it("Finding 3: extractLowConfidenceFlag & runDiseaseInference log accurately for V1, V2 low/normal confidence, and missing fields", async () => {
    expect(extractLowConfidenceFlag({ low_confidence: true })).toBe(true);
    expect(extractLowConfidenceFlag({ disease_prediction: { low_confidence: true } })).toBe(true);
    expect(extractLowConfidenceFlag({ disease_prediction: { low_confidence: false } })).toBe(false);
    expect(extractLowConfidenceFlag({ disease_prediction: null })).toBe(false);
    expect(extractLowConfidenceFlag(undefined)).toBe(false);

    (env as { ENABLE_AI_RELIABILITY_V2: boolean }).ENABLE_AI_RELIABILITY_V2 = true;
    const logSpy = vi.spyOn(logger, "info").mockImplementation(() => logger);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(makeAcceptedV2(0.61, true)), { status: 200 }),
    );
    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });
    await runDiseaseInference(BASE_INPUT, client);

    expect(logSpy).toHaveBeenCalledWith(
      expect.objectContaining({ lowConfidence: true }),
      "AI disease inference completed",
    );
  });
});
