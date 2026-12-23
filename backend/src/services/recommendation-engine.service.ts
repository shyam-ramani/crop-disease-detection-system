import type { Prisma, RecommendationCategory, RecommendationPriority } from "@prisma/client";
import type { DiseaseKnowledgeWithRelations } from "../repositories/disease-knowledge.repository.js";

export const UNAVAILABLE_RECOMMENDATION_MESSAGE =
  "Verified recommendation is currently unavailable. Consult a qualified agricultural expert.";

export type RecommendationVerificationStatus = "VERIFIED" | "UNVERIFIED" | "UNAVAILABLE";

export interface StructuredRecommendation {
  knowledgeId: string | null;
  title: string;
  explanation: string;
  description: string;
  actionSteps: string[];
  category: RecommendationCategory;
  priority: RecommendationPriority;
  sourceReference: string | null;
  sourceUrl: string | null;
  verificationStatus: RecommendationVerificationStatus;
  isVerified: boolean;
  applicableCrop: string;
  applicableDisease: string;
  safetyPrecautions: string[];
  limitations: string | null;
  regionalContext: string | null;
}

export interface BuildRecommendationsInput {
  crop: string;
  diseaseName: string;
  confidence: number;
  lowConfidence?: boolean;
  region?: string | null;
  knowledge: DiseaseKnowledgeWithRelations | null;
}

const DEFAULT_FALLBACK_PRECAUTIONS = [
  "Do not apply unverified chemical pesticides, fungicides, or tank mixes based solely on an unconfirmed diagnosis.",
  "Inspect multiple plants across different rows and consult a qualified local agricultural extension officer.",
];

const LOW_CONFIDENCE_THRESHOLD = 0.7;

function buildFallbackRecommendation(
  crop: string,
  diseaseName: string,
  knowledgeId: string | null,
  reasonNote?: string,
): StructuredRecommendation {
  return {
    knowledgeId,
    title: "Consult a Qualified Agricultural Expert",
    explanation: reasonNote
      ? `${UNAVAILABLE_RECOMMENDATION_MESSAGE} ${reasonNote}`
      : UNAVAILABLE_RECOMMENDATION_MESSAGE,
    description: UNAVAILABLE_RECOMMENDATION_MESSAGE,
    actionSteps: [
      "Capture 2–3 well-lit, focused photos showing both upper and lower leaf surfaces from affected plants.",
      "Take representative sample photos or intact plants to your nearest Krishi Vigyan Kendra (KVK) or agricultural extension officer.",
    ],
    category: "MONITORING",
    priority: "HIGH",
    sourceReference: null,
    sourceUrl: null,
    verificationStatus: "UNAVAILABLE",
    isVerified: false,
    applicableCrop: crop,
    applicableDisease: diseaseName,
    safetyPrecautions: DEFAULT_FALLBACK_PRECAUTIONS,
    limitations: reasonNote ?? null,
    regionalContext: null,
  };
}

function findMatchingRegion(
  knowledge: DiseaseKnowledgeWithRelations,
  region?: string | null,
): string | null {
  if (!region || !region.trim()) {
    return null;
  }

  const normalized = region.trim().toLowerCase();
  const matched = knowledge.regionalGuidance.find((item) => {
    const itemRegion = item.region.trim().toLowerCase();
    return normalized.includes(itemRegion) || itemRegion.includes(normalized);
  });

  if (!matched) {
    return null;
  }

  const regNote = matched.regulatoryNote ? ` (${matched.regulatoryNote})` : "";
  return `${matched.region}: ${matched.guidanceNotes}${regNote}`;
}

