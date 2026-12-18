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
  title: string;
  category: RecommendationCategory;
  description: string;
  priority?: RecommendationPriority;
  isVerified?: boolean;
  source?: string | null;
}

export interface CreatePredictionData {
  farmerId: string;
  farmId?: string | null;
  cropId?: string | null;
  status?: PredictionStatus;
  predictedDisease?: string | null;
  isHealthy?: boolean | null;
  confidence?: number | null;
  severity?: DiseaseSeverity | null;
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

export async function createPrediction(
  data: CreatePredictionData,
  db: DbClient = getPrismaClient(),
): Promise<PredictionWithRelations> {
  const { recommendations, ...predictionFields } = data;

  return db.prediction.create({
    data: {
      ...predictionFields,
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
