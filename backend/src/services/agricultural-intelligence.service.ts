import type { CausalAgentType } from "@prisma/client";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";
import {
  type DiseaseKnowledgeWithRelations,
  findDiseaseKnowledgeByCropAndKey,
  listDiseaseKnowledge,
} from "../repositories/disease-knowledge.repository.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import { type FarmerExplanation, generateFarmerExplanation } from "./explanation.service.js";
import {
  buildEvidenceBackedRecommendations,
  type RecommendationVerificationStatus,
  type StructuredRecommendation,
} from "./recommendation-engine.service.js";
import {
  assessDiseaseSeverity,
  type SeverityAssessmentResult,
  type SeverityFieldEvidence,
} from "./severity-assessment.service.js";

export interface AssessDiagnosisIntelligenceInput {
  crop?: string | null;
  predictedDisease: string;
  isHealthy: boolean;
  confidence: number;
  lowConfidence?: boolean;
  region?: string | null;
  fieldEvidence?: SeverityFieldEvidence | null;
  rawResponse?: Record<string, unknown> | null;
}

export interface KnowledgeSummaryPayload {
  id: string;
  crop: string;
  diseaseKey: string;
  diseaseName: string;
  scientificName: string | null;
  causalAgentType: CausalAgentType;
  summary: string;
  symptoms: string[];
  affectedPlantParts: string[];
  causes: string;
  favorableConditions: string;
  preventionMethods: string[];
  inspectionGuidance: string[];
  treatmentLimitations: string[];
  isVerified: boolean;
  verifiedBy: string | null;
  lastVerifiedAt: Date | null;
  sources: DiseaseKnowledgeWithRelations["sources"];
  regionalGuidance: DiseaseKnowledgeWithRelations["regionalGuidance"];
}

export interface DiagnosisIntelligenceResult {
  crop: string;
  diseaseKey: string;
  verificationStatus: RecommendationVerificationStatus;
  knowledge: KnowledgeSummaryPayload | null;
  severityAssessment: SeverityAssessmentResult;
  recommendations: StructuredRecommendation[];
  farmerExplanation: FarmerExplanation;
}

