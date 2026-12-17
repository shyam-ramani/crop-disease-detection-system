import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  createFarmForOwner,
  deleteOwnedFarm,
  getOwnedFarmById,
  listOwnedFarms,
  updateOwnedFarm,
} from "../services/farm.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  CreateFarmInput,
  FarmIdParams,
  ListFarmsQuery,
  UpdateFarmInput,
} from "../validators/farm.validator.js";

export async function createFarm(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<CreateFarmInput>(req);
  if (!body) {
    throw AppError.badRequest("Farm payload is required");
  }

  const farm = await createFarmForOwner(req.user.id, body);
  sendSuccess(res, HTTP_STATUS.CREATED, "Farm created successfully", { farm });
}

export async function listFarms(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListFarmsQuery>(req);
  const result = await listOwnedFarms(req.user.id, query ?? {});
  sendPaginated(res, HTTP_STATUS.OK, "Farms fetched successfully", result.items, result.meta);
}

export async function getFarmById(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, FarmIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Farm ID parameter is required");
  }

  const farm = await getOwnedFarmById(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Farm fetched successfully", { farm });
}

export async function updateFarm(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<UpdateFarmInput, unknown, FarmIdParams>(req);
  if (!params || !body) {
    throw AppError.badRequest("Farm ID and update payload are required");
  }

  const farm = await updateOwnedFarm(params.id, req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "Farm updated successfully", { farm });
}

export async function deleteFarm(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, FarmIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Farm ID parameter is required");
  }

  await deleteOwnedFarm(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Farm deleted successfully", null);
}
