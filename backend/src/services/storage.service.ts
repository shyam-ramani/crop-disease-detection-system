import { randomUUID } from "node:crypto";
import path from "node:path";
import type { CropImage } from "@prisma/client";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";
import { getStorageAdapter, type StorageAdapter } from "../integrations/storage/index.js";
import { findCropWithFarmById } from "../repositories/crop.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import {
  createCropImage,
  deleteCropImage,
  findCropImageById,
  listAllCropImageStorageKeys,
  listCropImagesByUploader,
} from "../repositories/prediction.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import {
  computeBufferSha256,
  detectImageMimeType,
  extractImageDimensions,
  getExtensionForMimeType,
} from "../utils/image-validation.js";
import { recordAuditEvent } from "./audit-log.service.js";
import { sanitizeImage } from "./image-sanitizer.service.js";
import { recordStorageFailureMetric } from "./metrics.service.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type { ListImagesQuery, UploadImageInput } from "../validators/upload.validator.js";

export interface UploadedFilePayload {
  buffer: Buffer;
  originalname: string;
  mimetype: string;
  size: number;
}

function sanitizeOriginalFilename(filename: string): string {
  const baseName = path.basename(filename).replace(/[^\w.-]/g, "_");
  return baseName.slice(0, 180) || "crop-image";
}

function assertImageAccess(
  image: CropImage,
  requester: AuthenticatedUser,
  allowAgronomistRead = false,
): void {
  const isOwner = image.uploadedById === requester.id;
  const isAdmin = requester.role === "ADMIN";
  const isAgronomist = allowAgronomistRead && requester.role === "AGRONOMIST";

  if (!isOwner && !isAdmin && !isAgronomist) {
    throw AppError.forbidden("You do not have permission to access this image");
  }
}

