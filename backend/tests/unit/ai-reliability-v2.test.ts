import { afterEach, describe, expect, it, vi } from "vitest";
import { env } from "../../src/config/env.js";
import { AppError } from "../../src/errors/AppError.js";
import {
  FastApiAiClient,
  fastApiV2ResponseSchema,
  type AiInferenceInput,
} from "../../src/integrations/ai/index.js";
import { runDiseaseInference } from "../../src/services/ai.service.js";

const BASE_INPUT: AiInferenceInput = {
  imageBuffer: Buffer.from([0xff, 0xd8, 0xff, 0xe0]),
  filename: "leaf.jpg",
  mimeType: "image/jpeg",
  cropName: "cotton",
};

function makeAcceptedV2(crop: "cotton" | "groundnut", cls: string, conf = 0.94) {
  return {
    success: true,
    crop,
    gate_status: "ACCEPTED",
    prediction_status: "ACCEPTED",
    displayable_class: cls,
    detected_crop: `${crop}_leaf`,
    gate_confidence: 0.99,
    gate_margin: 0.98,
    rejection_reason: null,
    quality_flags: {
      laplacian_var: 140.0,
      mean_luma: 115.0,
      blur_min: 76.0,
      luma_min: 35.0,
      luma_max: 225.0,
      passed: true,
    },
    disease_prediction: {
      predicted_class: cls,
      confidence: conf,
      low_confidence: conf < 0.7,
      top_3: [{ class: cls, confidence: conf }],
    },
    ood_metrics: {
      energy_t: -3.9,
      mahalanobis: 2400.0,
      combined_score: -0.4,
      threshold: 1.65,
      rejected: false,
    },
    model_versions: {
      quality_gate: "e5b1_v1",
      crop_gate: "e5b2_weighted_calibrated_v2",
      disease: crop === "cotton" ? "cotton_e3a" : "groundnut_e4",
      ood: "e5a_combined_w050",
    },
    requires_expert_review: conf < 0.7,
    inference_time_ms: 24.5,
  };
}

function makeRejectedV2(
  gateStatus:
    | "REJECTED_QUALITY"
    | "REJECTED_LOW_GATE_MARGIN"
    | "REJECTED_NON_PLANT"
    | "REJECTED_UNSUPPORTED_CROP"
    | "REJECTED_OOD"
    | "INTERNAL_ERROR",
  reason = "Rejected by gate.",
) {
  return {
    success: false,
    crop: "cotton",
    gate_status: gateStatus,
    detected_crop: gateStatus === "REJECTED_NON_PLANT" ? "non_plant" : "other_crop_leaf",
    gate_confidence: 0.91,
    gate_margin: 0.82,
    rejection_reason: reason,
    quality_flags: null,
    disease_prediction: null,
    ood_metrics: null,
    model_versions: { quality_gate: "e5b1_v1", crop_gate: "e5b2_weighted_calibrated_v2" },
    requires_expert_review:
      gateStatus === "REJECTED_OOD" || gateStatus === "REJECTED_LOW_GATE_MARGIN",
    inference_time_ms: 11.2,
  };
}

