import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DISEASE_KNOWLEDGE_SEED, type DiseaseKnowledgeSeed } from "../../prisma/knowledge-seed.js";
import { env } from "../../src/config/env.js";
import type { DiseaseKnowledgeWithRelations } from "../../src/repositories/disease-knowledge.repository.js";
import {
  assessDiagnosisIntelligence,
  extractCropAndDiseaseKey,
} from "../../src/services/agricultural-intelligence.service.js";
import { UNAVAILABLE_RECOMMENDATION_MESSAGE } from "../../src/services/recommendation-engine.service.js";
import {
  assessDiseaseSeverity,
  INSUFFICIENT_SEVERITY_MESSAGE,
} from "../../src/services/severity-assessment.service.js";

function toKnowledgeWithRelations(seed: DiseaseKnowledgeSeed): DiseaseKnowledgeWithRelations {
  const now = new Date("2026-12-22T00:00:00.000Z");
  const knowledgeId = `kb-${seed.crop}-${seed.diseaseKey}`;

  return {
    id: knowledgeId,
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
      diseaseKnowledgeId: knowledgeId,
      title: src.title,
      organization: src.organization,
      url: src.url,
      publishedYear: src.publishedYear ?? null,
      notes: src.notes ?? null,
      createdAt: now,
    })),
    recommendations: seed.recommendations.map((rec, idx) => ({
      id: `rec-${idx}`,
      diseaseKnowledgeId: knowledgeId,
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
      diseaseKnowledgeId: knowledgeId,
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

function getSeedEntry(
  crop: "cotton" | "groundnut",
  diseaseKey: string,
): DiseaseKnowledgeWithRelations {
  const match = DISEASE_KNOWLEDGE_SEED.find((e) => e.crop === crop && e.diseaseKey === diseaseKey);
  if (!match) {
    throw new Error(`Missing seed fixture for ${crop}/${diseaseKey}`);
  }
  return toKnowledgeWithRelations(match);
}

describe("Agricultural Intelligence Services (Phase 2.4)", () => {
  const originalAdviceFlag = env.ENABLE_BACKEND_DISEASE_ADVICE;

  beforeEach(() => {
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = true;
  });

  afterEach(() => {
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE =
      originalAdviceFlag;
  });
  it("extracts normalized crop & disease keys from raw FastAPI or display strings", () => {
    expect(
      extractCropAndDiseaseKey({
        crop: "Cotton",
        predictedDisease: "Cotton - Bacterial Blight",
        isHealthy: false,
        rawResponse: { crop: "cotton", predicted_class: "bacterial_blight" },
      }),
    ).toEqual({ crop: "cotton", diseaseKey: "bacterial_blight" });

    expect(
      extractCropAndDiseaseKey({
        crop: null,
        predictedDisease: "Groundnut - Early Leaf Spot",
        isHealthy: false,
      }),
    ).toEqual({ crop: "groundnut", diseaseKey: "early_leaf_spot" });
  });

  it("handles known disease with verified knowledge and regional guidance", async () => {
    const cottonBlight = getSeedEntry("cotton", "bacterial_blight");
    const findSpy = vi.fn().mockResolvedValueOnce(cottonBlight);

    const result = await assessDiagnosisIntelligence(
      {
        crop: "cotton",
        predictedDisease: "Cotton - Bacterial Blight",
        isHealthy: false,
        confidence: 0.96,
        region: "Maharashtra, India",
        rawResponse: { crop: "cotton", predicted_class: "bacterial_blight" },
      },
      { findByCropAndKey: findSpy },
    );

    expect(findSpy).toHaveBeenCalledWith("cotton", "bacterial_blight");
    expect(result.verificationStatus).toBe("VERIFIED");
    expect(result.knowledge?.scientificName).toBe("Xanthomonas citri pv. malvacearum");
    expect(result.recommendations.length).toBeGreaterThan(0);
    expect(result.recommendations[0]).toMatchObject({
      isVerified: true,
      verificationStatus: "VERIFIED",
      applicableCrop: "cotton",
      sourceReference: expect.stringContaining("TNAU"),
      regionalContext: expect.stringContaining("India:"),
    });
    expect(result.recommendations[0]?.actionSteps.length).toBeGreaterThan(0);
    expect(result.recommendations[0]?.safetyPrecautions.length).toBeGreaterThan(0);
  });

  it("returns verified-unavailable fallback for unknown disease and invalid crop/disease combinations", async () => {
    const findSpy = vi.fn().mockResolvedValue(null);

    const unknownResult = await assessDiagnosisIntelligence(
      {
        crop: "cotton",
        predictedDisease: "Unknown Exotic Wilt",
        isHealthy: false,
        confidence: 0.85,
      },
      { findByCropAndKey: findSpy },
    );

    expect(unknownResult.verificationStatus).toBe("UNAVAILABLE");
    expect(unknownResult.recommendations).toHaveLength(1);
    expect(unknownResult.recommendations[0]?.isVerified).toBe(false);
    expect(unknownResult.recommendations[0]?.description).toBe(UNAVAILABLE_RECOMMENDATION_MESSAGE);

    const invalidCombo = await assessDiagnosisIntelligence(
      {
        crop: "banana",
        predictedDisease: "Banana - Panama Wilt",
        isHealthy: false,
        confidence: 0.91,
      },
      { findByCropAndKey: findSpy },
    );

    expect(invalidCombo.verificationStatus).toBe("UNAVAILABLE");
    expect(invalidCombo.recommendations[0]?.description).toBe(UNAVAILABLE_RECOMMENDATION_MESSAGE);
    expect(invalidCombo.farmerExplanation.doNotDoWithoutExpert.length).toBeGreaterThan(0);
  });

  it("rejects knowledge entries missing trusted sources", async () => {
    const unsourcedEntry = getSeedEntry("cotton", "bacterial_blight");
    unsourcedEntry.sources = [];

    const result = await assessDiagnosisIntelligence(
      {
        crop: "cotton",
        predictedDisease: "Cotton - Bacterial Blight",
        isHealthy: false,
        confidence: 0.94,
        rawResponse: { crop: "cotton", predicted_class: "bacterial_blight" },
      },
      { findByCropAndKey: vi.fn().mockResolvedValueOnce(unsourcedEntry) },
    );

    expect(result.verificationStatus).toBe("UNAVAILABLE");
    expect(result.recommendations[0]?.isVerified).toBe(false);
    expect(result.recommendations[0]?.description).toBe(UNAVAILABLE_RECOMMENDATION_MESSAGE);
  });

  it("flags unverified/mixed visual classes as unavailable for autonomous treatment", async () => {
    const leafReddening = getSeedEntry("cotton", "leaf_reddening");

    const result = await assessDiagnosisIntelligence(
      {
        crop: "cotton",
        predictedDisease: "Cotton - Leaf Reddening",
        isHealthy: false,
        confidence: 0.89,
        rawResponse: { crop: "cotton", predicted_class: "leaf_reddening" },
      },
      { findByCropAndKey: vi.fn().mockResolvedValueOnce(leafReddening) },
    );

    expect(result.knowledge?.causalAgentType).toBe("MIXED");
    expect(result.verificationStatus).toBe("UNAVAILABLE");
    expect(result.recommendations[0]?.isVerified).toBe(false);
    expect(result.recommendations[0]?.description).toBe(UNAVAILABLE_RECOMMENDATION_MESSAGE);
  });

  it("never calculates disease severity from model confidence and reports insufficient evidence honestly", async () => {
    const cottonBlight = getSeedEntry("cotton", "bacterial_blight");

    // 99% confidence photo-only must remain UNDETERMINED!
    const photoOnly = await assessDiagnosisIntelligence(
      {
        crop: "cotton",
        predictedDisease: "Cotton - Bacterial Blight",
        isHealthy: false,
        confidence: 0.99,
        rawResponse: { crop: "cotton", predicted_class: "bacterial_blight" },
      },
      { findByCropAndKey: vi.fn().mockResolvedValueOnce(cottonBlight) },
    );

    expect(photoOnly.severityAssessment.status).toBe("UNDETERMINED");
    expect(photoOnly.severityAssessment.severity).toBeNull();
    expect(photoOnly.severityAssessment.canDetermineFieldSeverity).toBe(false);
    expect(photoOnly.severityAssessment.message).toBe(INSUFFICIENT_SEVERITY_MESSAGE);

    // Low confidence overrides even field evidence
    const lowConfAssessment = assessDiseaseSeverity({
      isHealthy: false,
      lowConfidence: true,
      fieldEvidence: {
        estimatedAffectedLeafPercent: 70,
        fieldSpread: "WIDESPREAD",
        symptomProgression: "ADVANCED",
      },
    });
    expect(lowConfAssessment.status).toBe("UNDETERMINED");
    expect(lowConfAssessment.severity).toBeNull();
    expect(lowConfAssessment.message).toBe(INSUFFICIENT_SEVERITY_MESSAGE);

    // Conflicting healthy classification vs systemic symptoms fails safe
    const conflictingHealthy = assessDiseaseSeverity({
      isHealthy: true,
      fieldEvidence: { systemicSymptomsObserved: true },
    });
    expect(conflictingHealthy.status).toBe("UNDETERMINED");
    expect(conflictingHealthy.message).toBe(INSUFFICIENT_SEVERITY_MESSAGE);

    // Actual field evidence yields evidence-based severity without using confidence
    const assessed = assessDiseaseSeverity({
      isHealthy: false,
      causalAgentType: "BACTERIAL",
      fieldEvidence: {
        estimatedAffectedLeafPercent: 40,
        fieldSpread: "PATCHY_AREA",
        symptomProgression: "MODERATE",
        systemicSymptomsObserved: false,
      },
    });
    expect(assessed.status).toBe("ASSESSED");
    expect(assessed.severity).toBe("HIGH");
    expect(assessed.canDetermineFieldSeverity).toBe(true);
  });

  it("generates clear deterministic farmer-friendly explanations without an LLM", async () => {
    const groundnutSpot = getSeedEntry("groundnut", "early_leaf_spot");

    const normal = await assessDiagnosisIntelligence(
      {
        crop: "groundnut",
        predictedDisease: "Groundnut - Early Leaf Spot",
        isHealthy: false,
        confidence: 0.91,
        rawResponse: { crop: "groundnut", predicted_class: "early_leaf_spot" },
      },
      { findByCropAndKey: vi.fn().mockResolvedValueOnce(groundnutSpot) },
    );

    expect(normal.farmerExplanation.title).toContain("Groundnut Early Leaf Spot");
    expect(normal.farmerExplanation.whatItIs).toContain("Passalora arachidicola");
    expect(normal.farmerExplanation.visibleSymptoms.length).toBeGreaterThan(0);
    expect(normal.farmerExplanation.whyInspectionMatters).toContain(INSUFFICIENT_SEVERITY_MESSAGE);
    expect(normal.farmerExplanation.recommendedActions.length).toBeGreaterThan(0);
    expect(normal.farmerExplanation.doNotDoWithoutExpert.length).toBeGreaterThan(0);

    // Low confidence warning propagates into explanation and recommendations
    const lowConf = await assessDiagnosisIntelligence(
      {
        crop: "groundnut",
        predictedDisease: "Groundnut - Early Leaf Spot",
        isHealthy: false,
        confidence: 0.45,
        lowConfidence: true,
        rawResponse: {
          crop: "groundnut",
          predicted_class: "early_leaf_spot",
          low_confidence: true,
        },
      },
      { findByCropAndKey: vi.fn().mockResolvedValueOnce(groundnutSpot) },
    );

    expect(lowConf.verificationStatus).toBe("UNVERIFIED");
    expect(lowConf.farmerExplanation.whatItIs).toMatch(/Low-confidence/i);
    expect(lowConf.recommendations[0]?.isVerified).toBe(false);
  });
});
