import type { CausalAgentType, Prisma } from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export const DISEASE_KNOWLEDGE_WITH_RELATIONS = {
  sources: {
    orderBy: { createdAt: "asc" as const },
  },
  recommendations: {
    orderBy: [{ priority: "desc" as const }, { createdAt: "asc" as const }],
  },
  regionalGuidance: {
    orderBy: { region: "asc" as const },
  },
} satisfies Prisma.DiseaseKnowledgeInclude;

export type DiseaseKnowledgeWithRelations = Prisma.DiseaseKnowledgeGetPayload<{
  include: typeof DISEASE_KNOWLEDGE_WITH_RELATIONS;
}>;

export interface ListDiseaseKnowledgeOptions {
  skip?: number;
  take?: number;
  crop?: string;
  causalAgentType?: CausalAgentType;
  verifiedOnly?: boolean;
  search?: string;
}

export async function findDiseaseKnowledgeByCropAndKey(
  crop: string,
  diseaseKey: string,
  db: DbClient = getPrismaClient(),
): Promise<DiseaseKnowledgeWithRelations | null> {
  return db.diseaseKnowledge.findUnique({
    where: {
      crop_diseaseKey: {
        crop: crop.trim().toLowerCase(),
        diseaseKey: diseaseKey.trim().toLowerCase(),
      },
    },
    include: DISEASE_KNOWLEDGE_WITH_RELATIONS,
  });
}

export async function findDiseaseKnowledgeById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<DiseaseKnowledgeWithRelations | null> {
  return db.diseaseKnowledge.findUnique({
    where: { id },
    include: DISEASE_KNOWLEDGE_WITH_RELATIONS,
  });
}

export async function listDiseaseKnowledge(
  options: ListDiseaseKnowledgeOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: DiseaseKnowledgeWithRelations[]; total: number }> {
  const where: Prisma.DiseaseKnowledgeWhereInput = {
    ...(options.crop ? { crop: options.crop.trim().toLowerCase() } : {}),
    ...(options.causalAgentType ? { causalAgentType: options.causalAgentType } : {}),
    ...(options.verifiedOnly !== undefined ? { isVerified: options.verifiedOnly } : {}),
    ...(options.search
      ? {
          OR: [
            { diseaseName: { contains: options.search, mode: "insensitive" } },
            { scientificName: { contains: options.search, mode: "insensitive" } },
            { summary: { contains: options.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.diseaseKnowledge.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: [{ crop: "asc" }, { diseaseName: "asc" }],
      include: DISEASE_KNOWLEDGE_WITH_RELATIONS,
    }),
    db.diseaseKnowledge.count({ where }),
  ]);

  return { items, total };
}
