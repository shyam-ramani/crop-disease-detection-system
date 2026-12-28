import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { env } from "../../src/config/env.js";
import { FastApiAiClient } from "../../src/integrations/ai/index.js";
import {
  HELD_BACK_MESSAGE,
  isAcceptedResult,
  toPublicPrediction,
} from "../../src/integrations/ai/prediction-decision.js";
import type { PredictionWithRelations } from "../../src/repositories/prediction.repository.js";
import {
  assessDiagnosisIntelligence,
  getDiseaseKnowledgeDetail,
} from "../../src/services/agricultural-intelligence.service.js";
import * as knowledgeRepository from "../../src/repositories/disease-knowledge.repository.js";

interface DisplayCase {
  name: string;
  show: "SHOW_NAME" | "HELD_BACK" | "NO_RESULT";
  status: number;
  body?: Record<string, unknown>;
  text?: string;
}

// Written by Member 1 from the AI service itself. The scores are made up.
const { cases } = JSON.parse(
  readFileSync(
    new URL(
      "../../../docs/integration-resolution/contracts/display-rule-cases.json",
      import.meta.url,
    ),
    "utf8",
  ),
) as { cases: DisplayCase[] };

function storedRow(rawResponse: unknown): PredictionWithRelations {
  return {
    id: "p1",
    status: "COMPLETED",
    predictedDisease: "Cotton - Bacterial Blight",
    isHealthy: false,
    confidence: 0.91,
    severity: "HIGH",
    severityAssessment: { message: "Bacterial Blight" },
    farmerExplanation: { title: "Bacterial Blight", verificationStatus: "VERIFIED" },
    inferenceSource: "FASTAPI",
    images: [],
    recommendations: [{ title: "Steps", isVerified: true, source: "Website" }],
    rawResponse,
  } as unknown as PredictionWithRelations;
}

describe("held-back results", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  for (const c of cases) {
    it(`${c.name}: ${c.show}`, async () => {
      vi.spyOn(globalThis, "fetch").mockResolvedValue(
        new Response(c.text ?? JSON.stringify(c.body), { status: c.status }),
      );
      const client = new FastApiAiClient({ baseUrl: "http://ai.local", timeoutMs: 1000 });
      const crop = c.name === "answer_for_another_crop" ? "cotton" : (c.body?.crop as string);
      const call = client.predictDisease({
        imageBuffer: Buffer.from([1]),
        filename: "leaf.jpg",
        mimeType: "image/jpeg",
        cropName: crop ?? "cotton",
      });

      if (c.show === "NO_RESULT") {
        await expect(call).rejects.toThrow();
        return;
      }
      const result = await call;
      expect(result.predictedDisease !== null).toBe(c.show === "SHOW_NAME");
      expect(result.isHealthy !== null).toBe(c.show === "SHOW_NAME");

      // A row that was stored with a name before the rule existed.
      const view = toPublicPrediction(storedRow(c.body), true);
      if (c.show === "HELD_BACK") {
        expect(JSON.stringify(view)).not.toMatch(/blight|rust|leaf.spot|top_3|0\.[1-9]/i);
        expect(view.recommendations).toEqual([]);
        const raw = view.rawResponse as Record<string, unknown>;
        expect(raw.prediction_status).not.toBe("ACCEPTED");
        expect(raw.advisory_message).toBeTruthy();
      } else {
        expect(view.predictedDisease).toBe("Cotton - Bacterial Blight");
      }
    });
  }

  it("keeps the reason, so that the app can tell the states apart", () => {
    const status = (raw: unknown) =>
      (toPublicPrediction(storedRow(raw), true).rawResponse as Record<string, unknown>)
        .prediction_status;
    for (const known of ["LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED", "UNKNOWN"]) {
      expect(status({ prediction_status: known })).toBe(known);
    }
    // No status, an unknown one, and an "ACCEPTED" that contradicts itself: held back without a made-up reason.
    for (const raw of [{}, { prediction_status: "NEW" }, { prediction_status: "ACCEPTED" }]) {
      expect(status(raw)).toBeNull();
    }
  });

  it("shows no result of a row that is not completed", () => {
    const accepted = cases.find((c) => c.name === "accepted")?.body;
    for (const status of ["PENDING", "FAILED"] as const) {
      for (const inferenceSource of ["FASTAPI", "MOCK"] as const) {
        const row = { ...storedRow(accepted), status, inferenceSource };
        const view = toPublicPrediction(row, true);
        expect(JSON.stringify(view)).not.toMatch(/blight|0\.[1-9]/i);
        expect(view.status).toBe(status);
        expect(view.recommendations).toEqual([]);
      }
    }
  });

  it("holds back what is not an object", () => {
    for (const raw of [null, undefined, "ACCEPTED", [], {}]) {
      expect(isAcceptedResult(raw)).toBe(false);
    }
    const unknownField = { prediction_status: "UNKNOWN", new_field: "Bacterial Blight" };
    expect(JSON.stringify(toPublicPrediction(storedRow(unknownField), true))).not.toMatch(
      /blight/i,
    );
    const raw = toPublicPrediction(storedRow(null), true).rawResponse as Record<string, unknown>;
    expect(raw.advisory_message).toBe(HELD_BACK_MESSAGE);
  });
});

describe("advice that no expert has approved", () => {
  const original = env.ENABLE_BACKEND_DISEASE_ADVICE;

  afterEach(() => {
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = original;
    vi.restoreAllMocks();
  });

  it("is off: no lookup, nothing verified, also not in rows stored earlier", async () => {
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = false;
    const findByCropAndKey = vi.fn();
    const result = await assessDiagnosisIntelligence(
      { crop: "cotton", predictedDisease: "Bacterial Blight", isHealthy: false, confidence: 0.99 },
      { findByCropAndKey },
    );
    expect(findByCropAndKey).not.toHaveBeenCalled();
    expect(result.verificationStatus).toBe("UNAVAILABLE");
    expect(result.recommendations.every((rec) => !rec.isVerified)).toBe(true);

    vi.spyOn(knowledgeRepository, "findDiseaseKnowledgeByCropAndKey").mockResolvedValue({
      crop: "cotton",
      diseaseName: "Bacterial Blight",
      isVerified: true,
      verifiedBy: "Website",
      sources: [{ title: "Website" }],
      recommendations: [],
      regionalGuidance: [],
    } as never);
    const detail = await getDiseaseKnowledgeDetail("cotton", "bacterial_blight");
    expect(detail.verificationStatus).toBe("UNAVAILABLE");
    expect(detail.knowledge.isVerified).toBe(false);
    expect(detail.knowledge.verifiedBy).toBeNull();

    const accepted = cases.find((c) => c.name === "accepted")?.body;
    const view = toPublicPrediction(storedRow(accepted), false);
    expect(view.predictedDisease).toBe("Cotton - Bacterial Blight");
    expect(view.recommendations).toEqual([]);
    expect(view.farmerExplanation).toBeNull();
  });
});
