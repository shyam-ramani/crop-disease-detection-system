import type { PrismaClient } from "@prisma/client";
import { describe, expect, it, vi } from "vitest";
import { listCropsByFarm, listCropVarieties } from "../../src/repositories/crop.repository.js";
import {
  DISEASE_KNOWLEDGE_WITH_RELATIONS,
  findDiseaseKnowledgeByCropAndKey,
  listDiseaseKnowledge,
} from "../../src/repositories/disease-knowledge.repository.js";
import { findFarmByIdAndOwner, listFarmsByOwner } from "../../src/repositories/farm.repository.js";
import {
  createPrediction,
  listPredictionsByFarmer,
} from "../../src/repositories/prediction.repository.js";
import {
  createUserWithProfile,
  findUserByEmail,
  revokeAllUserRefreshTokens,
  SAFE_USER_SELECT,
} from "../../src/repositories/user.repository.js";

function createMockDb() {
  return {
    user: {
      findUnique: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
    },
    farmerProfile: {
      upsert: vi.fn(),
    },
    refreshToken: {
      create: vi.fn(),
      findUnique: vi.fn(),
      updateMany: vi.fn(),
    },
    farm: {
      create: vi.fn(),
      findUnique: vi.fn(),
      findFirst: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
      update: vi.fn(),
      delete: vi.fn(),
    },
    cropVariety: {
      findMany: vi.fn(),
      findUnique: vi.fn(),
    },
    crop: {
      create: vi.fn(),
      findUnique: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
      update: vi.fn(),
      delete: vi.fn(),
    },
    cropImage: {
      create: vi.fn(),
      findUnique: vi.fn(),
    },
    diseaseKnowledge: {
      findUnique: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
    },
    prediction: {
      create: vi.fn(),
      findUnique: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
    },
  };
}

