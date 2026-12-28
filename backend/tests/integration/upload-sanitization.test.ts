import { readdir, readFile, rm } from "node:fs/promises";
import path from "node:path";
import type { CropImage } from "@prisma/client";
import pino from "pino";
import request from "supertest";
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import { logger } from "../../src/config/logger.js";
import { getStorageAdapter } from "../../src/integrations/storage/index.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import * as sanitizer from "../../src/services/image-sanitizer.service.js";
import { computeBufferSha256 } from "../../src/utils/image-validation.js";
import { signAccessToken } from "../../src/utils/token.js";
import { FORMATS, partsOf, photoWithMetadata, scene, secretsIn } from "../helpers/images.js";

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440077";
const IMAGE_ID = "880e8400-e29b-41d4-a716-446655440078";
const FOLDER = path.resolve(env.UPLOAD_DIR, "crops", OWNER_ID);
const TOKEN = signAccessToken({ id: OWNER_ID, email: "farmer@example.com", role: "FARMER" });
const originalEnv = { ...env };

let row: CropImage | undefined;
let sentToAi: { url: string; photo: Buffer; type: string }[];

const filesOnDisk = async () =>
  (await readdir(FOLDER).catch(() => [])).map((f) => path.join(FOLDER, f));

function upload(photo: Buffer, contentType: string, filename = "leaf.jpg") {
  return request(app)
    .post("/api/v1/uploads")
    .set("Authorization", `Bearer ${TOKEN}`)
    .attach("image", photo, { filename, contentType });
}

const predict = () =>
  request(app)
    .post("/api/v1/predictions")
    .set("Authorization", `Bearer ${TOKEN}`)
    .send({ imageId: IMAGE_ID, cropName: "cotton" });

beforeEach(() => {
  row = undefined;
  sentToAi = [];
  vi.spyOn(predictionRepository, "createCropImage").mockImplementation(async (data) => {
    row = {
      ...data,
      id: IMAGE_ID,
      predictionId: null,
      width: null,
      height: null,
      createdAt: new Date(),
    } as CropImage;
    return row;
  });
  vi.spyOn(predictionRepository, "findCropImageById").mockImplementation(async () => row ?? null);
  // The real client for the AI service, with a network that writes down what is sent and then fails.
  Object.assign(env, { AI_PROVIDER: "fastapi", AI_SERVICE_URL: "http://ai.invalid" });
  vi.stubGlobal("fetch", async (url: string, init: { body: FormData }) => {
    const file = init.body.get("file") as File;
    sentToAi.push({ url, photo: Buffer.from(await file.arrayBuffer()), type: file.type });
    return new Response("{}", { status: 500 });
  });
});

afterEach(async () => {
  Object.assign(env, originalEnv);
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  await rm(FOLDER, { recursive: true, force: true });
});
afterAll(() => rm(FOLDER, { recursive: true, force: true }));

describe.each(FORMATS)("Upload of a %s photo with metadata", (format) => {
  it.each([false, true])(
    "stores one clean file and sends exactly that file to the AI service (V2: %s)",
    async (v2) => {
      Object.assign(env, { ENABLE_AI_RELIABILITY_V2: v2 });
      const photo = await photoWithMetadata(format);
      const res = await upload(photo, `image/${format}`);
      expect(res.status).toBe(201);

      const files = await filesOnDisk();
      expect(files).toHaveLength(1); // no second file with the original
      const stored = await readFile(files[0]!);
      expect(secretsIn(photo).length).toBeGreaterThan(0);
      expect(secretsIn(stored)).toEqual([]);
      expect(
        partsOf(stored, format).some((part) => /e1|ed|fe|eXIf|iTXt|tEXt|EXIF|XMP|data/.test(part)),
      ).toBe(false);
      expect(row).toMatchObject({
        sizeBytes: stored.length,
        checksum: computeBufferSha256(stored),
        mimeType: `image/${format}`,
      });

      await predict();
      expect(sentToAi).toHaveLength(1);
      expect(sentToAi[0]!.url).toContain(v2 ? "/v2/predict/cotton" : "/predict/cotton");
      expect(sentToAi[0]!.photo.equals(stored)).toBe(true);
      expect(sentToAi[0]!.type).toBe(`image/${format}`);

      const download = await request(app)
        .get(`/api/v1/uploads/${IMAGE_ID}/file`)
        .set("Authorization", `Bearer ${TOKEN}`);
      expect((download.body as Buffer).equals(stored)).toBe(true);
    },
  );
});

