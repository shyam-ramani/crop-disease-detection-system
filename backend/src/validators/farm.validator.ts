import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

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

const farmFieldsShape = {
  name: z
    .string()
    .trim()
    .min(2, "Farm name must be at least 2 characters")
    .max(120, "Farm name must not exceed 120 characters"),
  locationName: optionalNullableString(2, 200, "Location name"),
  latitude: z.union([z.coerce.number().min(-90).max(90), z.null()]).optional(),
  longitude: z.union([z.coerce.number().min(-180).max(180), z.null()]).optional(),
  areaHectares: z
    .union([z.coerce.number().positive("Area must be greater than 0").max(1_000_000), z.null()])
    .optional(),
  soilType: optionalNullableString(2, 80, "Soil type"),
  irrigationType: optionalNullableString(2, 80, "Irrigation type"),
  notes: z.union([z.string().trim().max(2000), z.null()]).optional(),
};

function hasPairedCoordinates(data: {
  latitude?: number | null;
  longitude?: number | null;
}): boolean {
  const hasLat = typeof data.latitude === "number";
  const hasLon = typeof data.longitude === "number";
  return hasLat === hasLon;
}

export const createFarmBodySchema = z.object(farmFieldsShape).refine(hasPairedCoordinates, {
  message: "Both latitude and longitude must be provided together",
  path: ["latitude"],
});

export const updateFarmBodySchema = z
  .object({
    ...farmFieldsShape,
    name: farmFieldsShape.name.optional(),
  })
  .refine((data) => Object.values(data).some((value) => value !== undefined), {
    message: "At least one farm field must be provided for update",
  })
  .refine(
    (data) => {
      if (data.latitude === undefined && data.longitude === undefined) {
        return true;
      }
      if (data.latitude === null && data.longitude === null) {
        return true;
      }
      return typeof data.latitude === "number" && typeof data.longitude === "number";
    },
    {
      message: "Both latitude and longitude must be updated or cleared together",
      path: ["latitude"],
    },
  );

export const listFarmsQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  search: z.string().trim().min(1).max(100).optional(),
  soilType: z.string().trim().min(1).max(80).optional(),
  irrigationType: z.string().trim().min(1).max(80).optional(),
});

export const farmIdParamsSchema = z.object({
  id: z.string().uuid("Farm ID must be a valid UUID"),
});

export type CreateFarmInput = z.infer<typeof createFarmBodySchema>;
export type UpdateFarmInput = z.infer<typeof updateFarmBodySchema>;
export type ListFarmsQuery = z.infer<typeof listFarmsQuerySchema>;
export type FarmIdParams = z.infer<typeof farmIdParamsSchema>;
