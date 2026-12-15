import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  changeMyPassword,
  getMyProfile,
  getUserProfileById,
  updateMyProfile,
} from "../services/user.service.js";
import { sendSuccess } from "../utils/api-response.js";
import type {
  ChangePasswordInput,
  UpdateProfileInput,
  UserIdParams,
} from "../validators/user.validator.js";

export async function getProfile(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const user = await getMyProfile(req.user.id);
  sendSuccess(res, HTTP_STATUS.OK, "Farmer profile fetched successfully", { user });
}

export async function updateProfile(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<UpdateProfileInput>(req);
  if (!body) {
    throw AppError.badRequest("Profile update payload is required");
  }

  const user = await updateMyProfile(req.user.id, body);
  sendSuccess(res, HTTP_STATUS.OK, "Farmer profile updated successfully", { user });
}

export async function changePassword(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<ChangePasswordInput>(req);
  if (!body) {
    throw AppError.badRequest("Password change payload is required");
  }

  await changeMyPassword(req.user.id, body);
  sendSuccess(res, HTTP_STATUS.OK, "Password updated successfully", null);
}

export async function getUserById(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, UserIdParams>(req);
  if (!params) {
    throw AppError.badRequest("User ID parameter is required");
  }

  const user = await getUserProfileById(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "User profile fetched successfully", { user });
}