async function resolveFarmAndCropLinks(
  requester: AuthenticatedUser,
  input: UploadImageInput,
): Promise<{ farmId: string | null; cropId: string | null }> {
  let resolvedFarmId = input.farmId ?? null;
  const resolvedCropId = input.cropId ?? null;

  if (resolvedFarmId) {
    const farm = await findFarmById(resolvedFarmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    if (farm.ownerId !== requester.id && requester.role !== "ADMIN") {
      throw AppError.forbidden("You do not have permission to upload images for this farm");
    }
  }

  if (resolvedCropId) {
    const crop = await findCropWithFarmById(resolvedCropId);
    if (!crop) {
      throw AppError.notFound("Crop not found");
    }
    if (crop.farm.ownerId !== requester.id && requester.role !== "ADMIN") {
      throw AppError.forbidden("You do not have permission to upload images for this crop");
    }
    if (resolvedFarmId && crop.farmId !== resolvedFarmId) {
      throw AppError.badRequest("Crop does not belong to the specified farm");
    }
    resolvedFarmId = crop.farmId;
  }

  return { farmId: resolvedFarmId, cropId: resolvedCropId };
}

export async function uploadCropImage(
  requester: AuthenticatedUser,
  file: UploadedFilePayload | undefined,
  input: UploadImageInput = {},
  storage: StorageAdapter = getStorageAdapter(),
): Promise<CropImage> {
  if (!file || file.buffer.length === 0) {
    throw AppError.badRequest("Image file is required under field name 'image'");
  }

  const detectedMime = detectImageMimeType(file.buffer);
  if (!detectedMime) {
    throw AppError.badRequest(
      "Invalid or corrupted image file. Supported formats: JPEG, PNG, WebP",
    );
  }

  if (detectedMime !== file.mimetype) {
    throw AppError.badRequest("Uploaded file signature does not match declared Content-Type");
  }

  const { farmId, cropId } = await resolveFarmAndCropLinks(requester, input);

  // From here on only the clean copy exists. If it cannot be made, nothing is stored.
  const buffer = await sanitizeImage(file.buffer);
  const dimensions = extractImageDimensions(buffer, detectedMime);

  const extension = getExtensionForMimeType(detectedMime);
  const imageId = randomUUID();
  const storageKey = `crops/${requester.id}/${imageId}${extension}`;
  const checksum = computeBufferSha256(buffer);
  const safeOriginalFilename = sanitizeOriginalFilename(file.originalname);

  let stored;
  try {
    stored = await storage.save({
      storageKey,
      buffer,
      mimeType: detectedMime,
    });
  } catch (error) {
    recordStorageFailureMetric();
    throw error;
  }

  try {
    const created = await createCropImage({
      uploadedById: requester.id,
      farmId,
      cropId,
      storageProvider: stored.provider,
      storageKey: stored.storageKey,
      publicUrl: `${env.API_PREFIX}/uploads/${imageId}/file`,
      originalFilename: safeOriginalFilename,
      mimeType: detectedMime,
      sizeBytes: buffer.length,
      width: dimensions?.width ?? null,
      height: dimensions?.height ?? null,
      checksum,
    });

    await recordAuditEvent({
      actorId: requester.id,
      actorRole: requester.role,
      action: "IMAGE_UPLOADED",
      resourceType: "CROP_IMAGE",
      resourceId: created.id,
      metadata: {
        farmId: farmId ?? null,
        cropId: cropId ?? null,
        mimeType: detectedMime,
        sizeBytes: buffer.length,
        storageProvider: stored.provider,
      },
    });

    return created;
  } catch (error) {
    recordStorageFailureMetric();
    await storage.delete(stored.storageKey);
    throw error;
  }
}

export async function listUploadedImagesForUser(
  requester: AuthenticatedUser,
  query: Partial<ListImagesQuery> = {},
): Promise<{ items: CropImage[]; meta: PaginationMeta }> {
  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listCropImagesByUploader(requester.id, {
    skip,
    take,
    farmId: query.farmId,
    cropId: query.cropId,
  });

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getUploadedImageById(
  imageId: string,
  requester: AuthenticatedUser,
): Promise<CropImage> {
  const image = await findCropImageById(imageId);
  if (!image) {
    throw AppError.notFound("Crop image not found");
  }
  assertImageAccess(image, requester, true);
  return image;
}

export async function getUploadedImageFile(
  imageId: string,
  requester: AuthenticatedUser,
  storage: StorageAdapter = getStorageAdapter(),
): Promise<{ image: CropImage; buffer: Buffer }> {
  const image = await getUploadedImageById(imageId, requester);
  const buffer = await storage.read(image.storageKey);
  return { image, buffer };
}

export async function deleteUploadedImage(
  imageId: string,
  requester: AuthenticatedUser,
  storage: StorageAdapter = getStorageAdapter(),
): Promise<void> {
  const image = await findCropImageById(imageId);
  if (!image) {
    throw AppError.notFound("Crop image not found");
  }
  assertImageAccess(image, requester, false);

  await deleteCropImage(imageId);
  await storage.delete(image.storageKey);
  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "IMAGE_DELETED",
    resourceType: "CROP_IMAGE",
    resourceId: imageId,
  });
}

export interface OrphanCleanupReport {
  scannedFiles: number;
  removedFiles: number;
  removedKeys: string[];
}

/**
 * Reconciles local upload files against database CropImage records and deletes
 * orphaned files created by interrupted requests. Safe for scheduled maintenance.
 */
export async function cleanupOrphanedLocalImages(
  uploadDir = env.UPLOAD_DIR,
): Promise<OrphanCleanupReport> {
  const { readdir, unlink } = await import("node:fs/promises");
  const path = await import("node:path");

  const trackedKeys = new Set(await listAllCropImageStorageKeys());
  const rootDir = path.resolve(uploadDir);

  async function walk(currentDir: string): Promise<string[]> {
    let entries;
    try {
      entries = await readdir(currentDir, { withFileTypes: true });
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        return [];
      }
      throw error;
    }

    const files: string[] = [];
    for (const entry of entries) {
      const fullPath = path.join(currentDir, entry.name);
      if (entry.isDirectory()) {
        files.push(...(await walk(fullPath)));
      } else if (entry.isFile()) {
        files.push(fullPath);
      }
    }
    return files;
  }

  const allFiles = await walk(rootDir);
  const removedKeys: string[] = [];

  for (const absolutePath of allFiles) {
    const relativeKey = path.relative(rootDir, absolutePath).split(path.sep).join("/");
    if (!trackedKeys.has(relativeKey)) {
      await unlink(absolutePath);
      removedKeys.push(relativeKey);
    }
  }

  return {
    scannedFiles: allFiles.length,
    removedFiles: removedKeys.length,
    removedKeys,
  };
}