function toSnakeKey(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function extractCropAndDiseaseKey(input: {
  crop?: string | null;
  predictedDisease: string;
  isHealthy: boolean;
  rawResponse?: Record<string, unknown> | null;
}): { crop: string; diseaseKey: string } {
  const rawCrop =
    typeof input.rawResponse?.crop === "string" ? input.rawResponse.crop : (input.crop ?? "");
  const rawPredictedClass =
    typeof input.rawResponse?.predicted_class === "string" ? input.rawResponse.predicted_class : "";

  let crop = toSnakeKey(rawCrop);
  let diseaseSegment = rawPredictedClass;

  if (!diseaseSegment) {
    const parts = input.predictedDisease.split(/\s+-\s+/);
    if (parts.length >= 2) {
      if (!crop && parts[0]) {
        crop = toSnakeKey(parts[0]);
      }
      diseaseSegment = parts.slice(1).join(" ");
    } else {
      diseaseSegment = input.predictedDisease;
    }
  }

  let diseaseKey = toSnakeKey(diseaseSegment);
  if (!diseaseKey && input.isHealthy) {
    diseaseKey = "healthy";
  }
  if (!crop) {
    crop = "unknown";
  }
  if (!diseaseKey) {
    diseaseKey = "unknown";
  }

  return { crop, diseaseKey };
}

function toKnowledgeSummary(
  knowledge: DiseaseKnowledgeWithRelations | null,
): KnowledgeSummaryPayload | null {
  if (!knowledge) {
    return null;
  }

  return {
    id: knowledge.id,
    crop: knowledge.crop,
    diseaseKey: knowledge.diseaseKey,
    diseaseName: knowledge.diseaseName,
    scientificName: knowledge.scientificName,
    causalAgentType: knowledge.causalAgentType,
    summary: knowledge.summary,
    symptoms: knowledge.symptoms,
    affectedPlantParts: knowledge.affectedPlantParts,
    causes: knowledge.causes,
    favorableConditions: knowledge.favorableConditions,
    preventionMethods: knowledge.preventionMethods,
    inspectionGuidance: knowledge.inspectionGuidance,
    treatmentLimitations: knowledge.treatmentLimitations,
    isVerified: env.ENABLE_BACKEND_DISEASE_ADVICE && knowledge.isVerified,
    verifiedBy: env.ENABLE_BACKEND_DISEASE_ADVICE ? knowledge.verifiedBy : null,
    lastVerifiedAt: env.ENABLE_BACKEND_DISEASE_ADVICE ? knowledge.lastVerifiedAt : null,
    sources: knowledge.sources,
    regionalGuidance: knowledge.regionalGuidance,
  };
}

function isDatabaseUnconfiguredError(error: unknown): boolean {
  return error instanceof AppError && error.message === "Database is not configured";
}

export interface KnowledgeLookupDeps {
  findByCropAndKey?: typeof findDiseaseKnowledgeByCropAndKey;
}

export async function assessDiagnosisIntelligence(
  input: AssessDiagnosisIntelligenceInput,
  deps: KnowledgeLookupDeps = {},
): Promise<DiagnosisIntelligenceResult> {
  const { crop, diseaseKey } = extractCropAndDiseaseKey(input);
  const lowConfidence = Boolean(input.lowConfidence) || input.rawResponse?.low_confidence === true;

  const lookup = deps.findByCropAndKey ?? findDiseaseKnowledgeByCropAndKey;
  let knowledge: DiseaseKnowledgeWithRelations | null = null;

  if (env.ENABLE_BACKEND_DISEASE_ADVICE && crop !== "unknown" && diseaseKey !== "unknown") {
    try {
      knowledge = await lookup(crop, diseaseKey);
    } catch (error) {
      // Fail safe when database is not connected rather than guessing unverified advice.
      if (!isDatabaseUnconfiguredError(error)) {
        throw error;
      }
      knowledge = null;
    }
  }

  const severityAssessment = assessDiseaseSeverity({
    isHealthy: input.isHealthy,
    lowConfidence,
    causalAgentType: knowledge?.causalAgentType ?? null,
    fieldEvidence: input.fieldEvidence ?? null,
  });

  const { verificationStatus, recommendations } = buildEvidenceBackedRecommendations({
    crop,
    diseaseName: input.predictedDisease,
    confidence: input.confidence,
    lowConfidence,
    region: input.region,
    knowledge,
  });

  const farmerExplanation = generateFarmerExplanation({
    crop,
    predictedDisease: input.predictedDisease,
    isHealthy: input.isHealthy,
    lowConfidence,
    knowledge,
    recommendations,
    verificationStatus,
    severityAssessment,
  });

  return {
    crop,
    diseaseKey,
    verificationStatus,
    knowledge: toKnowledgeSummary(knowledge),
    severityAssessment,
    recommendations,
    farmerExplanation,
  };
}

export async function getDiseaseKnowledgeCatalog(query: {
  page?: number;
  limit?: number;
  crop?: string;
  causalAgentType?: CausalAgentType;
  verifiedOnly?: boolean;
  search?: string;
}): Promise<{ items: KnowledgeSummaryPayload[]; meta: PaginationMeta }> {
  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listDiseaseKnowledge({
    skip,
    take,
    crop: query.crop,
    causalAgentType: query.causalAgentType,
    verifiedOnly: query.verifiedOnly,
    search: query.search,
  });

  return {
    items: items
      .map((item) => toKnowledgeSummary(item))
      .filter((item): item is KnowledgeSummaryPayload => item !== null),
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getDiseaseKnowledgeDetail(
  crop: string,
  diseaseKey: string,
  region?: string,
): Promise<{
  knowledge: KnowledgeSummaryPayload;
  recommendations: StructuredRecommendation[];
  verificationStatus: RecommendationVerificationStatus;
}> {
  const normalizedCrop = crop.trim().toLowerCase();
  const normalizedKey = diseaseKey.trim().toLowerCase();
  const knowledge = await findDiseaseKnowledgeByCropAndKey(normalizedCrop, normalizedKey);
  if (!knowledge) {
    throw AppError.notFound("Disease knowledge entry not found");
  }

  const { verificationStatus, recommendations } = buildEvidenceBackedRecommendations({
    crop: normalizedCrop,
    diseaseName: knowledge.diseaseName,
    confidence: 1,
    lowConfidence: false,
    region,
    knowledge: env.ENABLE_BACKEND_DISEASE_ADVICE ? knowledge : null,
  });

  const summary = toKnowledgeSummary(knowledge);
  if (!summary) {
    throw AppError.notFound("Disease knowledge entry not found");
  }

  return {
    knowledge: summary,
    recommendations,
    verificationStatus,
  };
}
