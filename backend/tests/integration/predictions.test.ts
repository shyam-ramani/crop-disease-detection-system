import type { CropImage, Farm } from "@prisma/client";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import * as aiService from "../../src/services/ai.service.js";
import * as storageModule from "../../src/integrations/storage/index.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as diseaseKnowledgeRepository from "../../src/repositories/disease-knowledge.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import { signAccessToken } from "../../src/utils/token.js";
import { plainPng } from "../helpers/images.js";

const VALID_PNG = await plainPng();

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440000";
const OTHER_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
const CROP_ID = "880e8400-e29b-41d4-a716-446655440003";
const IMAGE_ID = "990e8400-e29b-41d4-a716-446655440004";
const PREDICTION_ID = "aa0e8400-e29b-41d4-a716-446655440005";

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

const SAMPLE_IMAGE: CropImage = {
  id: IMAGE_ID,
  uploadedById: OWNER_ID,
  farmId: FARM_ID,
  cropId: CROP_ID,
  predictionId: null,
  storageProvider: "LOCAL",
  storageKey: `crops/${OWNER_ID}/${IMAGE_ID}.png`,
  publicUrl: `/api/v1/uploads/${IMAGE_ID}/file`,
  originalFilename: "tomato-leaf.png",
  mimeType: "image/png",
  sizeBytes: 128,
  width: null,
  height: null,
  checksum: "abcdef1234567890",
  createdAt: new Date("2026-12-18T00:00:00.000Z"),
};

const SAMPLE_PREDICTION: predictionRepository.PredictionWithRelations = {
  id: PREDICTION_ID,
  farmerId: OWNER_ID,
  farmId: FARM_ID,
  cropId: CROP_ID,
  idempotencyKey: null,
  status: "COMPLETED",
  predictedDisease: "Tomato Early Blight (Alternaria solani)",
  isHealthy: false,
  confidence: 0.91,
  severity: "MEDIUM",
  severityAssessment: null,
  farmerExplanation: null,
  modelName: "smart-crop-mock-cnn",
  modelVersion: "1.0.0-mock",
  inferenceSource: "MOCK",
  rawResponse: { mode: "mock" },
  processingTimeMs: 3,
  errorMessage: null,
  predictedAt: new Date("2026-12-19T00:00:00.000Z"),
  createdAt: new Date("2026-12-19T00:00:00.000Z"),
  updatedAt: new Date("2026-12-19T00:00:00.000Z"),
  images: [SAMPLE_IMAGE],
  recommendations: [
    {
      id: "bb0e8400-e29b-41d4-a716-446655440006",
      predictionId: PREDICTION_ID,
      knowledgeId: null,
      title: "Remove infected lower leaves",
      category: "TREATMENT",
      description: "Prune spotted lower foliage.",
      explanation: null,
      actionSteps: null,
      safetyPrecautions: null,
      priority: "HIGH",
      isVerified: true,
      source: "Smart Crop Health Agronomy Guide",
      sourceUrl: null,
      applicableCrop: null,
      applicableDisease: null,
      createdAt: new Date("2026-12-19T00:00:00.000Z"),
    },
  ],
};

function makeToken(id = OWNER_ID) {
  return signAccessToken({ id, email: "farmer@example.com", role: "FARMER" });
}

