import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { DISEASE_KNOWLEDGE_SEED, type DiseaseKnowledgeSeed } from "../../prisma/knowledge-seed.js";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import type { DiseaseKnowledgeWithRelations } from "../../src/repositories/disease-knowledge.repository.js";
import * as diseaseKnowledgeRepository from "../../src/repositories/disease-knowledge.repository.js";
import { UNAVAILABLE_RECOMMENDATION_MESSAGE } from "../../src/services/recommendation-engine.service.js";
import { INSUFFICIENT_SEVERITY_MESSAGE } from "../../src/services/severity-assessment.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_ID = "550e8400-e29b-41d4-a716-446655440000";

function makeToken(id = FARMER_ID) {
  return signAccessToken({ id, email: "farmer@example.com", role: "FARMER" });
}

function buildKnowledgeFixture(
  crop: "cotton" | "groundnut",
  diseaseKey: string,
): DiseaseKnowledgeWithRelations {
  const seed: DiseaseKnowledgeSeed | undefined = DISEASE_KNOWLEDGE_SEED.find(
    (entry) => entry.crop === crop && entry.diseaseKey === diseaseKey,
  );
  if (!seed) {
    throw new Error(`Missing seed fixture: ${crop}/${diseaseKey}`);
  }
  const now = new Date("2026-12-22T00:00:00.000Z");
  const id = `kb-${seed.crop}-${seed.diseaseKey}`;

  return {
    id,
    crop: seed.crop,
    diseaseKey: seed.diseaseKey,
    diseaseName: seed.diseaseName,
    scientificName: seed.scientificName,
    causalAgentType: seed.causalAgentType,
    summary: seed.summary,
    symptoms: seed.symptoms,
    affectedPlantParts: seed.affectedPlantParts,
    causes: seed.causes,
    favorableConditions: seed.favorableConditions,
    preventionMethods: seed.preventionMethods,
    inspectionGuidance: seed.inspectionGuidance,
    treatmentLimitations: seed.treatmentLimitations,
    isVerified: seed.isVerified,
    verifiedBy: seed.verifiedBy,
    lastVerifiedAt: seed.lastVerifiedAt,
    createdAt: now,
    updatedAt: now,
    sources: seed.sources.map((src, idx) => ({
      id: `src-${idx}`,
      diseaseKnowledgeId: id,
      title: src.title,
      organization: src.organization,
      url: src.url,
      publishedYear: src.publishedYear ?? null,
      notes: src.notes ?? null,
      createdAt: now,
    })),
    recommendations: seed.recommendations.map((rec, idx) => ({
      id: `rec-${idx}`,
      diseaseKnowledgeId: id,
      title: rec.title,
      category: rec.category,
      priority: rec.priority,
      explanation: rec.explanation,
      actionSteps: rec.actionSteps,
      safetyPrecautions: rec.safetyPrecautions,
      limitations: rec.limitations ?? null,
      sourceTitle: rec.sourceTitle,
      sourceUrl: rec.sourceUrl,
      isVerified: rec.isVerified,
      lastVerifiedAt: rec.isVerified ? now : null,
      createdAt: now,
      updatedAt: now,
    })),
    regionalGuidance: seed.regionalGuidance.map((reg, idx) => ({
      id: `reg-${idx}`,
      diseaseKnowledgeId: id,
      region: reg.region,
      season: reg.season ?? null,
      guidanceNotes: reg.guidanceNotes,
      regulatoryNote: reg.regulatoryNote ?? null,
      sourceTitle: reg.sourceTitle,
      sourceUrl: reg.sourceUrl,
      isVerified: reg.isVerified,
      createdAt: now,
      updatedAt: now,
    })),
  };
}