describe("When a photo cannot be cleaned", () => {
  const nothingKept = async () => {
    expect(await filesOnDisk()).toEqual([]);
    expect(row).toBeUndefined();
    expect(sentToAi).toEqual([]);
  };

  it.each([
    ["a cut photo", async () => (await photoWithMetadata("jpeg")).subarray(0, 3000), "image/jpeg"],
    ["a PNG that says it is a JPEG", () => photoWithMetadata("png"), "image/jpeg"],
    ["a GIF that says it is a PNG", () => scene().gif().toBuffer(), "image/png"],
    [
      "text behind a JPEG start",
      async () => Buffer.from("\xff\xd8\xff<?php echo 1;", "latin1"),
      "image/jpeg",
    ],
    ["a photo that is too small", () => scene(20, 20).png().toBuffer(), "image/png"],
  ])("refuses %s and keeps nothing", async (_name, file, type) => {
    const res = await upload(await file(), type);
    expect(res.status).toBe(400);
    await nothingKept();
  });

  it("does not fall back to the original if the cleaning itself fails", async () => {
    const save = vi.spyOn(getStorageAdapter(), "save");
    vi.spyOn(sanitizer, "sanitizeImage").mockRejectedValue(new Error("out of memory"));
    const res = await upload(await photoWithMetadata("jpeg"), "image/jpeg");
    expect(res.status).toBe(500);
    expect(JSON.stringify(res.body)).not.toContain("out of memory");
    expect(save).not.toHaveBeenCalled();
    await nothingKept();
  });

  it("does not trust the file name", async () => {
    const res = await upload(await photoWithMetadata("png"), "image/png", "../../evil.php");
    expect(res.status).toBe(201);
    expect(row!.storageKey).toMatch(new RegExp(`^crops/${OWNER_ID}/[0-9a-f-]{36}\\.png$`));
  });
});

describe("Photos stored before cleaning existed", () => {
  it("are cleaned in memory for the AI service, and the stored file is not changed", async () => {
    await upload(await photoWithMetadata("jpeg"), "image/jpeg");
    const old = await photoWithMetadata("jpeg");
    await getStorageAdapter().save({
      storageKey: row!.storageKey,
      buffer: old,
      mimeType: "image/jpeg",
    });
    await predict();
    expect(sentToAi).toHaveLength(1);
    expect(secretsIn(sentToAi[0]!.photo)).toEqual([]);
    expect((await readFile((await filesOnDisk())[0]!)).equals(old)).toBe(true);
  });
});

describe("Log", () => {
  it("holds nothing of the photo's metadata at the most detailed level, for good and refused photos", async () => {
    const lines: string[] = [];
    const stream = (logger as unknown as Record<symbol, { write: (line: string) => boolean }>)[
      pino.symbols.streamSym as symbol
    ]!;
    vi.spyOn(stream, "write").mockImplementation((line) => (lines.push(line), true));
    const level = logger.level;
    logger.level = "trace";
    try {
      const photo = await photoWithMetadata("jpeg");
      await upload(photo, "image/jpeg");
      await predict();
      await upload(photo.subarray(0, 3000), "image/jpeg");
      vi.spyOn(sanitizer, "sanitizeImage").mockRejectedValue(new Error("failed"));
      await upload(photo, "image/jpeg");
    } finally {
      logger.level = level;
    }
    const log = lines.join("");
    expect(log).toContain("Invalid or corrupted image file");
    expect(log).toContain('"level":50');
    expect(secretsIn(log)).toEqual([]);
    expect(log).not.toMatch(/exif|gps|"type":"Buffer"/i);
  });
});
