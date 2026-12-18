import { rm } from "node:fs/promises";
import path from "node:path";
import type { CropImage, Farm } from "@prisma/client";
import request from "supertest";
import { afterAll, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import { signAccessToken } from "../../src/utils/token.js";

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440000";
const OTHER_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
const IMAGE_ID = "880e8400-e29b-41d4-a716-446655440003";

const VALID_PNG = Buffer.from([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d, 0x49, 0x48, 0x44, 0x52,
]);

const SAMPLE_FARM: Farm = {
  id: FARM_ID,
  ownerId: OWNER_ID,
  name: "North Valley Farm",
  locationName: null,
  latitude: null,
  longitude: null,
  areaHectares: null,
  soilType: null,
  irrigationType: null,
  notes: null,
  createdAt: new Date("2026-12-15T00:00:00.000Z"),
  updatedAt: new Date("2026-12-15T00:00:00.000Z"),
};

function makeToken(id = OWNER_ID) {
  return signAccessToken({ id, email: "farmer@example.com", role: "FARMER" });
}

describe("Image upload and storage endpoints integration (mocked repositories)", () => {
  afterAll(async () => {
    await rm(path.resolve(env.UPLOAD_DIR, "crops", OWNER_ID), { recursive: true, force: true });
  });

  it("POST /api/v1/uploads requires authentication and rejects missing or spoofed files", async () => {
    const unauth = await request(app).post("/api/v1/uploads");
    expect(unauth.status).toBe(401);

    const missingFile = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(missingFile.status).toBe(400);

    const badMime = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${makeToken()}`)
      .attach("image", Buffer.from("console.log('hi')"), {
        filename: "script.js",
        contentType: "application/javascript",
      });
    expect(badMime.status).toBe(400);

    const spoofedBytes = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${makeToken()}`)
      .attach("image", Buffer.from("not actually a png file"), {
        filename: "fake.png",
        contentType: "image/png",
      });
    expect(spoofedBytes.status).toBe(400);
  });

  it("POST /api/v1/uploads rejects files larger than MAX_UPLOAD_SIZE_BYTES with 413", async () => {
    const oversized = Buffer.alloc(env.MAX_UPLOAD_SIZE_BYTES + 1024, 0xff);
    oversized[0] = 0x89;
    oversized[1] = 0x50;
    oversized[2] = 0x4e;
    oversized[3] = 0x47;

    const res = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${makeToken()}`)
      .attach("image", oversized, {
        filename: "huge.png",
        contentType: "image/png",
      });

    expect(res.status).toBe(413);
    expect(res.body.error.code).toBe("PAYLOAD_TOO_LARGE");
  });

  it("POST /api/v1/uploads saves valid image, persists metadata, and serves/deletes file", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    let storedRecord: CropImage | undefined;
    vi.spyOn(predictionRepository, "createCropImage").mockImplementationOnce(async (data) => {
      storedRecord = {
        id: IMAGE_ID,
        uploadedById: data.uploadedById,
        farmId: data.farmId ?? null,
        cropId: data.cropId ?? null,
        predictionId: null,
        storageProvider: data.storageProvider ?? "LOCAL",
        storageKey: data.storageKey,
        publicUrl: data.publicUrl ?? null,
        originalFilename: data.originalFilename,
        mimeType: data.mimeType,
        sizeBytes: data.sizeBytes,
        width: null,
        height: null,
        checksum: data.checksum ?? null,
        createdAt: new Date("2026-12-18T00:00:00.000Z"),
      };
      return storedRecord;
    });

    const uploadRes = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${makeToken()}`)
      .field("farmId", FARM_ID)
      .attach("image", VALID_PNG, {
        filename: "leaf-spot.png",
        contentType: "image/png",
      });

    expect(uploadRes.status).toBe(201);
    expect(uploadRes.body.data.image.mimeType).toBe("image/png");
    expect(uploadRes.body.data.image.storageKey).toContain(`crops/${OWNER_ID}/`);

    // Ownership check by another user
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(storedRecord!);
    const forbiddenRes = await request(app)
      .get(`/api/v1/uploads/${IMAGE_ID}`)
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`);
    expect(forbiddenRes.status).toBe(403);

    // Owner downloads file bytes
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(storedRecord!);
    const fileRes = await request(app)
      .get(`/api/v1/uploads/${IMAGE_ID}/file`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(fileRes.status).toBe(200);
    expect(fileRes.headers["content-type"]).toContain("image/png");
    expect(Buffer.from(fileRes.body).equals(VALID_PNG)).toBe(true);

    // Owner deletes uploaded image
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(storedRecord!);
    const deleteSpy = vi
      .spyOn(predictionRepository, "deleteCropImage")
      .mockResolvedValueOnce(storedRecord!);
    const delRes = await request(app)
      .delete(`/api/v1/uploads/${IMAGE_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(delRes.status).toBe(200);
    expect(deleteSpy).toHaveBeenCalledWith(IMAGE_ID);
  });

  it("GET /api/v1/uploads returns paginated uploaded images", async () => {
    const listSpy = vi
      .spyOn(predictionRepository, "listCropImagesByUploader")
      .mockResolvedValueOnce({ items: [], total: 0 });

    const res = await request(app)
      .get("/api/v1/uploads?page=1&limit=10")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(res.status).toBe(200);
    expect(res.body.meta.total).toBe(0);
    expect(listSpy).toHaveBeenCalledWith(OWNER_ID, {
      skip: 0,
      take: 10,
      farmId: undefined,
      cropId: undefined,
    });
  });
});
