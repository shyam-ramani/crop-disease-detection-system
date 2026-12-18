import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  createCropForUser,
  deleteCropForUser,
  getAllCropVarieties,
  getCropByIdForUser,
  listCropsForUser,
  updateCropForUser,
} from "../services/crop.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  CreateCropInput,
  CropIdParams,
  ListCropsQuery,
  UpdateCropInput,
} from "../validators/crop.validator.js";

export async function listVarieties(_req: Request, res: Response): Promise<void> {
  const varieties = await getAllCropVarieties();
  sendSuccess(res, HTTP_STATUS.OK, "Crop varieties fetched successfully", { varieties });
}

export async function createCrop(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<CreateCropInput>(req);
  if (!body) {
    throw AppError.badRequest("Crop payload is required");
  }

  const crop = await createCropForUser(req.user, body);
  sendSuccess(res, HTTP_STATUS.CREATED, "Crop created successfully", { crop });
}

export async function listCrops(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListCropsQuery>(req);
  const result = await listCropsForUser(req.user, query ?? {});
  sendPaginated(res, HTTP_STATUS.OK, "Crops fetched successfully", result.items, result.meta);
}

export async function getCropById(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, CropIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Crop ID parameter is required");
  }

  const crop = await getCropByIdForUser(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Crop fetched successfully", { crop });
}

export async function updateCrop(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<UpdateCropInput, unknown, CropIdParams>(req);
  if (!params || !body) {
    throw AppError.badRequest("Crop ID and update payload are required");
  }

  const crop = await updateCropForUser(params.id, req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "Crop updated successfully", { crop });
}

export async function deleteCrop(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, CropIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Crop ID parameter is required");
  }

  await deleteCropForUser(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Crop deleted successfully", null);
}
