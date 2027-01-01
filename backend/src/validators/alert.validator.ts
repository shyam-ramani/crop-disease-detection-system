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
    if (normalized === "true") return true;
    if (normalized === "false") return false;
  }
  return value;
}, z.boolean().optional());

export const alertTypeSchema = z.enum([
  "DEVICE_OFFLINE",
  "DEVICE_RECONNECTED",
  "MISSING_TELEMETRY",
  "SENSOR_MALFUNCTION",
  "ENVIRONMENTAL_RISK",
  "SYSTEM_NOTIFICATION",
]);

export const alertSeveritySchema = z.enum(["INFO", "WARNING", "CRITICAL"]);

export const listAlertsQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  cursor: z.string().uuid("Cursor must be a valid alert UUID").optional(),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  deviceId: z.string().uuid("Device ID must be a valid UUID").optional(),
  alertType: alertTypeSchema.optional(),
  severity: alertSeveritySchema.optional(),
  isRead: optionalBooleanQuery,
  isAcknowledged: optionalBooleanQuery,
  isResolved: optionalBooleanQuery,
});

export const alertIdParamsSchema = z.object({
  id: z.string().uuid("Alert ID must be a valid UUID"),
});

export const updateNotificationPreferencesBodySchema = z
  .object({
    inAppEnabled: z.boolean().optional(),
    emailEnabled: z.boolean().optional(),
    pushEnabled: z.boolean().optional(),
    offlineAlerts: z.boolean().optional(),
    missingTelemetryAlerts: z.boolean().optional(),
    malfunctionAlerts: z.boolean().optional(),
    environmentalRiskAlerts: z.boolean().optional(),
    cooldownMinutes: z.coerce.number().int().min(5).max(1440).optional(),
  })
  .refine((data) => Object.keys(data).length > 0, {
    message: "At least one preference setting must be provided",
  });

export const assessFarmEnvironmentBodySchema = z.object({
  farmId: z.string().uuid("Farm ID must be a valid UUID"),
  crop: z.enum(["cotton", "groundnut"]),
  deviceId: z.string().uuid("Device ID must be a valid UUID").optional(),
});

export type ListAlertsQuery = z.infer<typeof listAlertsQuerySchema>;
export type AlertIdParams = z.infer<typeof alertIdParamsSchema>;
export type UpdateNotificationPreferencesInput = z.infer<
  typeof updateNotificationPreferencesBodySchema
>;
export type AssessFarmEnvironmentInput = z.infer<typeof assessFarmEnvironmentBodySchema>;
