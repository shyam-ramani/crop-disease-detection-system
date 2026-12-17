import type { Farm, Prisma } from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export interface CreateFarmData {
  ownerId: string;
  name: string;
  locationName?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  areaHectares?: number | null;
  soilType?: string | null;
  irrigationType?: string | null;
  notes?: string | null;
}

export interface UpdateFarmData {
  name?: string;
  locationName?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  areaHectares?: number | null;
  soilType?: string | null;
  irrigationType?: string | null;
  notes?: string | null;
}

export interface ListFarmsOptions {
  skip?: number;
  take?: number;
  search?: string;
  soilType?: string;
  irrigationType?: string;
}

export async function createFarm(
  data: CreateFarmData,
  db: DbClient = getPrismaClient(),
): Promise<Farm> {
  return db.farm.create({ data });
}

export async function findFarmById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<Farm | null> {
  return db.farm.findUnique({ where: { id } });
}

export async function findFarmByIdAndOwner(
  id: string,
  ownerId: string,
  db: DbClient = getPrismaClient(),
): Promise<Farm | null> {
  return db.farm.findFirst({
    where: { id, ownerId },
  });
}

export async function listFarmsByOwner(
  ownerId: string,
  options: ListFarmsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: Farm[]; total: number }> {
  const where: Prisma.FarmWhereInput = {
    ownerId,
    ...(options.soilType ? { soilType: { equals: options.soilType, mode: "insensitive" } } : {}),
    ...(options.irrigationType
      ? { irrigationType: { equals: options.irrigationType, mode: "insensitive" } }
      : {}),
    ...(options.search
      ? {
          OR: [
            { name: { contains: options.search, mode: "insensitive" } },
            { locationName: { contains: options.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.farm.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
    }),
    db.farm.count({ where }),
  ]);

  return { items, total };
}

export async function updateFarm(
  id: string,
  data: UpdateFarmData,
  db: DbClient = getPrismaClient(),
): Promise<Farm> {
  return db.farm.update({
    where: { id },
    data,
  });
}

export async function deleteFarm(id: string, db: DbClient = getPrismaClient()): Promise<Farm> {
  return db.farm.delete({
    where: { id },
  });
}
