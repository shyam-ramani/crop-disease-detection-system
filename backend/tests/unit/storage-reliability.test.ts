import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { S3StorageAdapter } from "../../src/integrations/storage/s3-storage.adapter.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import { cleanupOrphanedLocalImages } from "../../src/services/storage.service.js";
import { extractImageDimensions } from "../../src/utils/image-validation.js";

function buildPngWithDimensions(width: number, height: number): Buffer {
  const buf = Buffer.alloc(24);
  // PNG magic
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(buf, 0);
  // IHDR length + type
  buf.writeUInt32BE(13, 8);
  buf.write("IHDR", 12, "ascii");
  buf.writeUInt32BE(width, 16);
  buf.writeUInt32BE(height, 20);
  return buf;
}

function buildJpegWithDimensions(width: number, height: number): Buffer {
  const buf = Buffer.alloc(13);
  // SOI
  buf[0] = 0xff;
  buf[1] = 0xd8;
  // SOF0 marker
  buf[2] = 0xff;
  buf[3] = 0xc0;
  // segment length 9
  buf.writeUInt16BE(9, 4);
  buf[6] = 8; // precision
  buf.writeUInt16BE(height, 7);
  buf.writeUInt16BE(width, 9);
  return buf;
}

function buildWebpLosslessWithDimensions(width: number, height: number): Buffer {
  const buf = Buffer.alloc(26);
  buf.write("RIFF", 0, "ascii");
  buf.writeUInt32LE(18, 4);
  buf.write("WEBP", 8, "ascii");
  buf.write("VP8L", 12, "ascii");
  buf.writeUInt32LE(5, 16);
  buf[20] = 0x2f; // signature byte
  const packed = ((height - 1) << 14) | (width - 1);
  buf.writeUInt32LE(packed >>> 0, 21);
  return buf;
}

describe("Phase 3 image dimension extraction and validation", () => {
  it("extracts valid dimensions from PNG, JPEG, and WebP headers", () => {
    expect(extractImageDimensions(buildPngWithDimensions(512, 384), "image/png")).toEqual({
      width: 512,
      height: 384,
    });
    expect(extractImageDimensions(buildJpegWithDimensions(1024, 768), "image/jpeg")).toEqual({
      width: 1024,
      height: 768,
    });
    expect(extractImageDimensions(buildWebpLosslessWithDimensions(640, 480), "image/webp")).toEqual(
      {
        width: 640,
        height: 480,
      },
    );
  });

  it("returns null for minimal magic-byte test stubs without IHDR/SOF segments", () => {
    const stubPng = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]);
    expect(extractImageDimensions(stubPng, "image/png")).toBeNull();
  });

  it("rejects decoded images smaller than minimum bounds or larger than maximum bounds", () => {
    expect(() => extractImageDimensions(buildPngWithDimensions(16, 16), "image/png")).toThrowError(
      /Image dimensions must be between/,
    );

    expect(() =>
      extractImageDimensions(buildPngWithDimensions(12000, 500), "image/png"),
    ).toThrowError(/Image dimensions must be between/);
  });
});

describe("Phase 3 S3StorageAdapter SigV4 client", () => {
  const originalFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.fetch = originalFetch;
  });

  it("uploads, reads, deletes, and generates pre-signed download URLs", async () => {
    const fetchMock = vi.fn(async (input: string | URL, init?: RequestInit) => {
      expect(String(input)).toContain("https://s3.example.test/crop-bucket/crops/farmer-1/img.png");
      const headers = init?.headers as Record<string, string>;
      expect(headers.authorization).toContain("AWS4-HMAC-SHA256");

      if (init?.method === "GET") {
        return new Response(Buffer.from("png-bytes"), { status: 200 });
      }
      return new Response(null, { status: 200 });
    });

    globalThis.fetch = fetchMock as typeof fetch;

    const adapter = new S3StorageAdapter({
      endpoint: "https://s3.example.test",
      region: "ap-south-1",
      bucket: "crop-bucket",
      accessKeyId: "AKIAEXAMPLE123",
      secretAccessKey: "secret-key-example-1234567890",
      forcePathStyle: true,
      signedUrlTtlSeconds: 300,
    });

    expect(adapter.isConfigured()).toBe(true);

    const saved = await adapter.save({
      storageKey: "crops/farmer-1/img.png",
      buffer: Buffer.from("png-bytes"),
      mimeType: "image/png",
    });
    expect(saved).toEqual({
      provider: "S3",
      storageKey: "crops/farmer-1/img.png",
    });

    const content = await adapter.read("crops/farmer-1/img.png");
    expect(content.toString("utf8")).toBe("png-bytes");

    await adapter.delete("crops/farmer-1/img.png");
    expect(fetchMock).toHaveBeenCalledTimes(3);

    const signedUrl = adapter.getSignedDownloadUrl(
      "crops/farmer-1/img.png",
      120,
      new Date("2026-12-27T00:00:00.000Z"),
    );
    expect(signedUrl).toContain("X-Amz-Algorithm=AWS4-HMAC-SHA256");
    expect(signedUrl).toContain("X-Amz-Expires=120");
    expect(signedUrl).toContain("X-Amz-Signature=");
  });
});

describe("Phase 3 orphan upload cleanup", () => {
  it("removes untracked local upload files while preserving tracked keys", async () => {
    const tempDir = await mkdtemp(path.join(os.tmpdir(), "crop-orphan-test-"));
    try {
      await mkdir(path.join(tempDir, "crops", "u1"), { recursive: true });
      await writeFile(path.join(tempDir, "crops", "u1", "tracked.png"), "ok");
      await writeFile(path.join(tempDir, "crops", "u1", "orphan.png"), "stale");

      vi.spyOn(predictionRepository, "listAllCropImageStorageKeys").mockResolvedValueOnce([
        "crops/u1/tracked.png",
      ]);

      const report = await cleanupOrphanedLocalImages(tempDir);
      expect(report).toEqual({
        scannedFiles: 2,
        removedFiles: 1,
        removedKeys: ["crops/u1/orphan.png"],
      });
    } finally {
      await rm(tempDir, { recursive: true, force: true });
    }
  });
});
