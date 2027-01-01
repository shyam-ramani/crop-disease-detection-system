import { mkdtemp, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppError } from "../../src/errors/AppError.js";
import { LocalStorageAdapter } from "../../src/integrations/storage/local-storage.adapter.js";
import { S3StorageAdapter } from "../../src/integrations/storage/s3-storage.adapter.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import { uploadCropImage } from "../../src/services/storage.service.js";
import {
  computeBufferSha256,
  detectImageMimeType,
  getExtensionForMimeType,
} from "../../src/utils/image-validation.js";
import { plainPng } from "../helpers/images.js";

const PNG_MAGIC = Buffer.from([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d,
]);
const JPEG_MAGIC = Buffer.from([
  0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10, 0x4a, 0x46, 0x49, 0x46, 0x00, 0x01,
]);
const WEBP_MAGIC = Buffer.from("RIFF1234WEBP", "ascii");

describe("Image magic-byte validation", () => {
  it("detects valid JPEG, PNG, and WebP signatures and rejects invalid bytes", () => {
    expect(detectImageMimeType(JPEG_MAGIC)).toBe("image/jpeg");
    expect(detectImageMimeType(PNG_MAGIC)).toBe("image/png");
    expect(detectImageMimeType(WEBP_MAGIC)).toBe("image/webp");
    expect(detectImageMimeType(Buffer.from("plain text file"))).toBeNull();
    expect(detectImageMimeType(Buffer.from([0x89, 0x50]))).toBeNull();

    expect(getExtensionForMimeType("image/jpeg")).toBe(".jpg");
    expect(getExtensionForMimeType("image/png")).toBe(".png");
    expect(getExtensionForMimeType("image/webp")).toBe(".webp");
    expect(computeBufferSha256(PNG_MAGIC)).toHaveLength(64);
  });
});

describe("Storage adapters and rollback behavior", () => {
  let tempDir: string | undefined;

  afterEach(async () => {
    if (tempDir) {
      await rm(tempDir, { recursive: true, force: true });
      tempDir = undefined;
    }
  });

  it("saves, reads, deletes files safely and blocks path traversal", async () => {
    tempDir = await mkdtemp(path.join(os.tmpdir(), "smartcrop-storage-"));
    const adapter = new LocalStorageAdapter(tempDir);

    const saved = await adapter.save({
      storageKey: "crops/user-1/sample.png",
      buffer: PNG_MAGIC,
      mimeType: "image/png",
    });
    expect(saved.provider).toBe("LOCAL");

    const readBack = await adapter.read("crops/user-1/sample.png");
    expect(readBack.equals(PNG_MAGIC)).toBe(true);

    await expect(adapter.read("../../etc/passwd")).rejects.toThrowError(AppError);

    await adapter.delete("crops/user-1/sample.png");
    await expect(adapter.read("crops/user-1/sample.png")).rejects.toThrowError(AppError);
  });

  it("throws 503 when S3 adapter is invoked without configuration", async () => {
    const s3 = new S3StorageAdapter();
    await expect(
      s3.save({ storageKey: "k", buffer: PNG_MAGIC, mimeType: "image/png" }),
    ).rejects.toThrowError(/S3 storage provider is not configured/);
  });

  it("deletes stored file if database metadata insert fails", async () => {
    const mockStorage = {
      provider: "LOCAL" as const,
      save: vi.fn().mockResolvedValue({ provider: "LOCAL", storageKey: "crops/u/1.png" }),
      read: vi.fn(),
      delete: vi.fn().mockResolvedValue(undefined),
    };

    vi.spyOn(predictionRepository, "createCropImage").mockRejectedValueOnce(new Error("DB error"));
    const photo = await plainPng();

    await expect(
      uploadCropImage(
        { id: "user-1", email: "f@example.com", role: "FARMER" },
        {
          buffer: photo,
          originalname: "leaf.png",
          mimetype: "image/png",
          size: photo.length,
        },
        {},
        mockStorage,
      ),
    ).rejects.toThrowError("DB error");

    expect(mockStorage.delete).toHaveBeenCalledWith("crops/u/1.png");
  });
});
