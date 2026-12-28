import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";
import { fieldEvidenceSchema } from "./intelligence.validator.js";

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

export const predictionStatusSchema = z.enum(["PENDING", "COMPLETED", "FAILED"]);

export const createPredictionBodySchema = z
  .object({
    imageId: z.string().uuid("Image ID must be a valid UUID").optional(),
    imageIds: z
      .array(z.string().uuid("Each image ID must be a valid UUID"))
      .min(1, "At least one image ID is required")
      .max(5, "At most 5 images can be attached to a single prediction")
      .optional(),
    farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
    cropId: z.string().uuid("Crop ID must be a valid UUID").optional(),
    cropName: z.string().trim().min(1).max(120).optional(),
    region: z.string().trim().min(1).max(120).optional(),
    idempotencyKey: z
      .string()
      .trim()
      .min(8, "Idempotency key must be at least 8 characters")
      .max(128, "Idempotency key must not exceed 128 characters")
      .optional(),
    fieldEvidence: fieldEvidenceSchema.optional(),
  })
  .refine(
    (data) => Boolean(data.imageId) || (Array.isArray(data.imageIds) && data.imageIds.length > 0),
    {
      message: "Either imageId or imageIds must be provided",
      path: ["imageId"],
    },
  );

export const listPredictionsQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  cropId: z.string().uuid("Crop ID must be a valid UUID").optional(),
  status: predictionStatusSchema.optional(),
  isHealthy: optionalBooleanQuery,
  search: z.string().trim().min(1).max(100).optional(),
});

export const predictionIdParamsSchema = z.object({
  id: z.string().uuid("Prediction ID must be a valid UUID"),
});

export type CreatePredictionInput = z.infer<typeof createPredictionBodySchema>;
export type ListPredictionsQuery = z.infer<typeof listPredictionsQuerySchema>;
export type PredictionIdParams = z.infer<typeof predictionIdParamsSchema>;
