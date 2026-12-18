import type { Crop, CropStatus, CropVariety, Prisma } from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export interface CreateCropData {
  farmId: string;
  varietyId?: string | null;
  cropName: string;
  varietyName?: string | null;
  status?: CropStatus;
  plantedAt?: Date | null;
  expectedHarvestAt?: Date | null;
  areaHectares?: number | null;
  notes?: string | null;
}

export interface UpdateCropData {
  varietyId?: string | null;
  cropName?: string;
  varietyName?: string | null;
  status?: CropStatus;
  plantedAt?: Date | null;
  expectedHarvestAt?: Date | null;
  actualHarvestAt?: Date | null;
  areaHectares?: number | null;
  notes?: string | null;
}

export interface ListCropsOptions {
  skip?: number;
  take?: number;
  status?: CropStatus;
  search?: string;
}

export interface ListOwnerCropsOptions extends ListCropsOptions {
  farmId?: string;
}

export const CROP_WITH_FARM_INCLUDE = {
  farm: {
    select: {
      id: true,
      ownerId: true,
      name: true,
    },
  },
  variety: true,
} satisfies Prisma.CropInclude;

export type CropWithFarm = Prisma.CropGetPayload<{
  include: typeof CROP_WITH_FARM_INCLUDE;
}>;

export async function listCropVarieties(db: DbClient = getPrismaClient()): Promise<CropVariety[]> {
  return db.cropVariety.findMany({
    orderBy: { name: "asc" },
  });
}

export async function findCropVarietyById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<CropVariety | null> {
  return db.cropVariety.findUnique({ where: { id } });
}

export async function createCrop(
  data: CreateCropData,
  db: DbClient = getPrismaClient(),
): Promise<Crop> {
  return db.crop.create({ data });
}

export async function findCropById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<Crop | null> {
  return db.crop.findUnique({
    where: { id },
  });
}

export async function findCropWithFarmById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<CropWithFarm | null> {
  return db.crop.findUnique({
    where: { id },
    include: CROP_WITH_FARM_INCLUDE,
  });
}

export async function listCropsByFarm(
  farmId: string,
  options: ListCropsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: Crop[]; total: number }> {
  const where: Prisma.CropWhereInput = {
    farmId,
    ...(options.status ? { status: options.status } : {}),
    ...(options.search
      ? {
          OR: [
            { cropName: { contains: options.search, mode: "insensitive" } },
            { varietyName: { contains: options.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.crop.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
    }),
    db.crop.count({ where }),
  ]);

  return { items, total };
}

export async function listCropsByOwner(
  ownerId: string,
  options: ListOwnerCropsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: Crop[]; total: number }> {
  const where: Prisma.CropWhereInput = {
    farm: { ownerId },
    ...(options.farmId ? { farmId: options.farmId } : {}),
    ...(options.status ? { status: options.status } : {}),
    ...(options.search
      ? {
          OR: [
            { cropName: { contains: options.search, mode: "insensitive" } },
            { varietyName: { contains: options.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.crop.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
    }),
    db.crop.count({ where }),
  ]);

  return { items, total };
}

export async function updateCrop(
  id: string,
  data: UpdateCropData,
  db: DbClient = getPrismaClient(),
): Promise<Crop> {
  return db.crop.update({
    where: { id },
    data,
  });
}

export async function deleteCrop(id: string, db: DbClient = getPrismaClient()): Promise<Crop> {
  return db.crop.delete({
    where: { id },
  });
}
