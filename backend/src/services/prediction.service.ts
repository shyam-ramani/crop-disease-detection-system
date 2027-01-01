import type { CropImage, Prisma } from "@prisma/client";
import { AppError } from "../errors/AppError.js";
import { getStorageAdapter, type StorageAdapter } from "../integrations/storage/index.js";
import { findCropWithFarmById } from "../repositories/crop.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import {
  createPrediction as createPredictionRecord,
  deletePrediction as deletePredictionRecord,
  findCropImageById,
  findPredictionById,
  findPredictionByIdempotencyKey,
  getPredictionSummaryStats,
  listPredictionsByFarmer,
  type PredictionSummaryStats,
  type PredictionWithRelations,
} from "../repositories/prediction.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type {
  CreatePredictionInput,
  ListPredictionsQuery,
} from "../validators/prediction.validator.js";
import { assessDiagnosisIntelligence } from "./agricultural-intelligence.service.js";
import { type AiServiceStatus, getAiServiceStatus, runDiseaseInference } from "./ai.service.js";
import { recordAuditEvent } from "./audit-log.service.js";
import { ensureSanitized } from "./image-sanitizer.service.js";
import { toPrismaRecommendationCreateInput } from "./recommendation-engine.service.js";

function assertPredictionAccess(
  farmerId: string,
  requester: AuthenticatedUser,
  allowAgronomistRead = false,
): void {
  const isOwner = farmerId === requester.id;
  const isAdmin = requester.role === "ADMIN";
  const isAgronomist = allowAgronomistRead && requester.role === "AGRONOMIST";

  if (!isOwner && !isAdmin && !isAgronomist) {
    throw AppError.forbidden("You do not have permission to access this prediction");
  }
}

async function resolveOwnedImages(
  requester: AuthenticatedUser,
  input: CreatePredictionInput,
): Promise<CropImage[]> {
  const combinedIds = [...(input.imageId ? [input.imageId] : []), ...(input.imageIds ?? [])];
  const uniqueImageIds = Array.from(new Set(combinedIds));

  const images: CropImage[] = [];
  for (const imageId of uniqueImageIds) {
    const image = await findCropImageById(imageId);
    if (!image) {
      throw AppError.notFound("Crop image not found");
    }
    if (image.uploadedById !== requester.id && requester.role !== "ADMIN") {
      throw AppError.forbidden("You do not have permission to use this uploaded image");
    }
    images.push(image);
  }

  return images;
}

