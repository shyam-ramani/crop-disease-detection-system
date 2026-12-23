import type { PrismaClient } from "@prisma/client";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DISEASE_KNOWLEDGE_SEED } from "../../prisma/knowledge-seed.js";
import { runSeed } from "../../prisma/seed.js";

describe("Database seed script", () => {
  const originalEnv = process.env.NODE_ENV;

  afterEach(() => {
    process.env.NODE_ENV = originalEnv;
  });

  it("refuses to run in production environment", async () => {
    process.env.NODE_ENV = "production";
    await expect(runSeed({} as PrismaClient)).rejects.toThrowError(/disabled in production/);
  });

  it("upserts crop varieties, disease knowledge base, and demo farmer data idempotently (mocked Prisma)", async () => {
    process.env.NODE_ENV = "test";

    const mockPrisma = {
      cropVariety: {
        upsert: vi.fn().mockResolvedValue({ id: "var-tomato", name: "Tomato" }),
        findUnique: vi.fn().mockResolvedValue({ id: "var-tomato", name: "Tomato" }),
      },
      user: {
        upsert: vi.fn().mockResolvedValue({ id: "user-demo" }),
      },
      farm: {
        findFirst: vi.fn().mockResolvedValue(null),
        create: vi.fn().mockResolvedValue({ id: "farm-demo" }),
      },
      crop: {
        findFirst: vi.fn().mockResolvedValue(null),
        create: vi.fn().mockResolvedValue({ id: "crop-demo" }),
      },
      diseaseKnowledge: {
        upsert: vi.fn().mockResolvedValue({ id: "kb-1" }),
      },
      diseaseReference: {
        deleteMany: vi.fn().mockResolvedValue({ count: 0 }),
        createMany: vi.fn().mockResolvedValue({ count: 1 }),
      },
      diseaseRecommendationTemplate: {
        deleteMany: vi.fn().mockResolvedValue({ count: 0 }),
        createMany: vi.fn().mockResolvedValue({ count: 1 }),
      },
      regionalDiseaseGuidance: {
        upsert: vi.fn().mockResolvedValue({ id: "reg-1" }),
      },
    };

    await runSeed(mockPrisma as unknown as PrismaClient);

    expect(mockPrisma.cropVariety.upsert).toHaveBeenCalledTimes(7);
    expect(mockPrisma.user.upsert).toHaveBeenCalledTimes(1);
    expect(mockPrisma.farm.create).toHaveBeenCalledTimes(1);
    expect(mockPrisma.crop.create).toHaveBeenCalledTimes(1);
    expect(mockPrisma.diseaseKnowledge.upsert).toHaveBeenCalledTimes(DISEASE_KNOWLEDGE_SEED.length);
  });

  it("seeds all Cotton (10) and Groundnut (8) disease classes without fabricated dosages or unverified mixed classes", () => {
    const cottonKeys = DISEASE_KNOWLEDGE_SEED.filter((e) => e.crop === "cotton").map(
      (e) => e.diseaseKey,
    );
    const groundnutKeys = DISEASE_KNOWLEDGE_SEED.filter((e) => e.crop === "groundnut").map(
      (e) => e.diseaseKey,
    );

    expect(cottonKeys).toHaveLength(10);
    expect(groundnutKeys).toHaveLength(8);

    const dosagePattern = /\b\d+(?:\.\d+)?\s*(?:ml|g|kg)\s*\/\s*(?:l|acre|ha|kg)\b/i;

    for (const entry of DISEASE_KNOWLEDGE_SEED) {
      if (entry.causalAgentType === "MIXED") {
        expect(entry.isVerified).toBe(false);
        expect(entry.recommendations).toHaveLength(0);
      }

      if (entry.isVerified) {
        expect(entry.sources.length).toBeGreaterThan(0);
        expect(entry.recommendations.length).toBeGreaterThan(0);
      }

      for (const rec of entry.recommendations) {
        expect(rec.sourceTitle.length).toBeGreaterThan(0);
        expect(rec.safetyPrecautions.length).toBeGreaterThan(0);
        for (const step of rec.actionSteps) {
          expect(dosagePattern.test(step)).toBe(false);
        }
      }
    }
  });
});
