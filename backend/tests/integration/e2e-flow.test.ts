import crypto from "node:crypto";
import { rm } from "node:fs/promises";
import path from "node:path";
import type { Crop, CropImage, Farm, Prisma, RefreshToken } from "@prisma/client";
import request from "supertest";
import { afterAll, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import { env } from "../../src/config/env.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as diseaseKnowledgeRepository from "../../src/repositories/disease-knowledge.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import * as predictionRepository from "../../src/repositories/prediction.repository.js";
import * as userRepository from "../../src/repositories/user.repository.js";

const VALID_PNG = Buffer.from([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d, 0x49, 0x48, 0x44, 0x52,
]);

interface StoredUser extends userRepository.SafeUserWithProfile {
  passwordHash: string;
}

describe("End-to-end farmer journey integration (mocked repositories, live local storage & mock AI)", () => {
  const createdUserIds: string[] = [];

  afterAll(async () => {
    for (const userId of createdUserIds) {
      await rm(path.resolve(env.UPLOAD_DIR, "crops", userId), { recursive: true, force: true });
    }
  });

  it("completes registration, profile, farm, crop, image upload, AI prediction, history, ownership isolation, and logout", async () => {
    const users = new Map<string, StoredUser>();
    const refreshTokens = new Map<string, RefreshToken>();
    const farms = new Map<string, Farm>();
    const crops = new Map<string, Crop>();
    const images = new Map<string, CropImage>();
    const predictions = new Map<string, predictionRepository.PredictionWithRelations>();

    vi.spyOn(userRepository, "findUserByEmail").mockImplementation(async (email) => {
      for (const u of users.values()) {
        if (u.email === email) return u;
      }
      return null;
    });

    vi.spyOn(userRepository, "findUserAuthByEmail").mockImplementation(async (email) => {
      for (const u of users.values()) {
        if (u.email === email) return u;
      }
      return null;
    });

    vi.spyOn(userRepository, "findUserById").mockImplementation(async (id) => {
      return users.get(id) ?? null;
    });

    vi.spyOn(userRepository, "createUserWithProfile").mockImplementation(async (data) => {
      const id = crypto.randomUUID();
      createdUserIds.push(id);
      const now = new Date();
      const user: StoredUser = {
        id,
        email: data.email,
        passwordHash: data.passwordHash,
        role: "FARMER",
        isActive: true,
        isEmailVerified: false,
        lastLoginAt: null,
        createdAt: now,
        updatedAt: now,
        profile: {
          id: crypto.randomUUID(),
          userId: id,
          fullName: data.fullName,
          phone: null,
          preferredLanguage: data.preferredLanguage ?? "en",
          location: null,
          region: null,
          experienceYears: null,
          avatarUrl: null,
          createdAt: now,
          updatedAt: now,
        },
      };
      users.set(id, user);
      return user;
    });

    vi.spyOn(userRepository, "upsertFarmerProfile").mockImplementation(async (userId, data) => {
      const existing = users.get(userId);
      if (!existing || !existing.profile) {
        throw new Error("Missing user for profile update");
      }
      const updatedProfile = {
        ...existing.profile,
        fullName: data.fullName ?? existing.profile.fullName,
        location: data.location !== undefined ? data.location : existing.profile.location,
        region: data.region !== undefined ? data.region : existing.profile.region,
        preferredLanguage: data.preferredLanguage ?? existing.profile.preferredLanguage,
        updatedAt: new Date(),
      };
      existing.profile = updatedProfile;
      return updatedProfile;
    });

    vi.spyOn(userRepository, "createRefreshToken").mockImplementation(async (data) => {
      const record: RefreshToken = {
        id: crypto.randomUUID(),
        userId: data.userId,
        tokenHash: data.tokenHash,
        expiresAt: data.expiresAt,
        revokedAt: null,
        userAgent: data.userAgent ?? null,
        ipAddress: data.ipAddress ?? null,
        createdAt: new Date(),
      };
      refreshTokens.set(data.tokenHash, record);
      return record;
    });

    vi.spyOn(userRepository, "findRefreshTokenByHash").mockImplementation(async (tokenHash) => {
      return refreshTokens.get(tokenHash) ?? null;
    });

    vi.spyOn(userRepository, "revokeRefreshTokenByHash").mockImplementation(async (tokenHash) => {
      const existing = refreshTokens.get(tokenHash);
      if (existing && !existing.revokedAt) {
        existing.revokedAt = new Date();
        return 1;
      }
      return 0;
    });

    vi.spyOn(userRepository, "revokeAllUserRefreshTokens").mockImplementation(async (userId) => {
      let count = 0;
      for (const token of refreshTokens.values()) {
        if (token.userId === userId && !token.revokedAt) {
          token.revokedAt = new Date();
          count += 1;
        }
      }
      return count;
    });

    vi.spyOn(farmRepository, "createFarm").mockImplementation(async (data) => {
      const farm: Farm = {
        id: crypto.randomUUID(),
        ownerId: data.ownerId,
        name: data.name,
        locationName: data.locationName ?? null,
        latitude: data.latitude ?? null,
        longitude: data.longitude ?? null,
        areaHectares: data.areaHectares ?? null,
        soilType: data.soilType ?? null,
        irrigationType: data.irrigationType ?? null,
        notes: data.notes ?? null,
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      farms.set(farm.id, farm);
      return farm;
    });

    vi.spyOn(farmRepository, "findFarmById").mockImplementation(async (id) => {
      return farms.get(id) ?? null;
    });

    vi.spyOn(cropRepository, "createCrop").mockImplementation(async (data) => {
      const crop: Crop = {
        id: crypto.randomUUID(),
        farmId: data.farmId,
        varietyId: data.varietyId ?? null,
        cropName: data.cropName,
        varietyName: data.varietyName ?? null,
        status: data.status ?? "ACTIVE",
        plantedAt: data.plantedAt ?? null,
        expectedHarvestAt: data.expectedHarvestAt ?? null,
        actualHarvestAt: null,
        areaHectares: data.areaHectares ?? null,
        notes: data.notes ?? null,
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      crops.set(crop.id, crop);
      return crop;
    });

    vi.spyOn(cropRepository, "findCropWithFarmById").mockImplementation(async (id) => {
      const crop = crops.get(id);
      if (!crop) return null;
      const farm = farms.get(crop.farmId);
      if (!farm) return null;
      return {
        ...crop,
        farm: { id: farm.id, name: farm.name, ownerId: farm.ownerId },
        variety: null,
      };
    });

    vi.spyOn(predictionRepository, "createCropImage").mockImplementation(async (data) => {
      const img: CropImage = {
        id: crypto.randomUUID(),
        uploadedById: data.uploadedById,
        farmId: data.farmId ?? null,
        cropId: data.cropId ?? null,
        predictionId: data.predictionId ?? null,
        storageProvider: data.storageProvider ?? "LOCAL",
        storageKey: data.storageKey,
        publicUrl: data.publicUrl ?? null,
        originalFilename: data.originalFilename,
        mimeType: data.mimeType,
        sizeBytes: data.sizeBytes,
        width: data.width ?? null,
        height: data.height ?? null,
        checksum: data.checksum ?? null,
        createdAt: new Date(),
      };
      img.publicUrl = `/api/v1/uploads/${img.id}/file`;
      images.set(img.id, img);
      return img;
    });

    vi.spyOn(predictionRepository, "findCropImageById").mockImplementation(async (id) => {
      return images.get(id) ?? null;
    });

    vi.spyOn(predictionRepository, "createPrediction").mockImplementation(async (data) => {
      const predictionId = crypto.randomUUID();
      const now = new Date();
      const attachedImages: CropImage[] = [];
      for (const imageId of data.imageIds ?? []) {
        const img = images.get(imageId);
        if (img) {
          img.predictionId = predictionId;
          attachedImages.push(img);
        }
      }

      const recs = (data.recommendations ?? []).map((rec) => ({
        id: crypto.randomUUID(),
        predictionId,
        knowledgeId: rec.knowledgeId ?? null,
        title: rec.title,
        category: rec.category,
        description: rec.description,
        explanation: rec.explanation ?? null,
        actionSteps: (rec.actionSteps as Prisma.JsonValue) ?? null,
        safetyPrecautions: (rec.safetyPrecautions as Prisma.JsonValue) ?? null,
        priority: rec.priority ?? "MEDIUM",
        isVerified: rec.isVerified ?? true,
        source: rec.source ?? null,
        sourceUrl: rec.sourceUrl ?? null,
        applicableCrop: rec.applicableCrop ?? null,
        applicableDisease: rec.applicableDisease ?? null,
        createdAt: now,
      }));

      const pred: predictionRepository.PredictionWithRelations = {
        id: predictionId,
        farmerId: data.farmerId,
        farmId: data.farmId ?? null,
        cropId: data.cropId ?? null,
        idempotencyKey: data.idempotencyKey ?? null,
        status: data.status ?? "COMPLETED",
        predictedDisease: data.predictedDisease ?? null,
        isHealthy: data.isHealthy ?? null,
        confidence: data.confidence ?? null,
        severity: data.severity ?? null,
        severityAssessment: (data.severityAssessment as Prisma.JsonValue) ?? null,
        farmerExplanation: (data.farmerExplanation as Prisma.JsonValue) ?? null,
        modelName: data.modelName ?? null,
        modelVersion: data.modelVersion ?? null,
        inferenceSource: data.inferenceSource ?? "MOCK",
        rawResponse: (data.rawResponse as Prisma.JsonValue) ?? {},
        processingTimeMs: data.processingTimeMs ?? null,
        errorMessage: data.errorMessage ?? null,
        predictedAt: data.predictedAt ?? now,
        createdAt: now,
        updatedAt: now,
        images: attachedImages,
        recommendations: recs,
      };
      predictions.set(pred.id, pred);
      return pred;
    });

    vi.spyOn(diseaseKnowledgeRepository, "findDiseaseKnowledgeByCropAndKey").mockResolvedValue(
      null,
    );

    vi.spyOn(predictionRepository, "findPredictionById").mockImplementation(async (id) => {
      return predictions.get(id) ?? null;
    });

    vi.spyOn(predictionRepository, "listPredictionsByFarmer").mockImplementation(
      async (farmerId) => {
        const items = [...predictions.values()].filter((p) => p.farmerId === farmerId);
        return { items, total: items.length };
      },
    );

    vi.spyOn(predictionRepository, "getPredictionSummaryStats").mockImplementation(
      async (farmerId) => {
        const items = [...predictions.values()].filter((p) => p.farmerId === farmerId);
        return {
          totalPredictions: items.length,
          healthyCount: items.filter((p) => p.isHealthy === true).length,
          diseasedCount: items.filter((p) => p.isHealthy === false).length,
          highSeverityCount: items.filter((p) => p.severity === "HIGH" || p.severity === "CRITICAL")
            .length,
        };
      },
    );

    // 1. Register Farmer A
    const regARes = await request(app).post("/api/v1/auth/register").send({
      email: "farmer.a@example.com",
      password: "Password123",
      fullName: "Farmer A",
    });
    expect(regARes.status).toBe(201);
    const tokenA: string = regARes.body.data.accessToken;
    const cookieA = regARes.headers["set-cookie"]?.[0] ?? "";
    expect(cookieA).toContain("refreshToken=");

    // 2. Register Farmer B
    const regBRes = await request(app).post("/api/v1/auth/register").send({
      email: "farmer.b@example.com",
      password: "Password123",
      fullName: "Farmer B",
    });
    expect(regBRes.status).toBe(201);
    const tokenB: string = regBRes.body.data.accessToken;

    // 3. Farmer A updates profile
    const profileRes = await request(app)
      .patch("/api/v1/users/profile")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({ location: "Nashik", region: "Maharashtra" });
    expect(profileRes.status).toBe(200);
    expect(profileRes.body.data.user.profile.location).toBe("Nashik");

    // 4. Farmer A creates farm
    const farmRes = await request(app)
      .post("/api/v1/farms")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({ name: "East Cotton Field", soilType: "Black", areaHectares: 3.5 });
    expect(farmRes.status).toBe(201);
    const farmId: string = farmRes.body.data.farm.id;

    // 5. Farmer A registers crop
    const cropRes = await request(app)
      .post("/api/v1/crops")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({ farmId, cropName: "Cotton", status: "ACTIVE" });
    expect(cropRes.status).toBe(201);
    const cropId: string = cropRes.body.data.crop.id;

    // 6. Farmer A uploads valid leaf image
    const uploadRes = await request(app)
      .post("/api/v1/uploads")
      .set("Authorization", `Bearer ${tokenA}`)
      .field("farmId", farmId)
      .field("cropId", cropId)
      .attach("image", VALID_PNG, { filename: "cotton-leaf.png", contentType: "image/png" });
    expect(uploadRes.status).toBe(201);
    const imageId: string = uploadRes.body.data.image.id;

    // 7. Farmer A downloads private image
    const fileRes = await request(app)
      .get(`/api/v1/uploads/${imageId}/file`)
      .set("Authorization", `Bearer ${tokenA}`);
    expect(fileRes.status).toBe(200);
    expect(Buffer.compare(fileRes.body as Buffer, VALID_PNG)).toBe(0);

    // 8. Farmer A runs AI diagnosis & reads history + dashboard KPIs
    const predRes = await request(app)
      .post("/api/v1/predictions")
      .set("Authorization", `Bearer ${tokenA}`)
      .send({ imageId, farmId, cropId, cropName: "Cotton" });
    expect(predRes.status).toBe(201);
    const predictionId: string = predRes.body.data.prediction.id;
    expect(predRes.body.data.prediction.inferenceSource).toBe("MOCK");

    const historyRes = await request(app)
      .get("/api/v1/predictions")
      .set("Authorization", `Bearer ${tokenA}`);
    expect(historyRes.status).toBe(200);
    expect(historyRes.body.data).toHaveLength(1);

    const summaryRes = await request(app)
      .get("/api/v1/predictions/summary")
      .set("Authorization", `Bearer ${tokenA}`);
    expect(summaryRes.status).toBe(200);
    expect(summaryRes.body.data.summary.totalPredictions).toBe(1);

    // 9. Farmer B cannot read Farmer A's farm, crop, image, or prediction
    expect(
      (await request(app).get(`/api/v1/farms/${farmId}`).set("Authorization", `Bearer ${tokenB}`))
        .status,
    ).toBe(403);
    expect(
      (await request(app).get(`/api/v1/crops/${cropId}`).set("Authorization", `Bearer ${tokenB}`))
        .status,
    ).toBe(403);
    expect(
      (
        await request(app)
          .get(`/api/v1/uploads/${imageId}/file`)
          .set("Authorization", `Bearer ${tokenB}`)
      ).status,
    ).toBe(403);
    expect(
      (
        await request(app)
          .get(`/api/v1/predictions/${predictionId}`)
          .set("Authorization", `Bearer ${tokenB}`)
      ).status,
    ).toBe(403);

    // 10. Farmer A refreshes token and logs out cleanly
    const refreshRes = await request(app)
      .post("/api/v1/auth/refresh")
      .set("Origin", "http://localhost:5173")
      .set("Cookie", cookieA);
    expect(refreshRes.status).toBe(200);
    expect(typeof refreshRes.body.data.accessToken).toBe("string");

    const nextCookie = refreshRes.headers["set-cookie"]?.[0] ?? "";
    const logoutRes = await request(app)
      .post("/api/v1/auth/logout")
      .set("Origin", "http://localhost:5173")
      .set("Cookie", nextCookie);
    expect(logoutRes.status).toBe(200);
  });
});
