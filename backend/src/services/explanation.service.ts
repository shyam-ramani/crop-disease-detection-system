import type { DiseaseKnowledgeWithRelations } from "../repositories/disease-knowledge.repository.js";
import {
  type RecommendationVerificationStatus,
  type StructuredRecommendation,
  UNAVAILABLE_RECOMMENDATION_MESSAGE,
} from "./recommendation-engine.service.js";
import type { SeverityAssessmentResult } from "./severity-assessment.service.js";

export interface FarmerExplanation {
  title: string;
  whatItIs: string;
  visibleSymptoms: string[];
  whyInspectionMatters: string;
  recommendedActions: string[];
  doNotDoWithoutExpert: string[];
  verificationStatus: RecommendationVerificationStatus;
}

export interface GenerateExplanationInput {
  crop: string;
  predictedDisease: string;
  isHealthy: boolean;
  lowConfidence?: boolean;
  knowledge: DiseaseKnowledgeWithRelations | null;
  recommendations: StructuredRecommendation[];
  verificationStatus: RecommendationVerificationStatus;
  severityAssessment: SeverityAssessmentResult;
}

function formatCropLabel(crop: string): string {
  const trimmed = crop.trim();
  if (!trimmed) return "Crop";
  return trimmed.charAt(0).toUpperCase() + trimmed.slice(1).toLowerCase();
}

export function generateFarmerExplanation(input: GenerateExplanationInput): FarmerExplanation {
  const cropLabel = formatCropLabel(input.crop);

  if (!input.knowledge) {
    return {
      title: `${cropLabel} — ${input.predictedDisease}`,
      whatItIs: `The image classifier suggested "${input.predictedDisease}" for ${cropLabel}, but there is no verified disease knowledge record matching this combination.`,
      visibleSymptoms: [
        "Verified symptom checklist is unavailable for this unclassified or unsupported condition.",
      ],
      whyInspectionMatters: `${input.severityAssessment.message} A single photo cannot verify causal agents across the field.`,
      recommendedActions: [
        UNAVAILABLE_RECOMMENDATION_MESSAGE,
        "Take clear photos of upper and lower leaf surfaces and affected stems, then share them with a qualified agricultural expert.",
      ],
      doNotDoWithoutExpert: [
        "Do not spray chemical fungicides, bactericides, or insecticides without expert field confirmation.",
        "Do not apply unverified pesticide dosages.",
      ],
      verificationStatus: "UNAVAILABLE",
    };
  }

  const { knowledge } = input;
  const scientificSuffix = knowledge.scientificName ? ` (${knowledge.scientificName})` : "";

  const whatItIs = input.lowConfidence
    ? `Low-confidence visual match for ${knowledge.diseaseName}${scientificSuffix}. ${knowledge.summary} Because confidence is low, treat this only as a preliminary screening clue.`
    : `${knowledge.diseaseName}${scientificSuffix}: ${knowledge.summary}`;

  const visibleSymptoms =
    knowledge.symptoms.length > 0
      ? knowledge.symptoms
      : ["No standardized visual symptom checklist has been recorded."];

  const inspectionPoints =
    knowledge.inspectionGuidance.length > 0
      ? knowledge.inspectionGuidance.join(" ")
      : "Inspect both leaf surfaces, stems, and neighboring plants across multiple rows.";

  const whyInspectionMatters = `${input.severityAssessment.message} ${inspectionPoints}`;

  const recommendedActions =
    input.verificationStatus === "VERIFIED" || input.recommendations.length > 0
      ? input.recommendations.flatMap((rec) => rec.actionSteps).slice(0, 6)
      : [UNAVAILABLE_RECOMMENDATION_MESSAGE];

  const expertPrecautions = Array.from(
    new Set([
      ...knowledge.treatmentLimitations,
      ...input.recommendations.flatMap((rec) => rec.safetyPrecautions),
      "Do not apply chemical treatments or unverified dosages without consulting a qualified agricultural expert or official extension label.",
    ]),
  );

  return {
    title: knowledge.diseaseName,
    whatItIs,
    visibleSymptoms,
    whyInspectionMatters,
    recommendedActions:
      recommendedActions.length > 0 ? recommendedActions : [UNAVAILABLE_RECOMMENDATION_MESSAGE],
    doNotDoWithoutExpert: expertPrecautions,
    verificationStatus: input.verificationStatus,
  };
}
