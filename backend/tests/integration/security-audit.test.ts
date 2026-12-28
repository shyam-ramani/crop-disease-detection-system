import type { CropImage, Farm } from "@prisma/client";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import * as auditLogService from "../../src/services/audit-log.service.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_A_ID = "550e8400-e29b-41d4-a716-446655440000";
const FARMER_B_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_A_ID = "770e8400-e29b-41d4-a716-446655440002";
const CROP_A_ID = "880e8400-e29b-41d4-a716-446655440003";
const IMAGE_A_ID = "990e8400-e29b-41d4-a716-446655440004";
const PREDICTION_A_ID = "aa0e8400-e29b-41d4-a716-446655440005";

const FARM_A: Farm = {
  id: FARM_A_ID,
  ownerId: FARMER_A_ID,
  name: "Farmer A Cotton Plot",
  locationName: "Surat",
  latitude: 21.1702,
  longitude: 72.8311,
  areaHectares: 4.5,
  soilType: "Black",
  irrigationType: "Drip",
  notes: null,
  createdAt: new Date("2026-12-20T00:00:00.000Z"),
  updatedAt: new Date("2026-12-20T00:00:00.000Z"),
};

const CROP_A: cropRepository.CropWithFarm = {
  id: CROP_A_ID,
  farmId: FARM_A_ID,
  varietyId: null,
  cropName: "Cotton",
  varietyName: "BT-Cotton",
  status: "ACTIVE",
  plantedAt: new Date("2026-12-01T00:00:00.000Z"),
  expectedHarvestAt: null,
  actualHarvestAt: null,
  areaHectares: 2.0,
  notes: null,
  createdAt: new Date("2026-12-20T00:00:00.000Z"),
  updatedAt: new Date("2026-12-20T00:00:00.000Z"),
  farm: {
    id: FARM_A_ID,
    ownerId: FARMER_A_ID,
    name: FARM_A.name,
  },
  variety: null,
};

const IMAGE_A: CropImage = {
  id: IMAGE_A_ID,
  uploadedById: FARMER_A_ID,
  farmId: FARM_A_ID,
  cropId: CROP_A_ID,
  predictionId: null,
  storageProvider: "LOCAL",
  storageKey: `crops/${FARMER_A_ID}/${IMAGE_A_ID}.png`,
  publicUrl: `/api/v1/uploads/${IMAGE_A_ID}/file`,
  originalFilename: "cotton-leaf.png",
  mimeType: "image/png",
  sizeBytes: 128,
  width: 512,
  height: 512,
  checksum: "abcdef1234567890",
  createdAt: new Date("2026-12-20T00:00:00.000Z"),
};

const PREDICTION_A: predictionRepository.PredictionWithRelations = {
  id: PREDICTION_A_ID,
  farmerId: FARMER_A_ID,
  farmId: FARM_A_ID,
  cropId: CROP_A_ID,
  idempotencyKey: null,
  status: "COMPLETED",
  predictedDisease: "Cotton Bacterial Blight",
  isHealthy: false,
  confidence: 0.89,
  severity: "MEDIUM",
  severityAssessment: null,
  farmerExplanation: null,
  modelName: "smart-crop-mock-cnn",
  modelVersion: "1.0.0-mock",
  inferenceSource: "MOCK",
  rawResponse: { mode: "mock" },
  processingTimeMs: 4,
  errorMessage: null,
  predictedAt: new Date("2026-12-20T00:00:00.000Z"),
  createdAt: new Date("2026-12-20T00:00:00.000Z"),
  updatedAt: new Date("2026-12-20T00:00:00.000Z"),
  images: [IMAGE_A],
  recommendations: [],
};

function makeToken(id: string, role: "FARMER" | "ADMIN" = "FARMER"): string {
  return signAccessToken({
    id,
    email: `${id}@example.com`,
    role,
  });
}

describe("Phase 2 multi-tenant isolation and audit logging integration", () => {
  it("blocks Farmer B from reading or modifying Farmer A farms, crops, images, and predictions", async () => {
    const farmerBToken = makeToken(FARMER_B_ID);

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValue(FARM_A);
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValue(CROP_A);
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValue(IMAGE_A);
    vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValue(PREDICTION_A);

    const farmRead = await request(app)
      .get(`/api/v1/farms/${FARM_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(farmRead.status).toBe(403);

    const farmUpdate = await request(app)
      .patch(`/api/v1/farms/${FARM_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`)
      .send({ name: "Hijacked Farm" });
    expect(farmUpdate.status).toBe(403);

    const farmDelete = await request(app)
      .delete(`/api/v1/farms/${FARM_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(farmDelete.status).toBe(403);

    const cropRead = await request(app)
      .get(`/api/v1/crops/${CROP_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(cropRead.status).toBe(403);

    const cropDelete = await request(app)
      .delete(`/api/v1/crops/${CROP_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(cropDelete.status).toBe(403);

    const imageRead = await request(app)
      .get(`/api/v1/uploads/${IMAGE_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(imageRead.status).toBe(403);

    const imageDelete = await request(app)
      .delete(`/api/v1/uploads/${IMAGE_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(imageDelete.status).toBe(403);

    const predictionRead = await request(app)
      .get(`/api/v1/predictions/${PREDICTION_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(predictionRead.status).toBe(403);

    const predictionDelete = await request(app)
      .delete(`/api/v1/predictions/${PREDICTION_A_ID}`)
      .set("Authorization", `Bearer ${farmerBToken}`);
    expect(predictionDelete.status).toBe(403);
  });

  it("emits audit events for farm creation and deletion", async () => {
    const farmerAToken = makeToken(FARMER_A_ID);
    const auditSpy = vi.spyOn(auditLogService, "recordAuditEvent").mockResolvedValue();

    vi.spyOn(farmRepository, "createFarm").mockResolvedValueOnce(FARM_A);
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(FARM_A);
    vi.spyOn(farmRepository, "deleteFarm").mockResolvedValueOnce(FARM_A);

    const createRes = await request(app)
      .post("/api/v1/farms")
      .set("Authorization", `Bearer ${farmerAToken}`)
      .send({ name: FARM_A.name });
    expect(createRes.status).toBe(201);

    const deleteRes = await request(app)
      .delete(`/api/v1/farms/${FARM_A_ID}`)
      .set("Authorization", `Bearer ${farmerAToken}`);
    expect(deleteRes.status).toBe(200);

    expect(auditSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        actorId: FARMER_A_ID,
        action: "FARM_CREATED",
        resourceType: "FARM",
        resourceId: FARM_A_ID,
      }),
    );
    expect(auditSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        actorId: FARMER_A_ID,
        action: "FARM_DELETED",
        resourceType: "FARM",
        resourceId: FARM_A_ID,
      }),
    );
  });
});
