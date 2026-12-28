import type {
  CropImage,
  DiseaseSeverity,
  InferenceSource,
  PredictionStatus,
  Prisma,
  RecommendationCategory,
  RecommendationPriority,
  StorageProvider,
} from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export interface CreateCropImageData {
  uploadedById: string;
  farmId?: string | null;
  cropId?: string | null;
  predictionId?: string | null;
  storageProvider?: StorageProvider;
  storageKey: string;
  publicUrl?: string | null;
  originalFilename: string;
  mimeType: string;
  sizeBytes: number;
  width?: number | null;
  height?: number | null;
  checksum?: string | null;
}

export interface CreateRecommendationData {
  knowledgeId?: string | null;
  title: string;
  category: RecommendationCategory;
  description: string;
  explanation?: string | null;
  actionSteps?: Prisma.InputJsonValue;
  safetyPrecautions?: Prisma.InputJsonValue;
  priority?: RecommendationPriority;
  isVerified?: boolean;
  source?: string | null;
  sourceUrl?: string | null;
  applicableCrop?: string | null;
  applicableDisease?: string | null;
}

export interface CreatePredictionData {
  farmerId: string;
  farmId?: string | null;
  cropId?: string | null;
  idempotencyKey?: string | null;
  imageIds?: string[];
  status?: PredictionStatus;
  predictedDisease?: string | null;
  isHealthy?: boolean | null;
  confidence?: number | null;
  severity?: DiseaseSeverity | null;
  severityAssessment?: Prisma.InputJsonValue;
  farmerExplanation?: Prisma.InputJsonValue;
  modelName?: string | null;
  modelVersion?: string | null;
  inferenceSource?: InferenceSource;
  rawResponse?: Prisma.InputJsonValue;
  processingTimeMs?: number | null;
  errorMessage?: string | null;
  predictedAt?: Date | null;
  recommendations?: CreateRecommendationData[];
}

export interface ListPredictionsOptions {
  skip?: number;
  take?: number;
  farmId?: string;
  cropId?: string;
  status?: PredictionStatus;
  isHealthy?: boolean;
  search?: string;
}

export interface PredictionSummaryStats {
  totalPredictions: number;
  healthyCount: number;
  diseasedCount: number;
  highSeverityCount: number;
}

export const PREDICTION_WITH_RELATIONS = {
  images: true,
  recommendations: {
    orderBy: { createdAt: "asc" as const },
  },
} satisfies Prisma.PredictionInclude;

export type PredictionWithRelations = Prisma.PredictionGetPayload<{
  include: typeof PREDICTION_WITH_RELATIONS;
}>;

export interface ListCropImagesOptions {
  skip?: number;
  take?: number;
  farmId?: string;
  cropId?: string;
}

export async function createCropImage(
  data: CreateCropImageData,
  db: DbClient = getPrismaClient(),
): Promise<CropImage> {
  return db.cropImage.create({ data });
}

export async function findCropImageById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<CropImage | null> {
  return db.cropImage.findUnique({ where: { id } });
}

export async function listCropImagesByUploader(
  uploadedById: string,
  options: ListCropImagesOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: CropImage[]; total: number }> {
  const where: Prisma.CropImageWhereInput = {
    uploadedById,
    ...(options.farmId ? { farmId: options.farmId } : {}),
    ...(options.cropId ? { cropId: options.cropId } : {}),
  };

  const [items, total] = await Promise.all([
    db.cropImage.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
    }),
    db.cropImage.count({ where }),
  ]);

  return { items, total };
}

export async function deleteCropImage(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<CropImage> {
  return db.cropImage.delete({ where: { id } });
}

export async function listAllCropImageStorageKeys(
  db: DbClient = getPrismaClient(),
): Promise<string[]> {
  const rows = await db.cropImage.findMany({
    select: { storageKey: true },
  });
  return rows.map((row) => row.storageKey);
}

export async function createPrediction(
  data: CreatePredictionData,
  db: DbClient = getPrismaClient(),
): Promise<PredictionWithRelations> {
  const { recommendations, imageIds, ...predictionFields } = data;

  return db.prediction.create({
    data: {
      ...predictionFields,
      ...(imageIds && imageIds.length > 0
        ? {
            images: {
              connect: imageIds.map((id) => ({ id })),
            },
          }
        : {}),
      ...(recommendations && recommendations.length > 0
        ? {
            recommendations: {
              create: recommendations,
            },
          }
        : {}),
    },
    include: PREDICTION_WITH_RELATIONS,
  });
}

export async function findPredictionById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<PredictionWithRelations | null> {
  return db.prediction.findUnique({
    where: { id },
    include: PREDICTION_WITH_RELATIONS,
  });
}

export async function findPredictionByIdempotencyKey(
  farmerId: string,
  idempotencyKey: string,
  db: DbClient = getPrismaClient(),
): Promise<PredictionWithRelations | null> {
  return db.prediction.findFirst({
    where: { farmerId, idempotencyKey },
    include: PREDICTION_WITH_RELATIONS,
  });
}

export async function listPredictionsByFarmer(
  farmerId: string,
  options: ListPredictionsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: PredictionWithRelations[]; total: number }> {
  const where: Prisma.PredictionWhereInput = {
    farmerId,
    ...(options.farmId ? { farmId: options.farmId } : {}),
    ...(options.cropId ? { cropId: options.cropId } : {}),
    ...(options.status ? { status: options.status } : {}),
    ...(options.isHealthy !== undefined ? { isHealthy: options.isHealthy } : {}),
    ...(options.search
      ? { predictedDisease: { contains: options.search, mode: "insensitive" } }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.prediction.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
      include: PREDICTION_WITH_RELATIONS,
    }),
    db.prediction.count({ where }),
  ]);

  return { items, total };
}

export async function getPredictionSummaryStats(
  farmerId: string,
  db: DbClient = getPrismaClient(),
): Promise<PredictionSummaryStats> {
  const [totalPredictions, healthyCount, diseasedCount, highSeverityCount] = await Promise.all([
    db.prediction.count({ where: { farmerId } }),
    db.prediction.count({ where: { farmerId, isHealthy: true } }),
    db.prediction.count({ where: { farmerId, isHealthy: false } }),
    db.prediction.count({
      where: {
        farmerId,
        severity: { in: ["HIGH", "CRITICAL"] },
      },
    }),
  ]);

  return {
    totalPredictions,
    healthyCount,
    diseasedCount,
    highSeverityCount,
  };
}

export async function deletePrediction(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<void> {
  await db.prediction.delete({ where: { id } });
}
