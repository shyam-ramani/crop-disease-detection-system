-- Phase 2.3: Agricultural Intelligence & Disease Knowledge Base

-- CreateEnum
CREATE TYPE "CausalAgentType" AS ENUM (
    'FUNGAL',
    'BACTERIAL',
    'VIRAL',
    'PEST',
    'ABIOTIC',
    'NUTRIENT',
    'MIXED',
    'HEALTHY'
);

-- AlterTable predictions
ALTER TABLE "predictions"
ADD COLUMN "severity_assessment" JSONB,
ADD COLUMN "farmer_explanation" JSONB;

-- AlterTable recommendations
ALTER TABLE "recommendations"
ADD COLUMN "knowledge_id" UUID,
ADD COLUMN "explanation" TEXT,
ADD COLUMN "action_steps" JSONB,
ADD COLUMN "safety_precautions" JSONB,
ADD COLUMN "source_url" TEXT,
ADD COLUMN "applicable_crop" TEXT,
ADD COLUMN "applicable_disease" TEXT;

-- CreateTable disease_knowledge_base
CREATE TABLE "disease_knowledge_base" (
    "id" UUID NOT NULL,
    "crop" TEXT NOT NULL,
    "disease_key" TEXT NOT NULL,
    "disease_name" TEXT NOT NULL,
    "scientific_name" TEXT,
    "causal_agent_type" "CausalAgentType" NOT NULL,
    "summary" TEXT NOT NULL,
    "symptoms" TEXT[] NOT NULL,
    "affected_plant_parts" TEXT[] NOT NULL,
    "causes" TEXT NOT NULL,
    "favorable_conditions" TEXT NOT NULL,
    "prevention_methods" TEXT[] NOT NULL,
    "inspection_guidance" TEXT[] NOT NULL,
    "treatment_limitations" TEXT[] NOT NULL,
    "is_verified" BOOLEAN NOT NULL DEFAULT false,
    "verified_by" TEXT,
    "last_verified_at" TIMESTAMP(3),
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "disease_knowledge_base_pkey" PRIMARY KEY ("id")
);

-- CreateTable disease_references
CREATE TABLE "disease_references" (
    "id" UUID NOT NULL,
    "disease_knowledge_id" UUID NOT NULL,
    "title" TEXT NOT NULL,
    "organization" TEXT NOT NULL,
    "url" TEXT,
    "published_year" INTEGER,
    "notes" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "disease_references_pkey" PRIMARY KEY ("id")
);

-- CreateTable disease_recommendation_templates
CREATE TABLE "disease_recommendation_templates" (
    "id" UUID NOT NULL,
    "disease_knowledge_id" UUID NOT NULL,
    "title" TEXT NOT NULL,
    "category" "RecommendationCategory" NOT NULL,
    "priority" "RecommendationPriority" NOT NULL DEFAULT 'MEDIUM',
    "explanation" TEXT NOT NULL,
    "action_steps" TEXT[] NOT NULL,
    "safety_precautions" TEXT[] NOT NULL,
    "limitations" TEXT,
    "source_title" TEXT NOT NULL,
    "source_url" TEXT,
    "is_verified" BOOLEAN NOT NULL DEFAULT false,
    "last_verified_at" TIMESTAMP(3),
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "disease_recommendation_templates_pkey" PRIMARY KEY ("id")
);

-- CreateTable regional_disease_guidance
CREATE TABLE "regional_disease_guidance" (
    "id" UUID NOT NULL,
    "disease_knowledge_id" UUID NOT NULL,
    "region" TEXT NOT NULL,
    "season" TEXT,
    "guidance_notes" TEXT NOT NULL,
    "regulatory_note" TEXT,
    "source_title" TEXT NOT NULL,
    "source_url" TEXT,
    "is_verified" BOOLEAN NOT NULL DEFAULT false,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "regional_disease_guidance_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "recommendations_knowledge_id_idx" ON "recommendations"("knowledge_id");

CREATE UNIQUE INDEX "disease_knowledge_base_crop_disease_key_key" ON "disease_knowledge_base"("crop", "disease_key");
CREATE INDEX "disease_knowledge_base_crop_idx" ON "disease_knowledge_base"("crop");
CREATE INDEX "disease_knowledge_base_causal_agent_type_idx" ON "disease_knowledge_base"("causal_agent_type");
CREATE INDEX "disease_knowledge_base_is_verified_idx" ON "disease_knowledge_base"("is_verified");

CREATE INDEX "disease_references_disease_knowledge_id_idx" ON "disease_references"("disease_knowledge_id");
CREATE INDEX "disease_recommendation_templates_disease_knowledge_id_idx" ON "disease_recommendation_templates"("disease_knowledge_id");
CREATE INDEX "disease_recommendation_templates_category_idx" ON "disease_recommendation_templates"("category");

CREATE UNIQUE INDEX "regional_disease_guidance_disease_knowledge_id_region_key" ON "regional_disease_guidance"("disease_knowledge_id", "region");
CREATE INDEX "regional_disease_guidance_region_idx" ON "regional_disease_guidance"("region");

-- AddForeignKey
ALTER TABLE "recommendations"
ADD CONSTRAINT "recommendations_knowledge_id_fkey"
FOREIGN KEY ("knowledge_id") REFERENCES "disease_knowledge_base"("id")
ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "disease_references"
ADD CONSTRAINT "disease_references_disease_knowledge_id_fkey"
FOREIGN KEY ("disease_knowledge_id") REFERENCES "disease_knowledge_base"("id")
ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "disease_recommendation_templates"
ADD CONSTRAINT "disease_recommendation_templates_disease_knowledge_id_fkey"
FOREIGN KEY ("disease_knowledge_id") REFERENCES "disease_knowledge_base"("id")
ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "regional_disease_guidance"
ADD CONSTRAINT "regional_disease_guidance_disease_knowledge_id_fkey"
FOREIGN KEY ("disease_knowledge_id") REFERENCES "disease_knowledge_base"("id")
ON DELETE CASCADE ON UPDATE CASCADE;
