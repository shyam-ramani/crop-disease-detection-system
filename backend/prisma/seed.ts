import "dotenv/config";
import { PrismaPg } from "@prisma/adapter-pg";
import { CropStatus, PrismaClient, UserRole } from "@prisma/client";
import bcrypt from "bcryptjs";
import { Pool } from "pg";
import { logger } from "../src/config/logger.js";
import { seedDiseaseKnowledge } from "./knowledge-seed.js";

const BCRYPT_ROUNDS = 10;
const DEFAULT_DEMO_EMAIL = "farmer@smartcrop.local";

interface CropVarietySeed {
  name: string;
  scientificName: string;
  category: string;
  defaultGrowingDays: number;
  description: string;
}

const CROP_VARIETIES: CropVarietySeed[] = [
  {
    name: "Tomato",
    scientificName: "Solanum lycopersicum",
    category: "Vegetable",
    defaultGrowingDays: 75,
    description: "Warm-season fruiting vegetable susceptible to early and late blight.",
  },
  {
    name: "Potato",
    scientificName: "Solanum tuberosum",
    category: "Tuber",
    defaultGrowingDays: 100,
    description: "Cool-season tuber crop monitored for leaf blight and fungal stress.",
  },
  {
    name: "Rice",
    scientificName: "Oryza sativa",
    category: "Cereal",
    defaultGrowingDays: 120,
    description: "Staple grain crop monitored for blast, bacterial blight, and brown spot.",
  },
  {
    name: "Wheat",
    scientificName: "Triticum aestivum",
    category: "Cereal",
    defaultGrowingDays: 130,
    description: "Cereal grain crop monitored for rust and powdery mildew.",
  },
  {
    name: "Maize",
    scientificName: "Zea mays",
    category: "Cereal",
    defaultGrowingDays: 95,
    description: "Row grain crop monitored for northern leaf blight and common rust.",
  },
  {
    name: "Cotton",
    scientificName: "Gossypium hirsutum",
    category: "Fiber",
    defaultGrowingDays: 160,
    description: "Commercial fiber crop monitored for bacterial blight, boll rot, and leaf curl.",
  },
  {
    name: "Groundnut",
    scientificName: "Arachis hypogaea",
    category: "Legume",
    defaultGrowingDays: 115,
    description: "Oilseed legume crop monitored for leaf spot, rust, and bud necrosis.",
  },
];

export async function runSeed(prisma: PrismaClient): Promise<void> {
  if (process.env.NODE_ENV === "production") {
    throw new Error("Database seed is disabled in production environments");
  }

  for (const variety of CROP_VARIETIES) {
    await prisma.cropVariety.upsert({
      where: { name: variety.name },
      update: {
        scientificName: variety.scientificName,
        category: variety.category,
        defaultGrowingDays: variety.defaultGrowingDays,
        description: variety.description,
      },
      create: variety,
    });
  }

  const demoEmail = process.env.SEED_DEMO_EMAIL ?? DEFAULT_DEMO_EMAIL;
  const demoPassword = process.env.SEED_DEMO_PASSWORD ?? "DemoFarmer@123";
  const passwordHash = await bcrypt.hash(demoPassword, BCRYPT_ROUNDS);

  const demoUser = await prisma.user.upsert({
    where: { email: demoEmail },
    update: {},
    create: {
      email: demoEmail,
      passwordHash,
      role: UserRole.FARMER,
      isActive: true,
      isEmailVerified: true,
      profile: {
        create: {
          fullName: "Demo Farmer",
          preferredLanguage: "en",
          location: "Green Valley",
          region: "Demo Region",
          experienceYears: 5,
        },
      },
    },
  });

  const existingFarm = await prisma.farm.findFirst({
    where: {
      ownerId: demoUser.id,
      name: "North Demo Farm",
    },
  });

  const demoFarm =
    existingFarm ??
    (await prisma.farm.create({
      data: {
        ownerId: demoUser.id,
        name: "North Demo Farm",
        locationName: "Green Valley Plot A",
        areaHectares: 4.5,
        soilType: "Loamy",
        irrigationType: "Drip",
        notes: "Seeded sample farm for local development.",
      },
    }));

  const tomatoVariety = await prisma.cropVariety.findUnique({
    where: { name: "Tomato" },
  });

  const existingCrop = await prisma.crop.findFirst({
    where: {
      farmId: demoFarm.id,
      cropName: "Tomato",
    },
  });

  if (!existingCrop) {
    await prisma.crop.create({
      data: {
        farmId: demoFarm.id,
        varietyId: tomatoVariety?.id ?? null,
        cropName: "Tomato",
        varietyName: "Roma",
        status: CropStatus.ACTIVE,
        plantedAt: new Date(),
        areaHectares: 1.5,
        notes: "Initial seeded cultivation cycle.",
      },
    });
  }

  const knowledgeCount = await seedDiseaseKnowledge(prisma);

  logger.info(
    {
      varietiesCount: CROP_VARIETIES.length,
      knowledgeCount,
      demoUserId: demoUser.id,
      demoFarmId: demoFarm.id,
    },
    "Database seed completed successfully",
  );
}

async function main(): Promise<void> {
  const databaseUrl = process.env.DATABASE_URL;
  if (!databaseUrl) {
    throw new Error("DATABASE_URL is required to run prisma/seed.ts");
  }

  const pool = new Pool({ connectionString: databaseUrl });
  const adapter = new PrismaPg(pool);
  const prisma = new PrismaClient({ adapter });

  try {
    await runSeed(prisma);
  } finally {
    await prisma.$disconnect();
    await pool.end();
  }
}

const isDirectExecution =
  typeof process.argv[1] === "string" && process.argv[1].endsWith("seed.ts");

if (isDirectExecution) {
  main().catch((error: unknown) => {
    logger.error({ err: error }, "Database seed failed");
    process.exit(1);
  });
}