describe("Prediction & history endpoints integration (mocked repositories/storage)", () => {
  it("GET /api/v1/predictions/ai-status returns active AI provider status", async () => {
    const res = await request(app)
      .get("/api/v1/predictions/ai-status")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({
      configuredProvider: "mock",
      health: {
        available: true,
        provider: "MOCK",
      },
    });
  });

  it("POST /api/v1/predictions runs inference on owned image and persists prediction + recommendations", async () => {
    const prevAdviceFlag = env.ENABLE_BACKEND_DISEASE_ADVICE;
    (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE = true;
    try {
      vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(SAMPLE_IMAGE);
      vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
      vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce({
        id: CROP_ID,
        farmId: FARM_ID,
        varietyId: null,
        cropName: "Tomato",
        varietyName: "Roma",
        status: "ACTIVE",
        plantedAt: null,
        expectedHarvestAt: null,
        actualHarvestAt: null,
        areaHectares: 1,
        notes: null,
        createdAt: new Date(),
        updatedAt: new Date(),
        farm: { id: FARM_ID, ownerId: OWNER_ID, name: "North Valley Farm" },
        variety: null,
      });
      vi.spyOn(storageModule, "getStorageAdapter").mockReturnValueOnce({
        provider: "LOCAL",
        save: vi.fn(),
        read: vi.fn().mockResolvedValueOnce(VALID_PNG),
        delete: vi.fn(),
      });
      vi.spyOn(
        diseaseKnowledgeRepository,
        "findDiseaseKnowledgeByCropAndKey",
      ).mockResolvedValueOnce(null);
      const createSpy = vi
        .spyOn(predictionRepository, "createPrediction")
        .mockResolvedValueOnce(SAMPLE_PREDICTION);

      const res = await request(app)
        .post("/api/v1/predictions")
        .set("Authorization", `Bearer ${makeToken()}`)
        .send({ imageId: IMAGE_ID });

      expect(res.status).toBe(201);
      expect(res.body.data.prediction.id).toBe(PREDICTION_ID);
      expect(res.body.data.prediction.inferenceSource).toBe("MOCK");
      expect(res.body.data.prediction.recommendations).toHaveLength(1);
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          farmerId: OWNER_ID,
          farmId: FARM_ID,
          cropId: CROP_ID,
          imageIds: [IMAGE_ID],
          status: "COMPLETED",
          severity: null,
          severityAssessment: expect.objectContaining({
            status: "UNDETERMINED",
            message: "Severity cannot be reliably determined from the available information.",
          }),
          farmerExplanation: expect.objectContaining({
            doNotDoWithoutExpert: expect.any(Array),
          }),
        }),
      );
    } finally {
      (env as { ENABLE_BACKEND_DISEASE_ADVICE: boolean }).ENABLE_BACKEND_DISEASE_ADVICE =
        prevAdviceFlag;
    }
  });

  it("POST /api/v1/predictions accepts optional fieldEvidence without coupling severity to confidence", async () => {
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(SAMPLE_IMAGE);
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce({
      id: CROP_ID,
      farmId: FARM_ID,
      varietyId: null,
      cropName: "Tomato",
      varietyName: "Roma",
      status: "ACTIVE",
      plantedAt: null,
      expectedHarvestAt: null,
      actualHarvestAt: null,
      areaHectares: 1,
      notes: null,
      createdAt: new Date(),
      updatedAt: new Date(),
      farm: { id: FARM_ID, ownerId: OWNER_ID, name: "North Valley Farm" },
      variety: null,
    });
    vi.spyOn(storageModule, "getStorageAdapter").mockReturnValueOnce({
      provider: "LOCAL",
      save: vi.fn(),
      read: vi.fn().mockResolvedValueOnce(VALID_PNG),
      delete: vi.fn(),
    });
    vi.spyOn(aiService, "runDiseaseInference").mockResolvedValueOnce({
      predictedDisease: "Cotton - Bacterial Blight",
      isHealthy: false,
      confidence: 0.72,
      severity: "MEDIUM",
      modelName: "cotton_efficientnet_b0",
      modelVersion: "1.0.0",
      inferenceSource: "FASTAPI",
      processingTimeMs: 40,
      recommendations: [],
      rawResponse: { crop: "cotton", predicted_class: "bacterial_blight", low_confidence: false },
    });
    vi.spyOn(diseaseKnowledgeRepository, "findDiseaseKnowledgeByCropAndKey").mockResolvedValueOnce(
      null,
    );
    const createSpy = vi
      .spyOn(predictionRepository, "createPrediction")
      .mockResolvedValueOnce(SAMPLE_PREDICTION);

    const res = await request(app)
      .post("/api/v1/predictions")
      .set("Authorization", `Bearer ${makeToken()}`)
      .send({
        imageId: IMAGE_ID,
        cropName: "cotton",
        fieldEvidence: {
          estimatedAffectedLeafPercent: 65,
          fieldSpread: "WIDESPREAD",
          symptomProgression: "ADVANCED",
          systemicSymptomsObserved: true,
        },
      });

    expect(res.status).toBe(201);
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        severity: "CRITICAL",
        severityAssessment: expect.objectContaining({
          status: "ASSESSED",
          canDetermineFieldSeverity: true,
        }),
      }),
    );
  });

  it("POST /api/v1/predictions requires authentication", async () => {
    const res = await request(app).post("/api/v1/predictions").send({ imageId: IMAGE_ID });
    expect(res.status).toBe(401);
  });

  it("POST /api/v1/predictions returns 503 and does not persist when AI service is unavailable", async () => {
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(SAMPLE_IMAGE);
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce({
      id: CROP_ID,
      farmId: FARM_ID,
      varietyId: null,
      cropName: "Cotton",
      varietyName: null,
      status: "ACTIVE",
      plantedAt: null,
      expectedHarvestAt: null,
      actualHarvestAt: null,
      areaHectares: 1,
      notes: null,
      createdAt: new Date(),
      updatedAt: new Date(),
      farm: { id: FARM_ID, ownerId: OWNER_ID, name: "North Valley Farm" },
      variety: null,
    });
    vi.spyOn(storageModule, "getStorageAdapter").mockReturnValueOnce({
      provider: "LOCAL",
      save: vi.fn(),
      read: vi.fn().mockResolvedValueOnce(VALID_PNG),
      delete: vi.fn(),
    });
    const { AppError } = await import("../../src/errors/AppError.js");
    vi.spyOn(aiService, "runDiseaseInference").mockRejectedValueOnce(
      AppError.aiServiceUnavailable("AI inference service is currently unavailable."),
    );
    const createSpy = vi.spyOn(predictionRepository, "createPrediction");

    const res = await request(app)
      .post("/api/v1/predictions")
      .set("Authorization", `Bearer ${makeToken()}`)
      .send({ imageId: IMAGE_ID, cropName: "cotton" });

    expect(res.status).toBe(503);
    expect(res.body.error.code).toBe("SERVICE_UNAVAILABLE");
    expect(createSpy).not.toHaveBeenCalled();
  });

  it("POST /api/v1/predictions rejects using another farmer's uploaded image", async () => {
    vi.spyOn(predictionRepository, "findCropImageById").mockResolvedValueOnce(SAMPLE_IMAGE);

    const res = await request(app)
      .post("/api/v1/predictions")
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`)
      .send({ imageId: IMAGE_ID });

    expect(res.status).toBe(403);
    expect(res.body.error.code).toBe("FORBIDDEN");
  });

  it("GET /api/v1/predictions & /summary return paginated history and dashboard stats", async () => {
    const listSpy = vi
      .spyOn(predictionRepository, "listPredictionsByFarmer")
      .mockResolvedValueOnce({ items: [SAMPLE_PREDICTION], total: 1 });

    const listRes = await request(app)
      .get("/api/v1/predictions?page=1&limit=10&isHealthy=false&search=Blight")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(listRes.status).toBe(200);
    expect(listRes.body.data).toHaveLength(1);
    expect(listRes.body.meta.total).toBe(1);
    expect(listSpy).toHaveBeenCalledWith(OWNER_ID, {
      skip: 0,
      take: 10,
      farmId: undefined,
      cropId: undefined,
      status: undefined,
      isHealthy: false,
      search: "Blight",
    });

    vi.spyOn(predictionRepository, "getPredictionSummaryStats").mockResolvedValueOnce({
      totalPredictions: 5,
      healthyCount: 3,
      diseasedCount: 2,
      highSeverityCount: 1,
    });

    const summaryRes = await request(app)
      .get("/api/v1/predictions/summary")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(summaryRes.status).toBe(200);
    expect(summaryRes.body.data.summary).toEqual({
      totalPredictions: 5,
      healthyCount: 3,
      diseasedCount: 2,
      highSeverityCount: 1,
    });
  });

  it("GET & DELETE /api/v1/predictions/:id enforce ownership", async () => {
    vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValueOnce(SAMPLE_PREDICTION);
    const forbiddenGet = await request(app)
      .get(`/api/v1/predictions/${PREDICTION_ID}`)
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`);
    expect(forbiddenGet.status).toBe(403);

    vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValueOnce(SAMPLE_PREDICTION);
    const okGet = await request(app)
      .get(`/api/v1/predictions/${PREDICTION_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(okGet.status).toBe(200);

    vi.spyOn(predictionRepository, "findPredictionById").mockResolvedValueOnce(SAMPLE_PREDICTION);
    const deleteSpy = vi
      .spyOn(predictionRepository, "deletePrediction")
      .mockResolvedValueOnce(undefined);
    const okDel = await request(app)
      .delete(`/api/v1/predictions/${PREDICTION_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(okDel.status).toBe(200);
    expect(deleteSpy).toHaveBeenCalledWith(PREDICTION_ID);
  });
});
