import { randomUUID } from "node:crypto";
import type { DeviceCommand, Prisma, SensorType } from "@prisma/client";
import { env } from "../config/env.js";
import { logger } from "../config/logger.js";
import { AppError } from "../errors/AppError.js";
import { emitFarmTelemetryEvent } from "../integrations/mqtt/telemetry-stream.js";
import { buildDeviceTopic, parseDeviceTopic } from "../integrations/mqtt/topic-parser.js";
import { findDeviceById } from "../repositories/device.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import {
  createDeviceCommandRecord,
  deleteSensorReadingsBefore,
  findDeviceForTelemetry,
  getFarmDevicesWithLatestReadings,
  insertDeduplicatedReadings,
  listDeviceCommandHistory,
  listSensorReadingsForAggregation,
  querySensorReadingsHistory,
  type ReadingAggregateSummary,
  type ReadingWithSensorDevice,
  updateDeviceCommandStatusByCorrelation,
  updateDeviceConnectivityIfNewer,
} from "../repositories/telemetry.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import {
  type IssueDeviceCommandInput,
  mqttCommandAckPayloadSchema,
  mqttStatusPayloadSchema,
  mqttTelemetryPayloadSchema,
  type QueryAggregatedReadingsInput,
  type QuerySensorReadingsInput,
  SENSOR_STALE_MINUTES,
  TELEMETRY_READING_TO_SENSOR_TYPE,
} from "../validators/telemetry.validator.js";
import { notifyDeviceOffline, notifyDeviceReconnected } from "./alert.service.js";
import { recordAuditEvent } from "./audit-log.service.js";
import { recordTelemetryIngestionMetric } from "./metrics.service.js";

export interface TelemetryIngestionOutcome {
  accepted: boolean;
  reason?: string;
  insertedCount: number;
  deduplicatedCount: number;
  skippedSensorKeys: string[];
}

export interface LatestSensorSnapshot {
  deviceId: string;
  deviceKey: string;
  deviceName: string;
  deviceType: string;
  deviceStatus: string;
  sensorId: string;
  sensorType: SensorType;
  unit: string;
  label: string | null;
  value: number | null;
  previousValue: number | null;
  trend: "UP" | "DOWN" | "STABLE" | "UNKNOWN";
  minThreshold: number | null;
  maxThreshold: number | null;
  deviceRecordedAt: string | null;
  recordedAt: string | null;
  isStale: boolean;
  staleAfterMinutes: number;
}

export type CommandPublisher = (
  topic: string,
  payload: Record<string, unknown>,
) => Promise<boolean>;

let activeCommandPublisher: CommandPublisher | null = null;

export function registerCommandPublisher(publisher: CommandPublisher | null): void {
  activeCommandPublisher = publisher;
}

function assertFarmOrDeviceReadAccess(ownerId: string, requester: AuthenticatedUser): void {
  if (ownerId !== requester.id && requester.role !== "ADMIN" && requester.role !== "AGRONOMIST") {
    throw AppError.forbidden("You do not have permission to access telemetry for this farm");
  }
}

function computeReadingTrend(
  latest: number | null,
  previous: number | null,
): "UP" | "DOWN" | "STABLE" | "UNKNOWN" {
  if (latest === null || previous === null) {
    return "UNKNOWN";
  }
  const delta = latest - previous;
  if (Math.abs(delta) < 0.05) {
    return "STABLE";
  }
  return delta > 0 ? "UP" : "DOWN";
}

function resolveRangeBounds(input: Partial<QuerySensorReadingsInput>): {
  from?: Date;
  to?: Date;
} {
  if (input.from || input.to) {
    return {
      from: input.from ? new Date(input.from) : undefined,
      to: input.to ? new Date(input.to) : undefined,
    };
  }

  if (!input.range) {
    return {};
  }

  const now = Date.now();
  const hours = input.range === "24h" ? 24 : input.range === "7d" ? 24 * 7 : 24 * 30;
  return {
    from: new Date(now - hours * 60 * 60 * 1000),
    to: new Date(now),
  };
}