async function resolvePredictionContext(
  requester: AuthenticatedUser,
  input: CreatePredictionInput,
  primaryImage: CropImage,
): Promise<{
  farmId: string | null;
  cropId: string | null;
  cropName: string | null;
  farmRegion: string | null;
}> {
  let farmId = input.farmId ?? primaryImage.farmId ?? null;
  const cropId = input.cropId ?? primaryImage.cropId ?? null;
  let cropName = input.cropName ?? null;
  let farmRegion: string | null = null;

  if (farmId) {
    const farm = await findFarmById(farmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    if (farm.ownerId !== requester.id && requester.role !== "ADMIN") {
      throw AppError.forbidden("You do not have permission to create predictions for this farm");
    }
    farmRegion = farm.locationName ?? null;
  }

  if (cropId) {
    const crop = await findCropWithFarmById(cropId);
    if (!crop) {
      throw AppError.notFound("Crop not found");
    }
    if (crop.farm.ownerId !== requester.id && requester.role !== "ADMIN") {
      throw AppError.forbidden("You do not have permission to create predictions for this crop");
    }
    if (farmId && crop.farmId !== farmId) {
      throw AppError.badRequest("Crop does not belong to the specified farm");
    }
    farmId = crop.farmId;
    cropName = cropName ?? crop.cropName;
  }

  return { farmId, cropId, cropName, farmRegion };
}

export interface CreatePredictionRequestContext {
  requestId?: string | null;
  idempotencyKey?: string | null;
}

export async function createDiseasePrediction(
  requester: AuthenticatedUser,
  input: CreatePredictionInput,
  storage: StorageAdapter = getStorageAdapter(),
  requestContext?: CreatePredictionRequestContext,
): Promise<PredictionWithRelations> {
  const effectiveIdempotencyKey =
    input.idempotencyKey ??
    (requestContext?.idempotencyKey && requestContext.idempotencyKey.length > 0
      ? requestContext.idempotencyKey
      : null);

  if (effectiveIdempotencyKey !== null) {
    if (effectiveIdempotencyKey.length < 8 || effectiveIdempotencyKey.length > 128) {
      throw AppError.badRequest("Idempotency-Key must be between 8 and 128 characters");
    }

    const existing = await findPredictionByIdempotencyKey(requester.id, effectiveIdempotencyKey);
    if (existing) {
      return existing;
    }
  }

  const images = await resolveOwnedImages(requester, input);
  const primaryImage = images[0];
  if (!primaryImage) {
    throw AppError.badRequest("At least one crop image is required for prediction");
  }

  const context = await resolvePredictionContext(requester, input, primaryImage);
  const imageBuffer = await ensureSanitized(await storage.read(primaryImage.storageKey));

  const inference = await runDiseaseInference({
    imageBuffer,
    filename: primaryImage.originalFilename,
    mimeType: primaryImage.mimeType,
    cropName: context.cropName,
    checksum: primaryImage.checksum,
    requestId: requestContext?.requestId ?? null,
  });

  // Never trust confidence-derived severity or unverified adapter templates.
  // Run grounded knowledge lookup, disease evidence severity, and explanation synthesis
  // only when the AI service returned an accepted disease label and health flag.
  const intelligence =
    inference.predictedDisease !== null && inference.isHealthy !== null
      ? await assessDiagnosisIntelligence({
          crop: context.cropName,
          predictedDisease: inference.predictedDisease,
          isHealthy: inference.isHealthy,
          confidence: inference.confidence,
          lowConfidence: inference.rawResponse?.low_confidence === true,
          region: input.region ?? context.farmRegion,
          fieldEvidence: input.fieldEvidence ?? null,
          rawResponse: inference.rawResponse,
        })
      : null;

  const createdPrediction = await createPredictionRecord({
    farmerId: requester.id,
    farmId: context.farmId,
    cropId: context.cropId,
    idempotencyKey: effectiveIdempotencyKey,
    imageIds: images.map((img) => img.id),
    status: "COMPLETED",
    predictedDisease: inference.predictedDisease,
    isHealthy: inference.isHealthy,
    confidence: inference.confidence,
    severity: intelligence?.severityAssessment.severity ?? null,
    ...(intelligence
      ? {
          severityAssessment: intelligence.severityAssessment as unknown as Prisma.InputJsonValue,
          farmerExplanation: intelligence.farmerExplanation as unknown as Prisma.InputJsonValue,
        }
      : {}),
    modelName: inference.modelName,
    modelVersion: inference.modelVersion,
    inferenceSource: inference.inferenceSource,
    rawResponse: inference.rawResponse as Prisma.InputJsonValue,
    processingTimeMs: inference.processingTimeMs,
    predictedAt: new Date(),
    recommendations: intelligence
      ? intelligence.recommendations.map(toPrismaRecommendationCreateInput)
      : [],
  });

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "PREDICTION_CREATED",
    resourceType: "PREDICTION",
    resourceId: createdPrediction.id,
    metadata: {
      farmId: context.farmId,
      cropId: context.cropId,
      inferenceSource: inference.inferenceSource,
      modelVersion: inference.modelVersion,
    },
  });

  return createdPrediction;
}

export async function listPredictionHistory(
  requester: AuthenticatedUser,
  query: Partial<ListPredictionsQuery> = {},
): Promise<{ items: PredictionWithRelations[]; meta: PaginationMeta }> {
  if (query.farmId) {
    const farm = await findFarmById(query.farmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    assertPredictionAccess(farm.ownerId, requester, true);
  }

  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listPredictionsByFarmer(requester.id, {
    skip,
    take,
    farmId: query.farmId,
    cropId: query.cropId,
    status: query.status,
    isHealthy: query.isHealthy,
    search: query.search,
  });

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getPredictionSummary(
  requester: AuthenticatedUser,
): Promise<PredictionSummaryStats> {
  return getPredictionSummaryStats(requester.id);
}

export async function getPredictionByIdForUser(
  predictionId: string,
  requester: AuthenticatedUser,
): Promise<PredictionWithRelations> {
  const prediction = await findPredictionById(predictionId);
  if (!prediction) {
    throw AppError.notFound("Prediction not found");
  }
  assertPredictionAccess(prediction.farmerId, requester, true);
  return prediction;
}

export async function deletePredictionForUser(
  predictionId: string,
  requester: AuthenticatedUser,
): Promise<void> {
  const prediction = await findPredictionById(predictionId);
  if (!prediction) {
    throw AppError.notFound("Prediction not found");
  }
  assertPredictionAccess(prediction.farmerId, requester, false);
  await deletePredictionRecord(predictionId);
  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "PREDICTION_DELETED",
    resourceType: "PREDICTION",
    resourceId: predictionId,
  });
}

export async function getInferenceStatus(): Promise<AiServiceStatus> {
  return getAiServiceStatus();
}
