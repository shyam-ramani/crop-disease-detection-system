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
}

export interface AiInferenceResult {
  predictedDisease: string;
  isHealthy: boolean;
  confidence: number;
  severity: DiseaseSeverity;
  modelName: string;
  modelVersion: string;
  inferenceSource: InferenceSource;
  processingTimeMs: number;
  recommendations: AiRecommendationPayload[];
  rawResponse: Record<string, unknown>;
}

export interface AiHealthStatus {
  available: boolean;
  provider: InferenceSource;
  details?: string;
}

export interface AiInferenceClient {
  readonly source: InferenceSource;
  predictDisease(input: AiInferenceInput): Promise<AiInferenceResult>;
  checkHealth(): Promise<AiHealthStatus>;
}
