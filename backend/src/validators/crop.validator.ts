import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

export const cropStatusSchema = z.enum(["PLANNED", "ACTIVE", "HARVESTED", "FAILED"]);

const optionalNullableString = (min: number, max: number, label: string) =>
  z
    .union([
      z
        .string()
        .trim()
        .min(min, `${label} must be at least ${min} characters`)
        .max(max, `${label} must not exceed ${max} characters`),
      z.null(),
    ])
    .optional();

const optionalNullableDate = z.union([z.coerce.date(), z.null()]).optional();

export const createCropBodySchema = z
  .object({
    farmId: z.string().uuid("Farm ID must be a valid UUID"),
    varietyId: z.union([z.string().uuid("Variety ID must be a valid UUID"), z.null()]).optional(),
    cropName: z
      .string()
      .trim()
      .min(2, "Crop name must be at least 2 characters")
      .max(120, "Crop name must not exceed 120 characters"),
    varietyName: optionalNullableString(1, 120, "Variety name"),
    status: cropStatusSchema.default("ACTIVE"),
    plantedAt: optionalNullableDate,
    expectedHarvestAt: optionalNullableDate,
    areaHectares: z
      .union([z.coerce.number().positive("Area must be greater than 0").max(1_000_000), z.null()])
      .optional(),
    notes: z.union([z.string().trim().max(2000), z.null()]).optional(),
  })
  .refine(
    (data) => {
      if (data.plantedAt instanceof Date && data.expectedHarvestAt instanceof Date) {
        return data.expectedHarvestAt.getTime() >= data.plantedAt.getTime();
      }
      return true;
    },
    {
      message: "Expected harvest date cannot be earlier than planted date",
      path: ["expectedHarvestAt"],
    },
  );

export const updateCropBodySchema = z
  .object({
    varietyId: z.union([z.string().uuid("Variety ID must be a valid UUID"), z.null()]).optional(),
    cropName: z
      .string()
      .trim()
      .min(2, "Crop name must be at least 2 characters")
      .max(120, "Crop name must not exceed 120 characters")
      .optional(),
    varietyName: optionalNullableString(1, 120, "Variety name"),
    status: cropStatusSchema.optional(),
    plantedAt: optionalNullableDate,
    expectedHarvestAt: optionalNullableDate,
    actualHarvestAt: optionalNullableDate,
    areaHectares: z
      .union([z.coerce.number().positive("Area must be greater than 0").max(1_000_000), z.null()])
      .optional(),
    notes: z.union([z.string().trim().max(2000), z.null()]).optional(),
  })
  .refine((data) => Object.values(data).some((value) => value !== undefined), {
    message: "At least one crop field must be provided for update",
  })
  .refine(
    (data) => {
      if (data.plantedAt instanceof Date && data.expectedHarvestAt instanceof Date) {
        return data.expectedHarvestAt.getTime() >= data.plantedAt.getTime();
      }
      return true;
    },
    {
      message: "Expected harvest date cannot be earlier than planted date",
      path: ["expectedHarvestAt"],
    },
  )
  .refine(
    (data) => {
      if (data.plantedAt instanceof Date && data.actualHarvestAt instanceof Date) {
        return data.actualHarvestAt.getTime() >= data.plantedAt.getTime();
      }
      return true;
    },
    {
      message: "Actual harvest date cannot be earlier than planted date",
      path: ["actualHarvestAt"],
    },
  );

export const listCropsQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  status: cropStatusSchema.optional(),
  search: z.string().trim().min(1).max(100).optional(),
});

export const cropIdParamsSchema = z.object({
  id: z.string().uuid("Crop ID must be a valid UUID"),
});

export type CreateCropInput = z.infer<typeof createCropBodySchema>;
export type UpdateCropInput = z.infer<typeof updateCropBodySchema>;
export type ListCropsQuery = z.infer<typeof listCropsQuerySchema>;
export type CropIdParams = z.infer<typeof cropIdParamsSchema>;
