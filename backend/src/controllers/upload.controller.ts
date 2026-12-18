import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  deleteUploadedImage,
  getUploadedImageById,
  getUploadedImageFile,
  listUploadedImagesForUser,
  uploadCropImage,
} from "../services/storage.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  ImageIdParams,
  ListImagesQuery,
  UploadImageInput,
} from "../validators/upload.validator.js";

export async function uploadImage(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<UploadImageInput>(req);
  const file = req.file
    ? {
        buffer: req.file.buffer,
        originalname: req.file.originalname,
        mimetype: req.file.mimetype,
        size: req.file.size,
      }
    : undefined;

  const image = await uploadCropImage(req.user, file, body ?? {});
  sendSuccess(res, HTTP_STATUS.CREATED, "Crop image uploaded successfully", { image });
}

export async function listImages(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListImagesQuery>(req);
  const result = await listUploadedImagesForUser(req.user, query ?? {});
  sendPaginated(res, HTTP_STATUS.OK, "Crop images fetched successfully", result.items, result.meta);
}

export async function getImageMetadata(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, ImageIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Image ID parameter is required");
  }

  const image = await getUploadedImageById(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Crop image fetched successfully", { image });
}

export async function downloadImageFile(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, ImageIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Image ID parameter is required");
  }

  const { image, buffer } = await getUploadedImageFile(params.id, req.user);
  res.setHeader("Content-Type", image.mimeType);
  res.setHeader("Content-Length", String(buffer.length));
  res.setHeader("Content-Disposition", `inline; filename="${image.originalFilename}"`);
  res.status(HTTP_STATUS.OK).send(buffer);
}

export async function deleteImage(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, ImageIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Image ID parameter is required");
  }

  await deleteUploadedImage(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Crop image deleted successfully", null);
}
