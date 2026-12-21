import type { PrismaClient } from "@prisma/client";
import { afterEach, describe, expect, it, vi } from "vitest";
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

  it("upserts crop varieties and demo farmer data idempotently (mocked Prisma)", async () => {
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
    };

    await runSeed(mockPrisma as unknown as PrismaClient);

    expect(mockPrisma.cropVariety.upsert).toHaveBeenCalledTimes(7);
    expect(mockPrisma.user.upsert).toHaveBeenCalledTimes(1);
    expect(mockPrisma.farm.create).toHaveBeenCalledTimes(1);
    expect(mockPrisma.crop.create).toHaveBeenCalledTimes(1);
  });
});
