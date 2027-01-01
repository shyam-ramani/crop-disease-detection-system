import type {
  DiseaseSeverity,
  InferenceSource,
  RecommendationCategory,
  RecommendationPriority,
} from "@prisma/client";
import { z } from "zod";

export const aiRecommendationSchema = z.object({
  title: z.string().trim().min(1).max(200),
  category: z.enum(["TREATMENT", "PREVENTION", "MONITORING", "IRRIGATION", "NUTRITION"]),
  description: z.string().trim().min(1).max(2000),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]).default("MEDIUM"),
  isVerified: z.boolean().default(true),
  source: z.string().trim().max(200).nullable().optional(),
});

export const aiInferenceResponseSchema = z.object({
  predictedDisease: z.string().trim().min(1).max(200),
  isHealthy: z.boolean(),
  confidence: z.number().min(0).max(1),
  severity: z.enum(["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]),
  modelName: z.string().trim().min(1).max(120),
  modelVersion: z.string().trim().min(1).max(60),
  processingTimeMs: z.number().int().nonnegative().default(0),
  recommendations: z.array(aiRecommendationSchema).default([]),
});

export const gateStatusSchema = z.enum([
  "ACCEPTED",
  "REJECTED_QUALITY",
  "REJECTED_LOW_GATE_MARGIN",
  "REJECTED_NON_PLANT",
  "REJECTED_UNSUPPORTED_CROP",
  "REJECTED_OOD",
  "INTERNAL_ERROR",
]);

export const fastApiV2ResponseSchema = z
  .object({
    success: z.boolean(),
    crop: z.enum(["cotton", "groundnut"]),
    gate_status: gateStatusSchema,
    detected_crop: z.string().nullable().optional(),
    gate_confidence: z.number().min(0).max(1).nullable().optional(),
    gate_margin: z.number().min(0).max(1).nullable().optional(),
    rejection_reason: z.string().nullable().optional(),
    quality_flags: z
      .object({
        laplacian_var: z.number(),
        mean_luma: z.number(),
        blur_min: z.number(),
        luma_min: z.number(),
        luma_max: z.number(),
        passed: z.boolean(),
      })
      .nullable()
      .optional(),
    disease_prediction: z
      .object({
        predicted_class: z.string().min(1),
        confidence: z.number().min(0).max(1),
        low_confidence: z.boolean(),
        top_3: z.array(z.object({ class: z.string(), confidence: z.number() })),
        confidence_note: z.string().optional(),
      })
      .nullable(),
    ood_metrics: z
      .object({
        energy_t: z.number(),
        mahalanobis: z.number(),
        combined_score: z.number(),
        threshold: z.number(),
        rejected: z.boolean(),
      })
      .nullable()
      .optional(),
    model_versions: z.record(z.string(), z.string()),
    requires_expert_review: z.boolean(),
    inference_time_ms: z.number().nonnegative(),
  })
  .superRefine((val, ctx) => {
    if (val.gate_status === "ACCEPTED") {
      if (!val.success || val.disease_prediction === null) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: "ACCEPTED v2 response must have success=true and non-null disease_prediction.",
        });
      }
    } else if (val.success || val.disease_prediction !== null) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Rejected/error v2 response must have success=false and disease_prediction=null.",
      });
    }
  });

export type FastApiV2Response = z.infer<typeof fastApiV2ResponseSchema>;

export const fastApiCropResponseSchema = z.object({
  success: z.literal(true),
  crop: z.string().trim().min(1).max(100),
  predicted_class: z.string().trim().min(1).max(200),
  confidence: z.number().min(0).max(1),
  low_confidence: z.boolean().default(false),
  confidence_note: z.string().optional(),
  top_3: z
    .array(
      z.object({
        class: z.string(),
        confidence: z.number(),
      }),
    )
    .optional(),
  model_name: z.string().trim().min(1).max(120),
  model_version: z.string().trim().min(1).max(60).nullish(),
  inference_time_ms: z.number().nonnegative().default(0),
});

export type AiRecommendationPayload = {
  title: string;
  category: RecommendationCategory;
  description: string;
  priority: RecommendationPriority;
  isVerified: boolean;
  source?: string | null;
};

export interface AiInferenceInput {
  imageBuffer: Buffer;
  filename: string;
  mimeType: string;
  cropName?: string | null;
  checksum?: string | null;
  requestId?: string | null;
}

export interface AiInferenceResult {
  /** Null when the AI service holds the label back. */
  predictedDisease: string | null;
  isHealthy: boolean | null;
  confidence: number;
  severity: DiseaseSeverity | null;
  modelName: string;
  modelVersion: string;
  inferenceSource: InferenceSource;
  processingTimeMs: number;
  recommendations: AiRecommendationPayload[];
  rawResponse: Record<string, unknown>;
  gateStatus?: string;
  detectedCrop?: string | null;
  requiresExpertReview?: boolean;
}

export interface AiHealthStatus {
  available: boolean;
  provider: InferenceSource;
  details?: string;
}

export interface AiInferenceClient {
  readonly source: InferenceSource;
  predictDisease(input: AiInferenceInput): Promise<AiInferenceResult>;
  predictDiseaseV2?(input: AiInferenceInput): Promise<AiInferenceResult>;
  checkHealth(): Promise<AiHealthStatus>;
}
