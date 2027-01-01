import type { SensorType } from "@prisma/client";
import { z } from "zod";
import { DEFAULT_PAGE, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE } from "../constants/index.js";

export const TELEMETRY_READING_TO_SENSOR_TYPE: Record<string, SensorType> = {
  temperature: "TEMPERATURE",
  humidity: "HUMIDITY",
  soilMoisture: "SOIL_MOISTURE",
  soilTemperature: "SOIL_TEMPERATURE",
  lightIntensity: "LIGHT_INTENSITY",
  leafWetness: "LEAF_WETNESS",
};

export const SENSOR_STALE_MINUTES: Record<SensorType, number> = {
  TEMPERATURE: 30,
  HUMIDITY: 30,
  SOIL_MOISTURE: 180,
  SOIL_TEMPERATURE: 120,
  LIGHT_INTENSITY: 15,
  LEAF_WETNESS: 30,
  SOIL_PH: 180,
  RAINFALL: 60,
};

export const mqttTelemetryReadingsSchema = z
  .object({
    temperature: z.number().finite().min(-20).max(70).optional(),
    humidity: z.number().finite().min(0).max(100).optional(),
    soilMoisture: z.number().finite().min(0).max(100).optional(),
    soilTemperature: z.number().finite().min(-10).max(65).optional(),
    lightIntensity: z.number().finite().min(0).max(150000).optional(),
    leafWetness: z.number().finite().min(0).max(100).optional(),
  })
  .refine((readings) => Object.values(readings).some((v) => v !== undefined), {
    message: "At least one finite sensor reading is required",
  });

export const mqttTelemetryPayloadSchema = z
  .object({
    schemaVersion: z.literal("1.0"),
    messageId: z.string().trim().min(4).max(128),
    deviceId: z.string().trim().min(2).max(128).optional(),
    deviceKey: z.string().trim().min(2).max(128).optional(),
    timestamp: z.string().datetime({ offset: true }),
    readings: mqttTelemetryReadingsSchema,
  })
  .refine((data) => Boolean(data.deviceId || data.deviceKey), {
    message: "Either deviceId or deviceKey must be provided",
  });

export const mqttStatusPayloadSchema = z.object({
  status: z.enum(["ONLINE", "OFFLINE", "MAINTENANCE"]),
  reason: z.string().trim().max(200).optional(),
  firmwareVersion: z.string().trim().max(40).optional(),
  timestamp: z.string().datetime({ offset: true }).optional(),
});

export const mqttCommandAckPayloadSchema = z.object({
  correlationId: z.string().trim().min(4).max(128),
  status: z.enum(["ACKED", "FAILED"]),
  result: z.record(z.string(), z.unknown()).optional(),
  timestamp: z.string().datetime({ offset: true }).optional(),
});

export const querySensorReadingsSchema = z.object({
  page: z.coerce.number().int().min(1).default(DEFAULT_PAGE),
  limit: z.coerce.number().int().min(1).max(MAX_PAGE_SIZE).default(DEFAULT_PAGE_SIZE),
  cursor: z.string().uuid("Cursor must be a valid reading UUID").optional(),
  farmId: z.string().uuid("Farm ID must be a valid UUID").optional(),
  deviceId: z.string().uuid("Device ID must be a valid UUID").optional(),
  sensorId: z.string().uuid("Sensor ID must be a valid UUID").optional(),
  sensorType: z
    .enum([
      "TEMPERATURE",
      "HUMIDITY",
      "SOIL_MOISTURE",
      "SOIL_TEMPERATURE",
      "SOIL_PH",
      "LIGHT_INTENSITY",
      "LEAF_WETNESS",
      "RAINFALL",
    ])
    .optional(),
  range: z.enum(["24h", "7d", "30d"]).optional(),
  from: z.string().datetime({ offset: true }).optional(),
  to: z.string().datetime({ offset: true }).optional(),
});

export const queryAggregatedReadingsSchema = z.object({
  farmId: z.string().uuid("Farm ID must be a valid UUID"),
  deviceId: z.string().uuid("Device ID must be a valid UUID").optional(),
  sensorType: z
    .enum([
      "TEMPERATURE",
      "HUMIDITY",
      "SOIL_MOISTURE",
      "SOIL_TEMPERATURE",
      "SOIL_PH",
      "LIGHT_INTENSITY",
      "LEAF_WETNESS",
      "RAINFALL",
    ])
    .default("TEMPERATURE"),
  bucket: z.enum(["hour", "day"]).default("hour"),
  range: z.enum(["24h", "7d", "30d"]).default("7d"),
  from: z.string().datetime({ offset: true }).optional(),
  to: z.string().datetime({ offset: true }).optional(),
});

export const farmTelemetryParamsSchema = z.object({
  farmId: z.string().uuid("Farm ID must be a valid UUID"),
});

export const issueDeviceCommandBodySchema = z.object({
  commandType: z.enum(["SET_INTERVAL", "REBOOT", "CALIBRATE", "PING"]),
  payload: z.record(z.string().max(64), z.union([z.string(), z.number(), z.boolean()])).default({}),
});

export type MqttTelemetryPayload = z.infer<typeof mqttTelemetryPayloadSchema>;
export type MqttStatusPayload = z.infer<typeof mqttStatusPayloadSchema>;
export type MqttCommandAckPayload = z.infer<typeof mqttCommandAckPayloadSchema>;
export type QuerySensorReadingsInput = z.infer<typeof querySensorReadingsSchema>;
export type QueryAggregatedReadingsInput = z.infer<typeof queryAggregatedReadingsSchema>;
export type FarmTelemetryParams = z.infer<typeof farmTelemetryParamsSchema>;
export type IssueDeviceCommandInput = z.infer<typeof issueDeviceCommandBodySchema>;
