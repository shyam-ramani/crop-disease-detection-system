import type { Farm } from "@prisma/client";
import { AppError } from "../errors/AppError.js";
import {
  createFarm as createFarmRecord,
  deleteFarm as deleteFarmRecord,
  findFarmById,
  listFarmsByOwner,
  type UpdateFarmData,
  updateFarm as updateFarmRecord,
} from "../repositories/farm.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type {
  CreateFarmInput,
  ListFarmsQuery,
  UpdateFarmInput,
} from "../validators/farm.validator.js";
import { recordAuditEvent } from "./audit-log.service.js";

function toUpdateFarmData(input: UpdateFarmInput): UpdateFarmData {
  const data: UpdateFarmData = {};

  if (input.name !== undefined) {
    data.name = input.name;
  }
  if (input.locationName !== undefined) {
    data.locationName = input.locationName;
  }
  if (input.latitude !== undefined) {
    data.latitude = input.latitude;
  }
  if (input.longitude !== undefined) {
    data.longitude = input.longitude;
  }
  if (input.areaHectares !== undefined) {
    data.areaHectares = input.areaHectares;
  }
  if (input.soilType !== undefined) {
    data.soilType = input.soilType;
  }
  if (input.irrigationType !== undefined) {
    data.irrigationType = input.irrigationType;
  }
  if (input.notes !== undefined) {
    data.notes = input.notes;
  }

  return data;
}

async function getFarmOrThrow(farmId: string): Promise<Farm> {
  const farm = await findFarmById(farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  return farm;
}

function assertFarmAccess(
  farm: Farm,
  requester: AuthenticatedUser,
  allowAgronomistRead = false,
): void {
  const isOwner = farm.ownerId === requester.id;
  const isAdmin = requester.role === "ADMIN";
  const isAgronomist = allowAgronomistRead && requester.role === "AGRONOMIST";

  if (!isOwner && !isAdmin && !isAgronomist) {
    throw AppError.forbidden("You do not have permission to access this farm");
  }
}

export async function createFarmForOwner(ownerId: string, input: CreateFarmInput): Promise<Farm> {
  const farm = await createFarmRecord({
    ownerId,
    name: input.name,
    locationName: input.locationName ?? null,
    latitude: input.latitude ?? null,
    longitude: input.longitude ?? null,
    areaHectares: input.areaHectares ?? null,
    soilType: input.soilType ?? null,
    irrigationType: input.irrigationType ?? null,
    notes: input.notes ?? null,
  });

  await recordAuditEvent({
    actorId: ownerId,
    action: "FARM_CREATED",
    resourceType: "FARM",
    resourceId: farm.id,
    metadata: { name: farm.name },
  });

  return farm;
}

export async function listOwnedFarms(
  ownerId: string,
  query: Partial<ListFarmsQuery> = {},
): Promise<{ items: Farm[]; meta: PaginationMeta }> {
  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listFarmsByOwner(ownerId, {
    skip,
    take,
    search: query.search,
    soilType: query.soilType,
    irrigationType: query.irrigationType,
  });

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getOwnedFarmById(
  farmId: string,
  requester: AuthenticatedUser,
): Promise<Farm> {
  const farm = await getFarmOrThrow(farmId);
  assertFarmAccess(farm, requester, true);
  return farm;
}

export async function updateOwnedFarm(
  farmId: string,
  requester: AuthenticatedUser,
  input: UpdateFarmInput,
): Promise<Farm> {
  const farm = await getFarmOrThrow(farmId);
  assertFarmAccess(farm, requester, false);

  const updated = await updateFarmRecord(farmId, toUpdateFarmData(input));
  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "FARM_UPDATED",
    resourceType: "FARM",
    resourceId: farmId,
  });
  return updated;
}

export async function deleteOwnedFarm(farmId: string, requester: AuthenticatedUser): Promise<void> {
  const farm = await getFarmOrThrow(farmId);
  assertFarmAccess(farm, requester, false);

  await deleteFarmRecord(farmId);
  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "FARM_DELETED",
    resourceType: "FARM",
    resourceId: farmId,
  });
}
