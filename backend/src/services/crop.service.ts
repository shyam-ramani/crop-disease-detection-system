import type { Crop, CropVariety } from "@prisma/client";
import { AppError } from "../errors/AppError.js";
import {
  createCrop as createCropRecord,
  type CropWithFarm,
  deleteCrop as deleteCropRecord,
  findCropVarietyById,
  findCropWithFarmById,
  listCropsByFarm,
  listCropsByOwner,
  listCropVarieties,
  type UpdateCropData,
  updateCrop as updateCropRecord,
} from "../repositories/crop.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type {
  CreateCropInput,
  ListCropsQuery,
  UpdateCropInput,
} from "../validators/crop.validator.js";

function assertFarmAccess(
  ownerId: string,
  requester: AuthenticatedUser,
  allowAgronomistRead = false,
): void {
  const isOwner = ownerId === requester.id;
  const isAdmin = requester.role === "ADMIN";
  const isAgronomist = allowAgronomistRead && requester.role === "AGRONOMIST";

  if (!isOwner && !isAdmin && !isAgronomist) {
    throw AppError.forbidden("You do not have permission to access crops for this farm");
  }
}

function toUpdateCropData(input: UpdateCropInput): UpdateCropData {
  const data: UpdateCropData = {};

  if (input.varietyId !== undefined) {
    data.varietyId = input.varietyId;
  }
  if (input.cropName !== undefined) {
    data.cropName = input.cropName;
  }
  if (input.varietyName !== undefined) {
    data.varietyName = input.varietyName;
  }
  if (input.status !== undefined) {
    data.status = input.status;
  }
  if (input.plantedAt !== undefined) {
    data.plantedAt = input.plantedAt;
  }
  if (input.expectedHarvestAt !== undefined) {
    data.expectedHarvestAt = input.expectedHarvestAt;
  }
  if (input.actualHarvestAt !== undefined) {
    data.actualHarvestAt = input.actualHarvestAt;
  }
  if (input.areaHectares !== undefined) {
    data.areaHectares = input.areaHectares;
  }
  if (input.notes !== undefined) {
    data.notes = input.notes;
  }

  return data;
}

async function getCropOrThrow(cropId: string): Promise<CropWithFarm> {
  const crop = await findCropWithFarmById(cropId);
  if (!crop) {
    throw AppError.notFound("Crop not found");
  }
  return crop;
}

export async function getAllCropVarieties(): Promise<CropVariety[]> {
  return listCropVarieties();
}

export async function createCropForUser(
  requester: AuthenticatedUser,
  input: CreateCropInput,
): Promise<Crop> {
  const farm = await findFarmById(input.farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  assertFarmAccess(farm.ownerId, requester, false);

  if (input.varietyId) {
    const variety = await findCropVarietyById(input.varietyId);
    if (!variety) {
      throw AppError.notFound("Crop variety not found");
    }
  }

  return createCropRecord({
    farmId: input.farmId,
    varietyId: input.varietyId ?? null,
    cropName: input.cropName,
    varietyName: input.varietyName ?? null,
    status: input.status,
    plantedAt: input.plantedAt ?? null,
    expectedHarvestAt: input.expectedHarvestAt ?? null,
    areaHectares: input.areaHectares ?? null,
    notes: input.notes ?? null,
  });
}

export async function listCropsForUser(
  requester: AuthenticatedUser,
  query: Partial<ListCropsQuery> = {},
): Promise<{ items: Crop[]; meta: PaginationMeta }> {
  const { page, limit, skip, take } = parsePaginationParams(query);

  if (query.farmId) {
    const farm = await findFarmById(query.farmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    assertFarmAccess(farm.ownerId, requester, true);

    const { items, total } = await listCropsByFarm(query.farmId, {
      skip,
      take,
      status: query.status,
      search: query.search,
    });
    return { items, meta: buildPaginationMeta(total, page, limit) };
  }

  const { items, total } = await listCropsByOwner(requester.id, {
    skip,
    take,
    status: query.status,
    search: query.search,
  });

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getCropByIdForUser(
  cropId: string,
  requester: AuthenticatedUser,
): Promise<CropWithFarm> {
  const crop = await getCropOrThrow(cropId);
  assertFarmAccess(crop.farm.ownerId, requester, true);
  return crop;
}

export async function updateCropForUser(
  cropId: string,
  requester: AuthenticatedUser,
  input: UpdateCropInput,
): Promise<Crop> {
  const existingCrop = await getCropOrThrow(cropId);
  assertFarmAccess(existingCrop.farm.ownerId, requester, false);

  if (input.varietyId) {
    const variety = await findCropVarietyById(input.varietyId);
    if (!variety) {
      throw AppError.notFound("Crop variety not found");
    }
  }

  const effectivePlantedAt =
    input.plantedAt !== undefined ? input.plantedAt : existingCrop.plantedAt;
  const effectiveExpectedHarvestAt =
    input.expectedHarvestAt !== undefined
      ? input.expectedHarvestAt
      : existingCrop.expectedHarvestAt;
  const effectiveActualHarvestAt =
    input.actualHarvestAt !== undefined ? input.actualHarvestAt : existingCrop.actualHarvestAt;

  if (
    effectivePlantedAt &&
    effectiveExpectedHarvestAt &&
    effectiveExpectedHarvestAt.getTime() < effectivePlantedAt.getTime()
  ) {
    throw AppError.badRequest("Expected harvest date cannot be earlier than planted date");
  }

  if (
    effectivePlantedAt &&
    effectiveActualHarvestAt &&
    effectiveActualHarvestAt.getTime() < effectivePlantedAt.getTime()
  ) {
    throw AppError.badRequest("Actual harvest date cannot be earlier than planted date");
  }

  return updateCropRecord(cropId, toUpdateCropData(input));
}

export async function deleteCropForUser(
  cropId: string,
  requester: AuthenticatedUser,
): Promise<void> {
  const existingCrop = await getCropOrThrow(cropId);
  assertFarmAccess(existingCrop.farm.ownerId, requester, false);

  await deleteCropRecord(cropId);
}
