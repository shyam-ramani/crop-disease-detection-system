import type { RequestHandler } from "express";
import multer from "multer";
import { env } from "../config/env.js";
import { ALLOWED_IMAGE_MIME_TYPES, type AllowedImageMimeType } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";

const ALLOWED_MIME_SET = new Set<string>(ALLOWED_IMAGE_MIME_TYPES);

export function createImageUploadMiddleware(fieldName = "image"): RequestHandler {
  const upload = multer({
    storage: multer.memoryStorage(),
    limits: {
      fileSize: env.MAX_UPLOAD_SIZE_BYTES,
      files: 1,
    },
    fileFilter: (_req, file, callback) => {
      if (!ALLOWED_MIME_SET.has(file.mimetype as AllowedImageMimeType)) {
        callback(
          AppError.badRequest(
            "Unsupported image type. Allowed formats: image/jpeg, image/png, image/webp",
          ),
        );
        return;
      }
      callback(null, true);
    },
  });

  return upload.single(fieldName);
}

export const uploadSingleCropImage = createImageUploadMiddleware("image");
