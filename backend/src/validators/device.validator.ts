import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

const optionalBooleanQuery = z.preprocess((value) => {
  if (value === undefined || value === "") {
    return undefined;
  }
  if (typeof value === "boolean") {
    return value;
  }
  if (typeof value === "string") {
    const normalized = value.trim().toLowerCase();
    if (normalized === "true") {
      return true;
    }
    if (normalized === "false") {
      return false;
    }
  }
  return value;
}, z.boolean().optional());

export const deviceKindSchema = z.enum(["VIRTUAL", "PHYSICAL"]);
export const iotDeviceStatusSchema = z.enum([
  "PROVISIONED",
  "ONLINE",
  "OFFLINE",
  "MAINTENANCE",
  "DEACTIVATED",
]);
export const mutableDeviceStatusSchema = z.enum([
  "PROVISIONED",
  "ONLINE",
  "OFFLINE",
  "MAINTENANCE",
]);
export const sensorTypeSchema = z.enum([
  "TEMPERATURE",
  "HUMIDITY",
  "SOIL_MOISTURE",
  "SOIL_TEMPERATURE",
  "SOIL_PH",
  "LIGHT_INTENSITY",
  "LEAF_WETNESS",
  "RAINFALL",
]);

export const sensorConfigInputSchema = z
  .object({
    sensorType: sensorTypeSchema,
    unit: z.string().trim().min(1).max(20).optional(),
    label: z.string().trim().min(1).max(80).optional(),
    calibrationOffset: z.number().finite().min(-1000).max(1000).optional(),
    minThreshold: z.number().finite().optional(),
    maxThreshold: z.number().finite().optional(),
    isActive: z.boolean().optional(),
  })
  .refine(
    (data) =>
      data.minThreshold === undefined ||
      data.maxThreshold === undefined ||
      data.minThreshold <= data.maxThreshold,
    {
      message: "minThreshold must be less than or equal to maxThreshold",
      path: ["minThreshold"],
    },
  );

export const registerDeviceBodySchema = z.object({
  farmId: z.string().uuid("Farm ID must be a valid UUID"),
  name: z
    .string()
    .trim()
    .min(2, "Device name must be at least 2 characters")
    .max(100, "Device name must not exceed 100 characters"),
  deviceType: deviceKindSchema.default("VIRTUAL"),
  firmwareVersion: z.string().trim().min(1).max(40).optional(),
  hardwareModel: z.string().trim().min(1).max(80).optional(),
  serialNumber: z.string().trim().min(1).max(80).optional(),
  credentialLabel: z.string().trim().min(1).max(80).optional(),
  metadata: z
    .record(z.string().max(64), z.union([z.string().max(256), z.number(), z.boolean()]))
    .optional(),
  sensors: z
    .array(sensorConfigInputSchema)
    .max(16, "At most 16 sensors can be configured in a single request")
    .optional(),
});

export const listDevicesQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  status: iotDeviceStatusSchema.optional(),
  deviceType: deviceKindSchema.optional(),
  isActive: optionalBooleanQuery,
  search: z.string().trim().min(1).max(100).optional(),
});

export const updateDeviceBodySchema = z
  .object({
    name: z.string().trim().min(2).max(100).optional(),
    firmwareVersion: z.string().trim().min(1).max(40).nullable().optional(),
    hardwareModel: z.string().trim().min(1).max(80).nullable().optional(),
    serialNumber: z.string().trim().min(1).max(80).nullable().optional(),
    status: mutableDeviceStatusSchema.optional(),
    metadata: z
      .record(z.string().max(64), z.union([z.string().max(256), z.number(), z.boolean()]))
      .nullable()
      .optional(),
  })
  .refine((data) => Object.keys(data).length > 0, {
    message: "At least one field must be provided for update",
  });

export const configureSensorsBodySchema = z.object({
  sensors: z
    .array(sensorConfigInputSchema)
    .min(1, "At least one sensor configuration is required")
    .max(16, "At most 16 sensors can be configured in a single request"),
});

export const rotateCredentialBodySchema = z.object({
  label: z.string().trim().min(1).max(80).optional(),
  expiresInDays: z.coerce.number().int().min(1).max(3650).optional(),
});

export const heartbeatBodySchema = z.object({
  firmwareVersion: z.string().trim().min(1).max(40).optional(),
});

export const deviceIdParamsSchema = z.object({
  id: z.string().uuid("Device ID must be a valid UUID"),
});

export const credentialIdParamsSchema = z.object({
  id: z.string().uuid("Device ID must be a valid UUID"),
  credentialId: z.string().uuid("Credential ID must be a valid UUID"),
});

export type RegisterDeviceInput = z.infer<typeof registerDeviceBodySchema>;
export type ListDevicesQuery = z.infer<typeof listDevicesQuerySchema>;
export type UpdateDeviceInput = z.infer<typeof updateDeviceBodySchema>;
export type SensorConfigInput = z.infer<typeof sensorConfigInputSchema>;
export type ConfigureSensorsInput = z.infer<typeof configureSensorsBodySchema>;
export type RotateCredentialInput = z.infer<typeof rotateCredentialBodySchema>;
export type HeartbeatInput = z.infer<typeof heartbeatBodySchema>;
export type DeviceIdParams = z.infer<typeof deviceIdParamsSchema>;
export type CredentialIdParams = z.infer<typeof credentialIdParamsSchema>;