describe("Prisma repository layer (mocked PrismaClient)", () => {
  it("normalizes email and omits passwordHash via SAFE_USER_SELECT", async () => {
    const mockDb = createMockDb();
    mockDb.user.findUnique.mockResolvedValueOnce(null);

    await findUserByEmail("Farmer@Example.COM", mockDb as unknown as PrismaClient);

    expect(mockDb.user.findUnique).toHaveBeenCalledWith({
      where: { email: "farmer@example.com" },
      select: SAFE_USER_SELECT,
    });
    expect("passwordHash" in SAFE_USER_SELECT).toBe(false);
  });

  it("creates user with nested farmer profile and normalized email", async () => {
    const mockDb = createMockDb();
    mockDb.user.create.mockResolvedValueOnce({ id: "user-1" });

    await createUserWithProfile(
      {
        email: "Alice@Farm.org",
        passwordHash: "hashed",
        fullName: "Alice Farmer",
        preferredLanguage: "hi",
      },
      mockDb as unknown as PrismaClient,
    );

    expect(mockDb.user.create).toHaveBeenCalledWith({
      data: {
        email: "alice@farm.org",
        passwordHash: "hashed",
        role: "FARMER",
        profile: {
          create: {
            fullName: "Alice Farmer",
            preferredLanguage: "hi",
          },
        },
      },
      select: SAFE_USER_SELECT,
    });
  });

  it("revokes all active refresh tokens for a user", async () => {
    const mockDb = createMockDb();
    mockDb.refreshToken.updateMany.mockResolvedValueOnce({ count: 3 });

    const count = await revokeAllUserRefreshTokens("user-1", mockDb as unknown as PrismaClient);
    expect(count).toBe(3);
    expect(mockDb.refreshToken.updateMany).toHaveBeenCalledWith({
      where: { userId: "user-1", revokedAt: null },
      data: { revokedAt: expect.any(Date) },
    });
  });

  it("scopes farm queries by ownerId and supports pagination/search", async () => {
    const mockDb = createMockDb();
    mockDb.farm.findFirst.mockResolvedValueOnce({ id: "farm-1", ownerId: "user-1" });
    mockDb.farm.findMany.mockResolvedValueOnce([{ id: "farm-1" }]);
    mockDb.farm.count.mockResolvedValueOnce(1);

    await findFarmByIdAndOwner("farm-1", "user-1", mockDb as unknown as PrismaClient);
    expect(mockDb.farm.findFirst).toHaveBeenCalledWith({
      where: { id: "farm-1", ownerId: "user-1" },
    });

    const listResult = await listFarmsByOwner(
      "user-1",
      { skip: 10, take: 5, search: "north" },
      mockDb as unknown as PrismaClient,
    );
    expect(listResult).toEqual({ items: [{ id: "farm-1" }], total: 1 });
    expect(mockDb.farm.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        skip: 10,
        take: 5,
        orderBy: { createdAt: "desc" },
      }),
    );
  });

  it("lists crop varieties and farm crops filtered by status", async () => {
    const mockDb = createMockDb();
    mockDb.cropVariety.findMany.mockResolvedValueOnce([{ name: "Tomato" }]);
    mockDb.crop.findMany.mockResolvedValueOnce([{ id: "crop-1" }]);
    mockDb.crop.count.mockResolvedValueOnce(1);

    const varieties = await listCropVarieties(mockDb as unknown as PrismaClient);
    expect(varieties).toEqual([{ name: "Tomato" }]);

    const cropsResult = await listCropsByFarm(
      "farm-1",
      { status: "ACTIVE", skip: 0, take: 10 },
      mockDb as unknown as PrismaClient,
    );
    expect(cropsResult).toEqual({ items: [{ id: "crop-1" }], total: 1 });
    expect(mockDb.crop.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { farmId: "farm-1", status: "ACTIVE" },
      }),
    );
  });

  it("creates predictions with nested recommendations and lists farmer history", async () => {
    const mockDb = createMockDb();
    mockDb.prediction.create.mockResolvedValueOnce({ id: "pred-1" });
    mockDb.prediction.findMany.mockResolvedValueOnce([{ id: "pred-1" }]);
    mockDb.prediction.count.mockResolvedValueOnce(1);

    await createPrediction(
      {
        farmerId: "user-1",
        farmId: "farm-1",
        status: "COMPLETED",
        predictedDisease: "Tomato Late Blight",
        confidence: 0.94,
        recommendations: [
          {
            title: "Apply copper fungicide",
            category: "TREATMENT",
            description: "Spray affected foliage early morning.",
            priority: "HIGH",
          },
        ],
      },
      mockDb as unknown as PrismaClient,
    );

    expect(mockDb.prediction.create).toHaveBeenCalledWith(
      expect.objectContaining({
        data: expect.objectContaining({
          farmerId: "user-1",
          predictedDisease: "Tomato Late Blight",
          recommendations: {
            create: expect.arrayContaining([
              expect.objectContaining({ title: "Apply copper fungicide" }),
            ]),
          },
        }),
      }),
    );

    const history = await listPredictionsByFarmer(
      "user-1",
      { farmId: "farm-1", status: "COMPLETED" },
      mockDb as unknown as PrismaClient,
    );
    expect(history).toEqual({ items: [{ id: "pred-1" }], total: 1 });
  });

  it("queries disease knowledge base by normalized crop/key and filters catalog", async () => {
    const mockDb = createMockDb();
    mockDb.diseaseKnowledge.findUnique.mockResolvedValueOnce({ id: "kb-cotton-blight" });
    mockDb.diseaseKnowledge.findMany.mockResolvedValueOnce([{ id: "kb-cotton-blight" }]);
    mockDb.diseaseKnowledge.count.mockResolvedValueOnce(1);

    const record = await findDiseaseKnowledgeByCropAndKey(
      " Cotton ",
      " Bacterial_Blight ",
      mockDb as unknown as PrismaClient,
    );
    expect(record).toEqual({ id: "kb-cotton-blight" });
    expect(mockDb.diseaseKnowledge.findUnique).toHaveBeenCalledWith({
      where: {
        crop_diseaseKey: {
          crop: "cotton",
          diseaseKey: "bacterial_blight",
        },
      },
      include: DISEASE_KNOWLEDGE_WITH_RELATIONS,
    });

    const listResult = await listDiseaseKnowledge(
      { crop: "GROUNDNUT", verifiedOnly: true, causalAgentType: "FUNGAL", search: "leaf spot" },
      mockDb as unknown as PrismaClient,
    );
    expect(listResult).toEqual({ items: [{ id: "kb-cotton-blight" }], total: 1 });
    expect(mockDb.diseaseKnowledge.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: expect.objectContaining({
          crop: "groundnut",
          isVerified: true,
          causalAgentType: "FUNGAL",
        }),
        include: DISEASE_KNOWLEDGE_WITH_RELATIONS,
      }),
    );
  });
});
