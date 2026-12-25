import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

const optionalBooleanQuery = z.preprocess((value) => {
  if (value === undefined || value === "") {
    return undefined;
  }
  if (typeof value === "boolean") {
    return value;
  }
  if (typeof value === "string") {
    const normalized = value.trim().toLowerCase();
    if (normalized === "true") {
      return true;
    }
    if (normalized === "false") {
      return false;
    }
  }
  return value;
}, z.boolean().optional());

export const causalAgentTypeSchema = z.enum([
  "FUNGAL",
  "BACTERIAL",
  "VIRAL",
  "PEST",
  "ABIOTIC",
  "NUTRIENT",
  "MIXED",
  "HEALTHY",
]);

export const fieldEvidenceSchema = z.object({
  estimatedAffectedLeafPercent: z.coerce
    .number()
    .min(0, "Estimated affected leaf percentage must be between 0 and 100")
    .max(100, "Estimated affected leaf percentage must be between 0 and 100")
    .optional(),
  fieldSpread: z.enum(["SINGLE_LEAF", "ISOLATED_PLANTS", "PATCHY_AREA", "WIDESPREAD"]).optional(),
  symptomProgression: z.enum(["EARLY", "MODERATE", "ADVANCED"]).optional(),
  systemicSymptomsObserved: z.boolean().optional(),
});

export const listDiseaseKnowledgeQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  crop: z.string().trim().min(1).max(60).optional(),
  causalAgentType: causalAgentTypeSchema.optional(),
  verifiedOnly: optionalBooleanQuery,
  search: z.string().trim().min(1).max(100).optional(),
});

export const diseaseLookupParamsSchema = z.object({
  crop: z.string().trim().min(1).max(60),
  diseaseKey: z.string().trim().min(1).max(120),
});

export const diseaseLookupQuerySchema = z.object({
  region: z.string().trim().min(1).max(120).optional(),
});

export const assessIntelligenceBodySchema = z.object({
  crop: z.string().trim().min(1).max(60).optional(),
  predictedDisease: z.string().trim().min(1).max(200),
  isHealthy: z.boolean(),
  confidence: z.coerce.number().min(0).max(1),
  lowConfidence: z.boolean().optional(),
  region: z.string().trim().min(1).max(120).optional(),
  fieldEvidence: fieldEvidenceSchema.optional(),
});

export type ListDiseaseKnowledgeQuery = z.infer<typeof listDiseaseKnowledgeQuerySchema>;
export type DiseaseLookupParams = z.infer<typeof diseaseLookupParamsSchema>;
export type DiseaseLookupQuery = z.infer<typeof diseaseLookupQuerySchema>;
export type AssessIntelligenceInput = z.infer<typeof assessIntelligenceBodySchema>;
export type FieldEvidenceInput = z.infer<typeof fieldEvidenceSchema>;
