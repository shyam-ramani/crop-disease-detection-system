import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import type { Farm } from "@prisma/client";
import request from "supertest";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env, parseEnv } from "../../src/config/env.js";
import { logger } from "../../src/config/logger.js";
import { signAdvisory } from "../../src/integrations/advisory/advisory.client.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import { signAccessToken } from "../../src/utils/token.js";

type Role = "FARMER" | "AGRONOMIST" | "ADMIN";
type Json = Record<string, unknown>;

const contracts = "../../../docs/agentic-advisory/contracts/advisory-examples.json";
const example = JSON.parse(readFileSync(new URL(contracts, import.meta.url), "utf8")) as {
  signature_check: Record<"key" | "timestamp" | "nonce" | "body" | "signature", string>;
  examples: { name: string; request: { prediction: Json }; response: Json }[];
};

const KEY = "synthetic-key-only-for-this-test-0000000";
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
const CROP_ID = "880e8400-e29b-41d4-a716-446655440003";
const PREDICTION_ID = "aa0e8400-e29b-41d4-a716-446655440005";
const PATH = `/api/v1/predictions/${PREDICTION_ID}/advisory`;
const PREDICTED_AT = "2026-12-26T09:00:00.000Z";

let farmer = 0;
let ownerId = "";
const config = env as { -readonly [K in keyof typeof env]: (typeof env)[K] };
const before = { ...env };

const V1 = {
  crop: "cotton",
  predicted_class: "bacterial_blight",
  displayable_class: "bacterial_blight",
  prediction_status: "ACCEPTED",
  confidence: 0.93,
  low_confidence: false,
  requires_expert_review: false,
  model_version: "1.0.0",
};

function answer(overrides: Json = {}): Json {
  return {
    ...example.examples[0]?.response,
    prediction_id: PREDICTION_ID,
    crop: "cotton",
    model_version: "1.0.0",
    ...overrides,
  };
}

function stored(raw: Json | null = {}, row: Json = {}): void {
  vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValue({
    id: PREDICTION_ID,
    farmerId: ownerId,
    farmId: FARM_ID,
    cropId: CROP_ID,
    status: "COMPLETED",
    inferenceSource: "FASTAPI",
    predictedDisease: "Cotton - Bacterial Blight",
    modelVersion: "2.0.0",
    predictedAt: new Date(PREDICTED_AT),
    createdAt: new Date(PREDICTED_AT),
    rawResponse: raw && { ...V1, ...raw },
    images: [],
    recommendations: [],
    ...row,
  } as never);
}

function farm(row: Partial<Farm> | null = {}): void {
  const value = row && {
    id: FARM_ID,
    ownerId,
    locationName: "Secret village",
    latitude: 21.5222,
    longitude: 70.4579,
    soilType: "Black soil",
    ...row,
  };
  vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(value as never);
}

function crop(cropName = "Cotton", farmId = FARM_ID): void {
  vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValue({ cropName, farmId } as never);
}

function aiService(...answers: (Response | Error)[]) {
  const mock = vi.spyOn(globalThis, "fetch");
  for (const a of answers) {
    if (a instanceof Error) mock.mockRejectedValueOnce(a);
    else mock.mockResolvedValueOnce(a);
  }
  return mock;
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });

function post(role: Role = "FARMER", userId = ownerId, body: Json = {}) {
  const token = signAccessToken({ id: userId, email: "x@example.invalid", role });
  return request(app).post(PATH).set("Authorization", `Bearer ${token}`).send(body);
}