export function buildEvidenceBackedRecommendations(input: BuildRecommendationsInput): {
  verificationStatus: RecommendationVerificationStatus;
  recommendations: StructuredRecommendation[];
} {
  const { knowledge, crop, diseaseName, confidence, lowConfidence, region } = input;
  const isUncertainPrediction = Boolean(lowConfidence) || confidence < LOW_CONFIDENCE_THRESHOLD;

  if (!knowledge) {
    return {
      verificationStatus: "UNAVAILABLE",
      recommendations: [
        buildFallbackRecommendation(
          crop,
          diseaseName,
          null,
          "No verified entry was found in the disease knowledge base for this crop and condition.",
        ),
      ],
    };
  }

  const hasTrustedSources = knowledge.sources.length > 0;
  if (!knowledge.isVerified || !hasTrustedSources) {
    const unverifiedReason = !hasTrustedSources
      ? "Referenced disease knowledge lacks a verified source citation."
      : "This visual symptom class can arise from multiple causes and is not verified for autonomous treatment guidance.";

    return {
      verificationStatus: "UNAVAILABLE",
      recommendations: [
        buildFallbackRecommendation(crop, knowledge.diseaseName, knowledge.id, unverifiedReason),
      ],
    };
  }

  const verifiedTemplates = knowledge.recommendations.filter(
    (rec) =>
      rec.isVerified &&
      rec.sourceTitle.trim().length > 0 &&
      rec.actionSteps.length > 0 &&
      rec.safetyPrecautions.length > 0,
  );

  if (verifiedTemplates.length === 0) {
    return {
      verificationStatus: "UNAVAILABLE",
      recommendations: [
        buildFallbackRecommendation(
          crop,
          knowledge.diseaseName,
          knowledge.id,
          "No sourced recommendation templates are currently verified for this condition.",
        ),
      ],
    };
  }

  const regionalContext = findMatchingRegion(knowledge, region);
  const mapped: StructuredRecommendation[] = verifiedTemplates.map((rec) => ({
    knowledgeId: knowledge.id,
    title: rec.title,
    explanation: rec.explanation,
    description: `${rec.explanation} Steps: ${rec.actionSteps.join(" ")}`,
    actionSteps: rec.actionSteps,
    category: rec.category,
    priority: rec.priority,
    sourceReference: rec.sourceTitle,
    sourceUrl: rec.sourceUrl ?? knowledge.sources[0]?.url ?? null,
    verificationStatus: isUncertainPrediction ? "UNVERIFIED" : "VERIFIED",
    isVerified: !isUncertainPrediction,
    applicableCrop: knowledge.crop,
    applicableDisease: knowledge.diseaseName,
    safetyPrecautions: rec.safetyPrecautions,
    limitations: rec.limitations ?? null,
    regionalContext,
  }));

  if (isUncertainPrediction) {
    const cautionNotice: StructuredRecommendation = {
      knowledgeId: knowledge.id,
      title: "Low Prediction Confidence — Confirm Symptoms Before Acting",
      explanation:
        "Model prediction confidence is below the confirmation threshold, so disease-specific guidance below must be verified by field inspection first.",
      description:
        "Model prediction confidence is low. Retake a clear close-up photo in natural daylight and verify visible symptoms before acting.",
      actionSteps: [
        "Hold the camera 20–30 cm away from a single representative leaf under even daylight.",
        "Cross-check the visual symptoms listed below against real field observations or consult an agricultural expert.",
      ],
      category: "MONITORING",
      priority: "HIGH",
      sourceReference: knowledge.sources[0]?.title ?? null,
      sourceUrl: knowledge.sources[0]?.url ?? null,
      verificationStatus: "UNVERIFIED",
      isVerified: false,
      applicableCrop: knowledge.crop,
      applicableDisease: knowledge.diseaseName,
      safetyPrecautions: DEFAULT_FALLBACK_PRECAUTIONS,
      limitations: "Low-confidence AI inference cannot confirm disease identity.",
      regionalContext,
    };

    return {
      verificationStatus: "UNVERIFIED",
      recommendations: [cautionNotice, ...mapped],
    };
  }

  return {
    verificationStatus: "VERIFIED",
    recommendations: mapped,
  };
}

export function toPrismaRecommendationCreateInput(rec: StructuredRecommendation): {
  knowledgeId?: string | null;
  title: string;
  category: RecommendationCategory;
  description: string;
  explanation?: string | null;
  actionSteps?: Prisma.InputJsonValue;
  safetyPrecautions?: Prisma.InputJsonValue;
  priority: RecommendationPriority;
  isVerified: boolean;
  source?: string | null;
  sourceUrl?: string | null;
  applicableCrop?: string | null;
  applicableDisease?: string | null;
} {
  return {
    knowledgeId: rec.knowledgeId,
    title: rec.title,
    category: rec.category,
    description: rec.description,
    explanation: rec.explanation,
    actionSteps: rec.actionSteps as Prisma.InputJsonValue,
    safetyPrecautions: rec.safetyPrecautions as Prisma.InputJsonValue,
    priority: rec.priority,
    isVerified: rec.isVerified,
    source: rec.sourceReference,
    sourceUrl: rec.sourceUrl,
    applicableCrop: rec.applicableCrop,
    applicableDisease: rec.applicableDisease,
  };
}