export interface TelemetryIngestionDeps {
  findDevice?: typeof findDeviceForTelemetry;
  insertReadings?: typeof insertDeduplicatedReadings;
  updateConnectivity?: typeof updateDeviceConnectivityIfNewer;
}

/**
 * Validates, deduplicates, and persists incoming MQTT device telemetry without
 * trusting device clocks blindly or regressing newer connectivity state.
 */
export async function ingestMqttTelemetryMessage(
  topic: string,
  rawPayload: string | Buffer,
  serverNow: Date = new Date(),
  deps: TelemetryIngestionDeps = {},
): Promise<TelemetryIngestionOutcome> {
  const outcome = await ingestMqttTelemetryInternal(topic, rawPayload, serverNow, deps);
  recordTelemetryIngestionMetric(outcome);
  return outcome;
}

async function ingestMqttTelemetryInternal(
  topic: string,
  rawPayload: string | Buffer,
  serverNow: Date,
  deps: TelemetryIngestionDeps,
): Promise<TelemetryIngestionOutcome> {
  const parsedTopic = parseDeviceTopic(topic);
  if (!parsedTopic || parsedTopic.channel !== "telemetry") {
    return {
      accepted: false,
      reason: "Invalid telemetry topic",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  let parsedJson: unknown;
  try {
    const rawStr = typeof rawPayload === "string" ? rawPayload : rawPayload.toString("utf8");
    parsedJson = JSON.parse(rawStr);
  } catch {
    logger.warn({ topic }, "Rejected malformed telemetry JSON payload");
    return {
      accepted: false,
      reason: "Malformed JSON payload",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  const validation = mqttTelemetryPayloadSchema.safeParse(parsedJson);
  if (!validation.success) {
    logger.warn(
      { topic, issues: validation.error.issues.map((i) => i.path.join(".")) },
      "Rejected invalid telemetry payload structure",
    );
    return {
      accepted: false,
      reason: "Payload validation failed",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  const payload = validation.data;
  const deviceRecordedAt = new Date(payload.timestamp);
  const maxFutureMs = env.SENSOR_CLOCK_TOLERANCE_SECONDS * 1000;
  if (deviceRecordedAt.getTime() > serverNow.getTime() + maxFutureMs) {
    logger.warn(
      {
        topic,
        deviceTimestamp: payload.timestamp,
        toleranceSeconds: env.SENSOR_CLOCK_TOLERANCE_SECONDS,
      },
      "Rejected telemetry message with future clock skew beyond tolerance",
    );
    return {
      accepted: false,
      reason: "Device clock ahead of tolerance window",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  const findDevice = deps.findDevice ?? findDeviceForTelemetry;
  const insertReadings = deps.insertReadings ?? insertDeduplicatedReadings;
  const updateConnectivity = deps.updateConnectivity ?? updateDeviceConnectivityIfNewer;

  const device = await findDevice(parsedTopic.farmId, parsedTopic.deviceIdentifier);
  if (!device || !device.isActive || device.status === "DEACTIVATED") {
    return {
      accepted: false,
      reason: "Unknown, unowned, or deactivated device",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  const payloadDeviceIdentifier = payload.deviceKey ?? payload.deviceId;
  if (
    payloadDeviceIdentifier &&
    payloadDeviceIdentifier !== device.deviceKey &&
    payloadDeviceIdentifier !== device.id
  ) {
    return {
      accepted: false,
      reason: "Payload device identity does not match topic device",
      insertedCount: 0,
      deduplicatedCount: 0,
      skippedSensorKeys: [],
    };
  }

  const sensorsByType = new Map(device.sensors.map((sensor) => [sensor.sensorType, sensor]));
  const rowsToInsert = [];
  const skippedSensorKeys: string[] = [];
  const eventReadings: Array<{
    sensorId: string;
    sensorType: SensorType;
    unit: string;
    value: number;
  }> = [];

  for (const [key, rawValue] of Object.entries(payload.readings)) {
    if (rawValue === undefined) {
      continue;
    }

    const sensorType = TELEMETRY_READING_TO_SENSOR_TYPE[key];
    const sensor = sensorType ? sensorsByType.get(sensorType) : undefined;
    if (!sensor) {
      skippedSensorKeys.push(key);
      continue;
    }

    const calibratedValue =
      sensor.calibrationOffset !== null ? rawValue + sensor.calibrationOffset : rawValue;

    rowsToInsert.push({
      sensorId: sensor.id,
      messageId: payload.messageId,
      value: calibratedValue,
      deviceRecordedAt,
      recordedAt: serverNow,
    });
    eventReadings.push({
      sensorId: sensor.id,
      sensorType: sensor.sensorType,
      unit: sensor.unit,
      value: calibratedValue,
    });
  }

  const { insertedCount } = await insertReadings(rowsToInsert);
  const deduplicatedCount = Math.max(0, rowsToInsert.length - insertedCount);

  await updateConnectivity(device.id, "ONLINE", serverNow);

  if (insertedCount > 0 && eventReadings.length > 0) {
    emitFarmTelemetryEvent({
      farmId: device.farmId,
      deviceId: device.id,
      deviceKey: device.deviceKey,
      recordedAt: serverNow.toISOString(),
      deviceRecordedAt: deviceRecordedAt.toISOString(),
      readings: eventReadings,
    });
  }

  return {
    accepted: true,
    insertedCount,
    deduplicatedCount,
    skippedSensorKeys,
  };
}

export async function ingestMqttStatusMessage(
  topic: string,
  rawPayload: string | Buffer,
  serverNow: Date = new Date(),
): Promise<boolean> {
  const parsedTopic = parseDeviceTopic(topic);
  if (!parsedTopic || parsedTopic.channel !== "status") {
    return false;
  }

  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(
      typeof rawPayload === "string" ? rawPayload : rawPayload.toString("utf8"),
    );
  } catch {
    return false;
  }

  const parsed = mqttStatusPayloadSchema.safeParse(parsedJson);
  if (!parsed.success) {
    return false;
  }

  const device = await findDeviceForTelemetry(parsedTopic.farmId, parsedTopic.deviceIdentifier);
  if (!device || !device.isActive) {
    return false;
  }

  const candidateTimestamp = parsed.data.timestamp ? new Date(parsed.data.timestamp) : serverNow;
  await updateDeviceConnectivityIfNewer(
    device.id,
    parsed.data.status,
    candidateTimestamp,
    parsed.data.firmwareVersion,
  );

  // Trigger lifecycle alerts cleanly without crashing telemetry worker on lookup failure
  try {
    const farm = await findFarmById(device.farmId);
    if (farm) {
      if (parsed.data.status === "OFFLINE") {
        await notifyDeviceOffline({
          userId: farm.ownerId,
          farmId: farm.id,
          deviceId: device.id,
          deviceName: device.name,
          reason: parsed.data.reason,
        });
      } else if (parsed.data.status === "ONLINE") {
        await notifyDeviceReconnected({
          userId: farm.ownerId,
          farmId: farm.id,
          deviceId: device.id,
          deviceName: device.name,
        });
      }
    }
  } catch (error) {
    logger.warn(
      {
        deviceId: device.id,
        err: error instanceof Error ? { message: error.message } : undefined,
      },
      "Failed creating connectivity alert for MQTT status message",
    );
  }

  return true;
}

export async function ingestMqttAckMessage(
  topic: string,
  rawPayload: string | Buffer,
  serverNow: Date = new Date(),
): Promise<boolean> {
  const parsedTopic = parseDeviceTopic(topic);
  if (!parsedTopic || parsedTopic.channel !== "ack") {
    return false;
  }

  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(
      typeof rawPayload === "string" ? rawPayload : rawPayload.toString("utf8"),
    );
  } catch {
    return false;
  }

  const parsed = mqttCommandAckPayloadSchema.safeParse(parsedJson);
  if (!parsed.success) {
    return false;
  }

  const ackedAt = parsed.data.timestamp ? new Date(parsed.data.timestamp) : serverNow;
  const updated = await updateDeviceCommandStatusByCorrelation(
    parsed.data.correlationId,
    parsed.data.status,
    parsed.data.result as Prisma.InputJsonValue | undefined,
    ackedAt,
  );

  return Boolean(updated);
}

export async function queryOwnedTelemetryReadings(
  requester: AuthenticatedUser,
  query: Partial<QuerySensorReadingsInput> = {},
): Promise<{
  items: ReadingWithSensorDevice[];
  meta: PaginationMeta;
  summary: ReadingAggregateSummary;
  nextCursor: string | null;
}> {
  if (query.farmId) {
    const farm = await findFarmById(query.farmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    assertFarmOrDeviceReadAccess(farm.ownerId, requester);
  }

  if (query.deviceId) {
    const device = await findDeviceById(query.deviceId);
    if (!device) {
      throw AppError.notFound("IoT device not found");
    }
    assertFarmOrDeviceReadAccess(device.farm.ownerId, requester);
  }

  const { page, limit, skip, take } = parsePaginationParams(query);
  const { from, to } = resolveRangeBounds(query);

  const result = await querySensorReadingsHistory({
    ownerId: requester.role === "ADMIN" ? undefined : requester.id,
    farmId: query.farmId,
    deviceId: query.deviceId,
    sensorId: query.sensorId,
    sensorType: query.sensorType,
    from,
    to,
    cursor: query.cursor,
    skip,
    take,
  });

  return {
    items: result.items,
    meta: buildPaginationMeta(result.total, page, limit),
    summary: result.summary,
    nextCursor: result.nextCursor ?? null,
  };
}

export interface AggregatedTelemetryBucket {
  bucketStart: string;
  count: number;
  min: number;
  avg: number;
  max: number;
}

export async function getOwnedAggregatedTelemetry(
  requester: AuthenticatedUser,
  query: QueryAggregatedReadingsInput,
): Promise<{
  farmId: string;
  sensorType: SensorType;
  bucket: "hour" | "day";
  buckets: AggregatedTelemetryBucket[];
}> {
  const farm = await findFarmById(query.farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  assertFarmOrDeviceReadAccess(farm.ownerId, requester);

  const { from, to } = resolveRangeBounds(query);
  const rows = await listSensorReadingsForAggregation({
    farmId: query.farmId,
    deviceId: query.deviceId,
    sensorType: query.sensorType,
    from: from ?? new Date(Date.now() - 7 * 24 * 60 * 60 * 1000),
    to: to ?? new Date(),
  });

  const bucketMap = new Map<string, { count: number; sum: number; min: number; max: number }>();

  for (const row of rows) {
    const dt = row.deviceRecordedAt ?? row.recordedAt;
    const key =
      query.bucket === "day"
        ? `${dt.toISOString().slice(0, 10)}T00:00:00.000Z`
        : `${dt.toISOString().slice(0, 13)}:00:00.000Z`;

    const existing = bucketMap.get(key);
    if (!existing) {
      bucketMap.set(key, { count: 1, sum: row.value, min: row.value, max: row.value });
    } else {
      existing.count += 1;
      existing.sum += row.value;
      existing.min = Math.min(existing.min, row.value);
      existing.max = Math.max(existing.max, row.value);
    }
  }

  const buckets: AggregatedTelemetryBucket[] = Array.from(bucketMap.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([bucketStart, stats]) => ({
      bucketStart,
      count: stats.count,
      min: Number(stats.min.toFixed(2)),
      avg: Number((stats.sum / stats.count).toFixed(2)),
      max: Number(stats.max.toFixed(2)),
    }));

  return {
    farmId: query.farmId,
    sensorType: query.sensorType,
    bucket: query.bucket,
    buckets,
  };
}

export async function purgeExpiredTelemetryReadings(retentionDays = 90): Promise<number> {
  const safeDays = Math.max(7, retentionDays);
  const cutoff = new Date(Date.now() - safeDays * 24 * 60 * 60 * 1000);
  return deleteSensorReadingsBefore(cutoff);
}

export async function getOwnedFarmLatestTelemetry(
  farmId: string,
  requester: AuthenticatedUser,
  now: Date = new Date(),
): Promise<{
  farmId: string;
  serverTimestamp: string;
  sensors: LatestSensorSnapshot[];
}> {
  const farm = await findFarmById(farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  assertFarmOrDeviceReadAccess(farm.ownerId, requester);

  const devices = await getFarmDevicesWithLatestReadings(farmId);
  const snapshots: LatestSensorSnapshot[] = [];

  for (const device of devices) {
    for (const sensor of device.sensors) {
      const latest = sensor.readings[0] ?? null;
      const previous = sensor.readings[1] ?? null;
      const latestValue = latest ? latest.value : null;
      const previousValue = previous ? previous.value : null;
      const staleAfterMinutes = SENSOR_STALE_MINUTES[sensor.sensorType] ?? 30;
      const timestamp = latest ? (latest.deviceRecordedAt ?? latest.recordedAt) : null;
      const isStale =
        timestamp === null
          ? true
          : now.getTime() - timestamp.getTime() > staleAfterMinutes * 60 * 1000;

      snapshots.push({
        deviceId: device.id,
        deviceKey: device.deviceKey,
        deviceName: device.name,
        deviceType: device.deviceType,
        deviceStatus: device.status,
        sensorId: sensor.id,
        sensorType: sensor.sensorType,
        unit: sensor.unit,
        label: sensor.label,
        value: latestValue,
        previousValue,
        trend: computeReadingTrend(latestValue, previousValue),
        minThreshold: sensor.minThreshold,
        maxThreshold: sensor.maxThreshold,
        deviceRecordedAt: latest?.deviceRecordedAt?.toISOString() ?? null,
        recordedAt: latest?.recordedAt.toISOString() ?? null,
        isStale,
        staleAfterMinutes,
      });
    }
  }

  return {
    farmId,
    serverTimestamp: now.toISOString(),
    sensors: snapshots,
  };
}

export async function issueOwnedDeviceCommand(
  deviceId: string,
  requester: AuthenticatedUser,
  input: IssueDeviceCommandInput,
): Promise<DeviceCommand> {
  const device = await findDeviceById(deviceId);
  if (!device) {
    throw AppError.notFound("IoT device not found");
  }
  if (device.farm.ownerId !== requester.id && requester.role !== "ADMIN") {
    throw AppError.forbidden("You do not have permission to send commands to this device");
  }
  if (!device.isActive) {
    throw AppError.badRequest("Cannot dispatch commands to a deactivated device");
  }

  const correlationId = randomUUID();
  const topic = buildDeviceTopic(device.farmId, device.deviceKey, "commands");
  const commandPayload = {
    correlationId,
    commandType: input.commandType,
    payload: input.payload,
    issuedAt: new Date().toISOString(),
  };

  let published = false;
  if (activeCommandPublisher) {
    published = await activeCommandPublisher(topic, commandPayload);
  }

  const created = await createDeviceCommandRecord({
    deviceId: device.id,
    issuedById: requester.id,
    commandType: input.commandType,
    payload: input.payload as Prisma.InputJsonValue,
    correlationId,
    status: published ? "SENT" : "PENDING",
  });

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_COMMAND_ISSUED",
    resourceType: "DEVICE_COMMAND",
    resourceId: created.id,
    metadata: {
      deviceId: device.id,
      commandType: input.commandType,
      deliveryStatus: created.status,
    },
  });

  return created;
}

export async function listOwnedDeviceCommands(
  deviceId: string,
  requester: AuthenticatedUser,
  query: { page?: number; limit?: number } = {},
): Promise<{ items: DeviceCommand[]; meta: PaginationMeta }> {
  const device = await findDeviceById(deviceId);
  if (!device) {
    throw AppError.notFound("IoT device not found");
  }
  assertFarmOrDeviceReadAccess(device.farm.ownerId, requester);

  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listDeviceCommandHistory(deviceId, skip, take);

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function assertFarmStreamAccess(
  farmId: string,
  requester: AuthenticatedUser,
): Promise<void> {
  const farm = await findFarmById(farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  assertFarmOrDeviceReadAccess(farm.ownerId, requester);
}