describe("Agricultural Intelligence API integration (/api/v1/intelligence)", () => {
  it("requires JWT authentication across all intelligence endpoints", async () => {
    expect((await request(app).get("/api/v1/intelligence/diseases")).status).toBe(401);
    expect(
      (await request(app).get("/api/v1/intelligence/diseases/cotton/bacterial_blight")).status,
    ).toBe(401);
    expect(
      (
        await request(app).post("/api/v1/intelligence/assess").send({
          crop: "cotton",
          predictedDisease: "Cotton - Bacterial Blight",
          isHealthy: false,
          confidence: 0.9,
        })
      ).status,
    ).toBe(401);
  });

  it("GET /api/v1/intelligence/diseases lists paginated filtered disease knowledge", async () => {
    const blight = buildKnowledgeFixture("cotton", "bacterial_blight");
    const listSpy = vi
      .spyOn(diseaseKnowledgeRepository, "listDiseaseKnowledge")
      .mockResolvedValueOnce({ items: [blight], total: 1 });

    const res = await request(app)
      .get("/api/v1/intelligence/diseases?crop=cotton&verifiedOnly=true&causalAgentType=BACTERIAL")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
    expect(res.body.data).toHaveLength(1);
    expect(res.body.data[0].diseaseKey).toBe("bacterial_blight");
    expect(res.body.meta.total).toBe(1);
    expect(listSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        crop: "cotton",
        verifiedOnly: true,
        causalAgentType: "BACTERIAL",
      }),
    );
  });

  it("GET /api/v1/intelligence/diseases/:crop/:diseaseKey returns verified entry or 404", async () => {
    const prev = env.ENABLE_BACKEND_DISEASE_ADVICE;
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = true;
    try {
      const blight = buildKnowledgeFixture("cotton", "bacterial_blight");
      vi.spyOn(diseaseKnowledgeRepository, "findDiseaseKnowledgeByCropAndKey")
        .mockResolvedValueOnce(blight)
        .mockResolvedValueOnce(null);

      const found = await request(app)
        .get("/api/v1/intelligence/diseases/cotton/bacterial_blight?region=India")
        .set("Authorization", `Bearer ${makeToken()}`);

      expect(found.status).toBe(200);
      expect(found.body.data.knowledge.scientificName).toBe("Xanthomonas citri pv. malvacearum");
      expect(found.body.data.verificationStatus).toBe("VERIFIED");
      expect(found.body.data.recommendations[0].regionalContext).toContain("India:");

      const missing = await request(app)
        .get("/api/v1/intelligence/diseases/banana/panama_wilt")
        .set("Authorization", `Bearer ${makeToken()}`);

      expect(missing.status).toBe(404);
      expect(missing.body.error.code).toBe("NOT_FOUND");
    } finally {
      (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = prev;
    }
  });

  it("POST /api/v1/intelligence/assess separates confidence from severity and handles unknown & invalid payloads", async () => {
    const prev = env.ENABLE_BACKEND_DISEASE_ADVICE;
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = true;
    try {
      const blight = buildKnowledgeFixture("cotton", "bacterial_blight");
      vi.spyOn(diseaseKnowledgeRepository, "findDiseaseKnowledgeByCropAndKey")
        .mockResolvedValueOnce(blight)
        .mockResolvedValueOnce(blight)
        .mockResolvedValueOnce(null);

      // 1. Photo-only high-confidence prediction must return UNDETERMINED severity
      const photoOnlyRes = await request(app)
        .post("/api/v1/intelligence/assess")
        .set("Authorization", `Bearer ${makeToken()}`)
        .send({
          crop: "cotton",
          predictedDisease: "Cotton - Bacterial Blight",
          isHealthy: false,
          confidence: 0.99,
        });

      expect(photoOnlyRes.status).toBe(200);
      expect(photoOnlyRes.body.data.severityAssessment.status).toBe("UNDETERMINED");
      expect(photoOnlyRes.body.data.severityAssessment.severity).toBeNull();
      expect(photoOnlyRes.body.data.severityAssessment.message).toBe(INSUFFICIENT_SEVERITY_MESSAGE);
      expect(photoOnlyRes.body.data.verificationStatus).toBe("VERIFIED");
      expect(photoOnlyRes.body.data.farmerExplanation.whatItIs).toContain("Xanthomonas");

      // 2. With structured field evidence, severity is assessed independently of confidence
      const withEvidenceRes = await request(app)
        .post("/api/v1/intelligence/assess")
        .set("Authorization", `Bearer ${makeToken()}`)
        .send({
          crop: "cotton",
          predictedDisease: "Cotton - Bacterial Blight",
          isHealthy: false,
          confidence: 0.78,
          fieldEvidence: {
            estimatedAffectedLeafPercent: 45,
            fieldSpread: "PATCHY_AREA",
            symptomProgression: "MODERATE",
          },
        });

      expect(withEvidenceRes.status).toBe(200);
      expect(withEvidenceRes.body.data.severityAssessment.status).toBe("ASSESSED");
      expect(withEvidenceRes.body.data.severityAssessment.severity).toBe("HIGH");

      // 3. Unknown disease triggers explicit unavailable recommendation fallback
      const unknownRes = await request(app)
        .post("/api/v1/intelligence/assess")
        .set("Authorization", `Bearer ${makeToken()}`)
        .send({
          crop: "cotton",
          predictedDisease: "Unverified Syndrome",
          isHealthy: false,
          confidence: 0.85,
        });

      expect(unknownRes.status).toBe(200);
      expect(unknownRes.body.data.verificationStatus).toBe("UNAVAILABLE");
      expect(unknownRes.body.data.recommendations[0].description).toBe(
        UNAVAILABLE_RECOMMENDATION_MESSAGE,
      );

      // 4. Invalid request rejected with 400
      const badRes = await request(app)
        .post("/api/v1/intelligence/assess")
        .set("Authorization", `Bearer ${makeToken()}`)
        .send({
          crop: "cotton",
          predictedDisease: "Cotton - Bacterial Blight",
          isHealthy: false,
          confidence: 1.5,
        });
      expect(badRes.status).toBe(400);
      expect(badRes.body.error.code).toBe("VALIDATION_ERROR");
    } finally {
      (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = prev;
    }
  });
});
