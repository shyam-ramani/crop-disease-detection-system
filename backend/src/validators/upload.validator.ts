import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

const optionalUuidFromMultipart = z.preprocess(
  (value) => (typeof value === "string" && value.trim() === "" ? undefined : value),
  z.string().uuid("Must be a valid UUID").optional(),
);

export const uploadImageBodySchema = z.object({
  farmId: optionalUuidFromMultipart,
  cropId: optionalUuidFromMultipart,
});

export const listImagesQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  cropId: z.string().uuid("Crop ID must be a valid UUID").optional(),
});

export const imageIdParamsSchema = z.object({
  id: z.string().uuid("Image ID must be a valid UUID"),
});

export type UploadImageInput = z.infer<typeof uploadImageBodySchema>;
export type ListImagesQuery = z.infer<typeof listImagesQuerySchema>;
export type ImageIdParams = z.infer<typeof imageIdParamsSchema>;