describe("POST /predictions/:id/advisory", () => {
  beforeEach(() => {
    farmer += 1; // the limit counts each farmer alone
    ownerId = `550e8400-e29b-41d4-a716-${String(farmer).padStart(12, "0")}`;
    config.AGENTIC_ADVISORY_ENABLED = true;
    config.AGENTIC_ADVISORY_SHARED_KEY = KEY;
    config.AI_SERVICE_URL = "http://ai.local/";
    stored();
    farm();
    crop();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    Object.assign(config, before);
  });

  it("is off by default and then reads nothing", async () => {
    expect(before.AGENTIC_ADVISORY_ENABLED).toBe(false);
    expect(parseEnv({}).AGENTIC_ADVISORY_ENABLED).toBe(false);
    config.AGENTIC_ADVISORY_ENABLED = false;
    const ai = aiService();
    const res = await post();
    expect(res.status).toBe(404);
    expect(predictionRepository.findPredictionById).not.toHaveBeenCalled();
    expect(ai).not.toHaveBeenCalled();
  });

  it("does not start without a key of its own", () => {
    const on = { AGENTIC_ADVISORY_ENABLED: "true", AI_SERVICE_URL: "http://ai.local" };
    expect(parseEnv({ ...on, AGENTIC_ADVISORY_SHARED_KEY: KEY }).AGENTIC_ADVISORY_ENABLED).toBe(
      true,
    );
    expect(() => parseEnv(on)).toThrow(/AGENTIC_ADVISORY_SHARED_KEY/);
    for (const [name, value] of [
      ["", "short-secret-value"],
      ["AI_SERVICE_API_KEY", KEY],
      ["JWT_ACCESS_SECRET", KEY],
    ]) {
      const bad = { ...on, AGENTIC_ADVISORY_SHARED_KEY: value, ...(name ? { [name]: value } : {}) };
      expect(() => parseEnv(bad)).toThrow(/AGENTIC_ADVISORY_SHARED_KEY/);
      expect(() => parseEnv(bad)).not.toThrow(value);
    }
    expect(() => parseEnv({ ...on, AI_SERVICE_URL: "", AGENTIC_ADVISORY_SHARED_KEY: KEY })).toThrow(
      /AI_SERVICE_URL/,
    );
  });

  it("gives the signature of the contract", () => {
    const { key, timestamp, nonce, body, signature } = example.signature_check;
    expect(signAdvisory(key, timestamp, nonce, body)).toBe(signature);
  });

  it("signs the stored values and ignores everything the browser sends", async () => {
    const ai = aiService(json(answer()));
    const res = await post("FARMER", ownerId, {
      prediction: { disease: "rust", status: "ACCEPTED", confidence: 1 },
      disease: "rust",
      farm_id: "other",
      farmer_id: "other",
    });
    expect(res.status).toBe(200);
    const [url, init] = ai.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Record<string, string>;
    const text = init.body as string;
    expect(url).toBe("http://ai.local/v1/agricultural-advisories");
    expect(init.redirect).toBe("error");
    expect(headers["X-Advisory-Signature"]).toBe(
      createHmac("sha256", KEY)
        .update(`${headers["X-Advisory-Timestamp"]}.${headers["X-Advisory-Nonce"]}.${text}`)
        .digest("hex"),
    );
    expect(JSON.parse(text)).toEqual({
      prediction: {
        prediction_id: PREDICTION_ID,
        farmer_id: ownerId,
        farm_id: FARM_ID,
        predicted_at: PREDICTED_AT,
        crop: "cotton",
        disease: "bacterial_blight",
        confidence: 0.93,
        status: "ACCEPTED",
        gate_status: null,
        low_confidence: false,
        requires_expert_review: false,
        invalidated: false,
        inference_source: "FASTAPI",
        model_version: "1.0.0",
      },
      requester: { farmer_id: ownerId },
      // No village and no coordinates.
      farm_context: { farm_id: FARM_ID, farmer_id: ownerId, soil_type: "Black soil" },
      preferences: { language: "en", include_chemical_information: false },
      consent: { district_weather: false },
    });
  });

  it("takes class, confidence and version of a V2 row from the AI answer", async () => {
    stored(null, {
      rawResponse: {
        crop: "cotton",
        gate_status: "ACCEPTED",
        prediction_status: "ACCEPTED",
        displayable_class: "bacterial_blight",
        requires_expert_review: false,
        disease_prediction: {
          predicted_class: "bacterial_blight",
          confidence: 0.9,
          low_confidence: false,
        },
        model_versions: { disease: "cotton_e3a" },
      },
    });
    const ai = aiService(json(answer({ model_version: "cotton_e3a" })));
    expect((await post()).status).toBe(200);
    const sent = JSON.parse(ai.mock.calls[0]?.[1]?.body as string).prediction;
    expect(sent).toMatchObject({
      disease: "bacterial_blight",
      confidence: 0.9,
      gate_status: "ACCEPTED",
      model_version: "cotton_e3a",
    });
  });

  it("passes no step, no name and no source on, because nothing is approved", async () => {
    const draft = answer();
    expect(draft.status).toBe("DRAFT_FOR_EXPERT_REVIEW");
    expect(JSON.stringify(draft)).toMatch(/claim_id/);
    aiService(json(draft));
    const res = await post();
    expect(res.body.data.advisory).toEqual({
      status: "DRAFT_FOR_EXPERT_REVIEW",
      message:
        "There is no approved advice for this result yet. Please ask a local agriculture expert.",
      farmerReleaseApproved: false,
    });
    expect(JSON.stringify(res.body)).not.toMatch(/blight|seed|claim|synthetic-key/i);
  });

  it("refuses an unknown prediction, a wrong ID and a missing login", async () => {
    const ai = aiService();
    vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValue(null);
    expect((await post()).status).toBe(404);
    expect((await request(app).post(PATH)).status).toBe(401);
    const token = signAccessToken({ id: ownerId, email: "x@example.invalid", role: "FARMER" });
    const res = await request(app)
      .post("/api/v1/predictions/not-an-id/advisory")
      .set("Authorization", `Bearer ${token}`);
    expect(res.status).toBe(400);
    expect(ai).not.toHaveBeenCalled();
  });

  it("refuses the prediction of somebody else, also for agronomists and administrators", async () => {
    const ai = aiService();
    for (const role of ["FARMER", "AGRONOMIST", "ADMIN"] as const) {
      expect((await post(role, "660e8400-e29b-41d4-a716-446655440001")).status).toBe(403);
    }
    expect(ai).not.toHaveBeenCalled();
  });

  it("refuses the farm of somebody else", async () => {
    const ai = aiService();
    farm({ ownerId: "660e8400-e29b-41d4-a716-446655440001" });
    expect((await post()).status).toBe(403);
    expect(ai).not.toHaveBeenCalled();
  });

  for (const [status, expected] of [
    ["LOW_CONFIDENCE", "EXPERT_REVIEW_REQUIRED"],
    ["AMBIGUOUS", "EXPERT_REVIEW_REQUIRED"],
    ["REVIEW_REQUIRED", "EXPERT_REVIEW_REQUIRED"],
    ["UNKNOWN", "NOT_ELIGIBLE"],
    ["NEW", "NOT_ELIGIBLE"],
    [undefined, "NOT_ELIGIBLE"],
  ]) {
    it(`asks nobody for advice if the status is ${status}`, async () => {
      const ai = aiService();
      stored({ prediction_status: status, low_confidence: true, displayable_class: null });
      const res = await post();
      expect(res.body.data.advisory.status).toBe(expected);
      expect(res.body.data.advisory.message).toMatch(/expert/);
      expect(JSON.stringify(res.body)).not.toMatch(/blight|0\.93/i);
      expect(ai).not.toHaveBeenCalled();
    });
  }

  it("asks nobody for rows without a usable result, without a farm or with another crop", async () => {
    const ai = aiService();
    const prepare = [
      () => stored({}, { status: "FAILED" }),
      () => stored({}, { inferenceSource: "MOCK" }),
      () => stored({ model_version: null }),
      () => stored({}, { farmId: null }),
      () => crop("Groundnut"),
    ];
    for (const change of prepare) {
      stored();
      crop();
      change();
      const res = await post();
      expect(res.status).toBe(200);
      expect(res.body.data.advisory.status).toBe("NOT_ELIGIBLE");
    }
    expect(ai).not.toHaveBeenCalled();
  });

  it("leaves out missing farm data and a soil type that does not fit", async () => {
    for (const soilType of [null, "  ", "see note, call me: 12345"]) {
      farm({ soilType });
      const ai = aiService(json(answer()));
      expect((await post()).status).toBe(200);
      const sent = JSON.parse(ai.mock.lastCall?.[1]?.body as string);
      expect(sent.farm_context).toEqual({ farm_id: FARM_ID, farmer_id: ownerId });
    }
  });

  it("repeats once after 409, with a new one-time value and the same body", async () => {
    const ai = aiService(json({}, 409), json(answer()));
    expect((await post()).status).toBe(200);
    const [first, second] = ai.mock.calls.map(([, init]) => init as RequestInit);
    const nonce = (init?: RequestInit) =>
      (init?.headers as Record<string, string>)["X-Advisory-Nonce"];
    expect(nonce(first)).toMatch(/^[A-Za-z0-9_-]{16,64}$/);
    expect(nonce(second)).not.toBe(nonce(first));
    expect(second?.body).toBe(first?.body);

    ai.mockClear();
    aiService(json({}, 409), json({}, 409));
    expect((await post()).status).toBe(503);
    expect(ai).toHaveBeenCalledTimes(2);
  });

  it("gives an error and no advice if the AI service fails", async () => {
    const timeout = Object.assign(new Error("secret detail"), { name: "TimeoutError" });
    for (const [failure, status] of [
      [timeout, 504],
      [new TypeError("connect ECONNREFUSED 10.0.0.1"), 503],
      [new Response("no json"), 503],
    ] as const) {
      aiService(failure);
      const res = await post();
      expect(res.status).toBe(status);
      expect(res.body.data).toBeUndefined();
      expect(JSON.stringify(res.body)).not.toMatch(/secret|ECONN|10\.0/);
    }
  });

  it("does not repeat other refusals and passes no detail on", async () => {
    for (const [upstream, status] of [
      [401, 503],
      [403, 503],
      [422, 503],
      [429, 429],
      [500, 503],
    ]) {
      ownerId = ownerId.replace(/.$/, "f"); // another farmer, so that the own limit is not reached
      ownerId = `${ownerId.slice(0, 24)}${String(upstream).padStart(12, "0")}`;
      stored();
      farm();
      const ai = aiService(json({ detail: "farm value 210" }, upstream));
      ai.mockClear();
      const res = await post();
      expect(res.status).toBe(status);
      expect(ai).toHaveBeenCalledTimes(1);
      expect(JSON.stringify(res.body)).not.toContain("210");
    }
  });

  it("refuses an answer that does not follow the contract", async () => {
    for (const wrong of [
      { schema_version: "3.0" },
      { prediction_id: "other" },
      { crop: "groundnut" },
      { model_version: "9" },
      { farmer_release_approved: true },
    ]) {
      aiService(json(answer(wrong)));
      const res = await post();
      expect(res.status).toBe(502);
      expect(res.body.data).toBeUndefined();
    }
  });

  it("limits the calls of one farmer", async () => {
    stored({ prediction_status: "UNKNOWN" });
    const seen: number[] = [];
    for (let i = 0; i < 7; i += 1) {
      seen.push((await post()).status);
    }
    expect(seen).toEqual([200, 200, 200, 200, 200, 200, 429]);
  });

  it("writes neither the body nor the key into the log", async () => {
    const lines: unknown[] = [];
    for (const level of ["info", "warn", "error"] as const) {
      vi.spyOn(logger, level).mockImplementation((...args: unknown[]) => {
        if (String(args[1]).startsWith("Advisory")) lines.push(args);
      });
    }
    aiService(json({ detail: "x" }, 422));
    await post();
    aiService(json(answer({ crop: "groundnut" })));
    await post();
    expect(lines).toHaveLength(2);
    expect(JSON.stringify(lines)).not.toMatch(
      new RegExp(`${KEY}|blight|Black soil|Secret village|${ownerId}|21\\.52`),
    );
  });
});