describe("Backend AI Reliability V2 Integration (E5-B7.2)", () => {
  const origFlag = env.ENABLE_AI_RELIABILITY_V2;

  afterEach(() => {
    (env as { ENABLE_AI_RELIABILITY_V2: boolean }).ENABLE_AI_RELIABILITY_V2 = origFlag;
    vi.restoreAllMocks();
  });

  it("1. defaults ENABLE_AI_RELIABILITY_V2 to false and preserves v1 routing", async () => {
    expect(origFlag).toBe(false);
    const mockClient = {
      source: "FASTAPI" as const,
      predictDisease: vi.fn().mockResolvedValue({
        predictedDisease: "Cotton - Healthy",
        isHealthy: true,
        confidence: 0.95,
        severity: "NONE" as const,
        modelName: "cotton_efficientnet_b0",
        modelVersion: "1.0.0",
        inferenceSource: "FASTAPI" as const,
        processingTimeMs: 15,
        recommendations: [],
        rawResponse: {},
      }),
      predictDiseaseV2: vi.fn(),
      checkHealth: vi.fn(),
    };

    const res = await runDiseaseInference(BASE_INPUT, mockClient);
    expect(res.modelVersion).toBe("1.0.0");
    expect(mockClient.predictDisease).toHaveBeenCalledTimes(1);
    expect(mockClient.predictDiseaseV2).not.toHaveBeenCalled();
  });

  it("2. routes to predictDiseaseV2 when ENABLE_AI_RELIABILITY_V2 is true", async () => {
    (env as { ENABLE_AI_RELIABILITY_V2: boolean }).ENABLE_AI_RELIABILITY_V2 = true;
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(JSON.stringify(makeAcceptedV2("cotton", "bacterial_blight")), { status: 200 }),
      );

    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });
    const res = await runDiseaseInference(BASE_INPUT, client);

    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/v2/predict/cotton",
      expect.objectContaining({ method: "POST" }),
    );
    expect(res.predictedDisease).toBe("Cotton - Bacterial Blight");
    expect(res.gateStatus).toBe("ACCEPTED");
    expect(res.modelVersion).toBe("cotton_e3a");
  });

  it("3. handles ACCEPTED Groundnut prediction via /v2/predict/groundnut", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(JSON.stringify(makeAcceptedV2("groundnut", "healthy")), { status: 200 }),
      );

    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });
    const res = await client.predictDiseaseV2({ ...BASE_INPUT, cropName: "groundnut" });

    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/v2/predict/groundnut",
      expect.any(Object),
    );
    expect(res.predictedDisease).toBe("Groundnut - Healthy");
    expect(res.isHealthy).toBe(true);
  });

  it("4. rejects every deterministic REJECTED_* status with 422 and ZERO retries", async () => {
    const statuses = [
      "REJECTED_QUALITY",
      "REJECTED_LOW_GATE_MARGIN",
      "REJECTED_NON_PLANT",
      "REJECTED_UNSUPPORTED_CROP",
      "REJECTED_OOD",
    ] as const;

    for (const st of statuses) {
      const fetchSpy = vi
        .spyOn(globalThis, "fetch")
        .mockResolvedValue(
          new Response(JSON.stringify(makeRejectedV2(st, `Reason: ${st}`)), { status: 200 }),
        );

      const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });
      await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({
        statusCode: 422,
        message: `Reason: ${st}`,
      });
      expect(fetchSpy).toHaveBeenCalledTimes(1);
      vi.restoreAllMocks();
    }
  });

  it("5. rejects contradictory Zod payloads (ACCEPTED with null disease OR REJECTED with fabricated disease)", async () => {
    const badAccepted = { ...makeAcceptedV2("cotton", "healthy"), disease_prediction: null };
    const badRejected = {
      ...makeRejectedV2("REJECTED_NON_PLANT"),
      disease_prediction: {
        predicted_class: "healthy",
        confidence: 0.99,
        low_confidence: false,
        top_3: [],
      },
    };

    expect(fastApiV2ResponseSchema.safeParse(badAccepted).success).toBe(false);
    expect(fastApiV2ResponseSchema.safeParse(badRejected).success).toBe(false);

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(badRejected), { status: 200 }));

    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 502 });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  it("6. maps INTERNAL_ERROR and malformed JSON to 502 without retries", async () => {
    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });

    const spy1 = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(JSON.stringify(makeRejectedV2("INTERNAL_ERROR")), { status: 200 }),
      );
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 502 });
    expect(spy1).toHaveBeenCalledTimes(1);

    vi.restoreAllMocks();
    const spy2 = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response("not-json", { status: 200 }));
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 502 });
    expect(spy2).toHaveBeenCalledTimes(1);
  });

  it("7. maps 400, 413, 415, 503, and timeout errors safely without retries", async () => {
    const client = new FastApiAiClient({ baseUrl: "http://127.0.0.1:8000", timeoutMs: 5000 });

    for (const [httpCode, expectedAppCode] of [
      [400, 400],
      [413, 413],
      [415, 415],
      [503, 503],
    ]) {
      const spy = vi
        .spyOn(globalThis, "fetch")
        .mockResolvedValue(new Response("{}", { status: httpCode }));
      await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({
        statusCode: expectedAppCode,
      });
      expect(spy).toHaveBeenCalledTimes(1);
      vi.restoreAllMocks();
    }

    const timeoutErr = Object.assign(new Error("timed out"), { name: "TimeoutError" });
    vi.spyOn(globalThis, "fetch").mockRejectedValue(timeoutErr);
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 504 });
  });

  it("8. opens circuit breaker after threshold consecutive service failures", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("ECONNREFUSED"));
    const client = new FastApiAiClient({
      baseUrl: "http://127.0.0.1:8000",
      timeoutMs: 5000,
      circuitBreakerThreshold: 2,
      circuitResetMs: 30_000,
    });

    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toBeInstanceOf(AppError);
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toBeInstanceOf(AppError);
    expect(fetchSpy).toHaveBeenCalledTimes(2);

    // 3rd call short-circuits immediately without hitting fetch
    await expect(client.predictDiseaseV2(BASE_INPUT)).rejects.toMatchObject({ statusCode: 503 });
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });
});
