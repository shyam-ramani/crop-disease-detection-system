import type {
  Alert,
  AlertSeverity,
  AlertType,
  NotificationPreference,
  Prisma,
} from "@prisma/client";
import { env } from "../config/env.js";
import { logger } from "../config/logger.js";
import { AppError } from "../errors/AppError.js";
import {
  acknowledgeAlertRecord,
  createAlertRecord,
  findAlertById,
  findRecentAlertByDedupKey,
  getOrCreatePreferences,
  listAlertsForUser,
  markAlertAsRead,
  resolveOpenAlertsByDedupKey,
  upsertPreferences,
} from "../repositories/alert.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import { getFarmDevicesWithLatestReadings } from "../repositories/telemetry.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type {
  AssessFarmEnvironmentInput,
  ListAlertsQuery,
  UpdateNotificationPreferencesInput,
} from "../validators/alert.validator.js";

/**
 * Pluggable delivery interface so future email / SMS / push providers can be
 * attached cleanly without modifying alert deduplication or lifecycle logic.
 */
export interface NotificationChannel {
  readonly channelName: string;
  deliver(alert: Alert, preferences: NotificationPreference): Promise<void>;
}

const registeredChannels: NotificationChannel[] = [];

export function registerNotificationChannel(channel: NotificationChannel): void {
  registeredChannels.push(channel);
}

const DEFAULT_COOLDOWN_MINUTES = 30;

function isAlertTypeEnabled(type: AlertType, prefs: NotificationPreference): boolean {
  if (!prefs.inAppEnabled) {
    return false;
  }
  switch (type) {
    case "DEVICE_OFFLINE":
    case "DEVICE_RECONNECTED":
      return prefs.offlineAlerts;
    case "MISSING_TELEMETRY":
      return prefs.missingTelemetryAlerts;
    case "SENSOR_MALFUNCTION":
      return prefs.malfunctionAlerts;
    case "ENVIRONMENTAL_RISK":
      return prefs.environmentalRiskAlerts;
    default:
      return true;
  }
}

export interface EmitAlertInput {
  userId: string;
  farmId?: string | null;
  cropId?: string | null;
  deviceId?: string | null;
  alertType: AlertType;
  severity: AlertSeverity;
  dedupKey?: string;
  title: string;
  message: string;
  metadata?: Record<string, unknown>;
}

/**
 * Emits an alert after enforcing user notification preferences and cooldown
 * deduplication so bursts of offline/sensor faults never flood the farmer.
 */
export async function emitDeduplicatedAlert(
  input: EmitAlertInput,
  now: Date = new Date(),
): Promise<{ created: boolean; alert?: Alert; suppressedReason?: string }> {
  let prefs: NotificationPreference;
  try {
    prefs = await getOrCreatePreferences(input.userId);
  } catch {
    prefs = {
      id: "default-prefs",
      userId: input.userId,
      inAppEnabled: true,
      emailEnabled: false,
      pushEnabled: false,
      offlineAlerts: true,
      missingTelemetryAlerts: true,
      malfunctionAlerts: true,
      environmentalRiskAlerts: true,
      cooldownMinutes: DEFAULT_COOLDOWN_MINUTES,
      createdAt: now,
      updatedAt: now,
    };
  }

  if (!isAlertTypeEnabled(input.alertType, prefs)) {
    return { created: false, suppressedReason: "disabled_by_user_preference" };
  }

  if (input.dedupKey) {
    const cooldownMs = (prefs.cooldownMinutes || DEFAULT_COOLDOWN_MINUTES) * 60 * 1000;
    const cutoff = new Date(now.getTime() - cooldownMs);
    const recent = await findRecentAlertByDedupKey(input.userId, input.dedupKey, cutoff);
    if (recent) {
      return { created: false, alert: recent, suppressedReason: "cooldown_deduplicated" };
    }
  }

  const created = await createAlertRecord({
    userId: input.userId,
    farmId: input.farmId ?? null,
    cropId: input.cropId ?? null,
    deviceId: input.deviceId ?? null,
    alertType: input.alertType,
    severity: input.severity,
    dedupKey: input.dedupKey ?? null,
    title: input.title,
    message: input.message,
    metadata: input.metadata as Prisma.InputJsonValue | undefined,
  });

  for (const channel of registeredChannels) {
    try {
      await channel.deliver(created, prefs);
    } catch (error) {
      logger.warn(
        {
          channel: channel.channelName,
          alertId: created.id,
          err: error instanceof Error ? { message: error.message } : undefined,
        },
        "Optional notification channel delivery failed",
      );
    }
  }

  return { created: true, alert: created };
}

export async function notifyDeviceOffline(input: {
  userId: string;
  farmId: string;
  deviceId: string;
  deviceName: string;
  reason?: string;
}): Promise<void> {
  await emitDeduplicatedAlert({
    userId: input.userId,
    farmId: input.farmId,
    deviceId: input.deviceId,
    alertType: "DEVICE_OFFLINE",
    severity: "WARNING",
    dedupKey: `device-offline:${input.deviceId}`,
    title: `Sensor device offline: ${input.deviceName}`,
    message: input.reason
      ? `Device disconnected (${input.reason}). Check power or broker connectivity.`
      : "Device stopped sending status heartbeats.",
    metadata: { deviceKey: input.deviceId, reason: input.reason ?? null },
  });
}

export async function notifyDeviceReconnected(input: {
  userId: string;
  farmId: string;
  deviceId: string;
  deviceName: string;
}): Promise<{ resolvedCount: number }> {
  const resolvedCount = await resolveOpenAlertsByDedupKey(
    input.userId,
    `device-offline:${input.deviceId}`,
  );

  if (resolvedCount > 0) {
    await emitDeduplicatedAlert({
      userId: input.userId,
      farmId: input.farmId,
      deviceId: input.deviceId,
      alertType: "DEVICE_RECONNECTED",
      severity: "INFO",
      dedupKey: `device-reconnected:${input.deviceId}`,
      title: `Sensor device reconnected: ${input.deviceName}`,
      message: `${input.deviceName} is back online and resumed normal operation.`,
    });
  }

  return { resolvedCount };
}

export async function notifySensorMalfunction(input: {
  userId: string;
  farmId: string;
  deviceId: string;
  sensorType: string;
  details: string;
}): Promise<void> {
  await emitDeduplicatedAlert({
    userId: input.userId,
    farmId: input.farmId,
    deviceId: input.deviceId,
    alertType: "SENSOR_MALFUNCTION",
    severity: "CRITICAL",
    dedupKey: `sensor-malfunction:${input.deviceId}:${input.sensorType}`,
    title: `Sensor anomaly reported (${input.sensorType})`,
    message: input.details,
  });
}

export async function listUserAlerts(
  requester: AuthenticatedUser,
  query: Partial<ListAlertsQuery> = {},
): Promise<{
  items: Alert[];
  meta: PaginationMeta;
  unreadCount: number;
  nextCursor: string | null;
}> {
  const { page, limit, skip, take } = parsePaginationParams(query);
  const result = await listAlertsForUser(requester.id, {
    cursor: query.cursor,
    farmId: query.farmId,
    deviceId: query.deviceId,
    alertType: query.alertType,
    severity: query.severity,
    isRead: query.isRead,
    isAcknowledged: query.isAcknowledged,
    isResolved: query.isResolved,
    skip,
    take,
  });

  return {
    items: result.items,
    meta: buildPaginationMeta(result.total, page, limit),
    unreadCount: result.unreadCount,
    nextCursor: result.nextCursor,
  };
}

export async function markUserAlertRead(
  alertId: string,
  requester: AuthenticatedUser,
): Promise<Alert> {
  const alert = await findAlertById(alertId);
  if (!alert) {
    throw AppError.notFound("Alert not found");
  }
  if (alert.userId !== requester.id && requester.role !== "ADMIN") {
    throw AppError.forbidden("You do not have permission to update this alert");
  }
  if (alert.isRead) {
    return alert;
  }
  return markAlertAsRead(alertId);
}

export async function acknowledgeUserAlert(
  alertId: string,
  requester: AuthenticatedUser,
): Promise<Alert> {
  const alert = await findAlertById(alertId);
  if (!alert) {
    throw AppError.notFound("Alert not found");
  }
  if (alert.userId !== requester.id && requester.role !== "ADMIN") {
    throw AppError.forbidden("You do not have permission to acknowledge this alert");
  }
  if (alert.isAcknowledged) {
    return alert;
  }
  return acknowledgeAlertRecord(alertId);
}

export async function getUserNotificationPreferences(
  requester: AuthenticatedUser,
): Promise<NotificationPreference> {
  return getOrCreatePreferences(requester.id);
}

export async function updateUserNotificationPreferences(
  requester: AuthenticatedUser,
  input: UpdateNotificationPreferencesInput,
): Promise<NotificationPreference> {
  return upsertPreferences(requester.id, input);
}

const SENSOR_TYPE_TO_M1_PARAMETER: Record<string, string> = {
  TEMPERATURE: "air_temperature",
  HUMIDITY: "relative_humidity",
  SOIL_MOISTURE: "soil_moisture",
  SOIL_TEMPERATURE: "soil_temperature",
  LIGHT_INTENSITY: "light_intensity",
  LEAF_WETNESS: "leaf_wetness",
};

/**
 * Fetches environmental disease-risk intelligence exclusively from Member 1's FastAPI
 * service. Never calculates agricultural risk scores locally and never presents
 * environmental telemetry as a confirmed crop disease diagnosis.
 */
export async function evaluateFarmEnvironmentalRiskWithMember1(
  requester: AuthenticatedUser,
  input: AssessFarmEnvironmentInput,
): Promise<{
  status: string;
  diagnosisConfirmed: false;
  advisoryDisclaimer: string;
  assessment: Record<string, unknown> | null;
}> {
  const farm = await findFarmById(input.farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  if (farm.ownerId !== requester.id && requester.role !== "ADMIN") {
    throw AppError.forbidden("You do not have permission to assess this farm");
  }

  const disclaimer =
    "Environmental monitoring checks weather and soil conditions only and NEVER confirms a disease diagnosis. Upload a leaf image or consult an agronomist to confirm.";

  const devices = await getFarmDevicesWithLatestReadings(input.farmId);
  const targetDevice = input.deviceId
    ? devices.find((d) => d.id === input.deviceId)
    : devices.find((d) => d.sensors.some((s) => s.readings.length > 0));

  if (!targetDevice) {
    return {
      status: "NO_TELEMETRY_AVAILABLE",
      diagnosisConfirmed: false,
      advisoryDisclaimer: disclaimer,
      assessment: null,
    };
  }

  const readings = targetDevice.sensors
    .map((sensor) => {
      const latest = sensor.readings[0];
      const parameter = SENSOR_TYPE_TO_M1_PARAMETER[sensor.sensorType];
      if (!latest || !parameter) return null;
      return {
        parameter,
        value: latest.value,
        unit: sensor.unit,
        sensor_id: sensor.id,
        calibration_status: "UNKNOWN",
        measured_at: (latest.deviceRecordedAt ?? latest.recordedAt).toISOString(),
      };
    })
    .filter((entry): entry is NonNullable<typeof entry> => entry !== null);

  if (readings.length === 0) {
    return {
      status: "NO_TELEMETRY_AVAILABLE",
      diagnosisConfirmed: false,
      advisoryDisclaimer: disclaimer,
      assessment: null,
    };
  }

  if (env.AI_PROVIDER !== "fastapi" || !env.AI_SERVICE_URL) {
    return {
      status: "MEMBER1_SERVICE_UNCONFIGURED",
      diagnosisConfirmed: false,
      advisoryDisclaimer: disclaimer,
      assessment: null,
    };
  }

  const payload = {
    schema_version: "1.0",
    environmental_message: {
      schema_version: "1.0",
      device_id: targetDevice.deviceKey,
      farm_id: farm.id,
      crop: input.crop,
      data_origin: targetDevice.deviceType === "VIRTUAL" ? "SIMULATED" : "SENSOR",
      timestamp: new Date().toISOString(),
      readings,
    },
  };

  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (env.AI_SERVICE_API_KEY) {
    headers["X-API-Key"] = env.AI_SERVICE_API_KEY;
  }

  const response = await fetch(
    `${env.AI_SERVICE_URL.replace(/\/+$/, "")}/v1/disease-risk-assessments`,
    {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(env.AI_SERVICE_TIMEOUT_MS),
    },
  );

  if (!response.ok) {
    throw AppError.externalService("Member 1 environmental risk service returned an error");
  }

  const assessment = (await response.json()) as Record<string, unknown>;
  if (assessment.assessment_status === "ASSESSMENT_AVAILABLE") {
    await emitDeduplicatedAlert({
      userId: requester.id,
      farmId: farm.id,
      deviceId: targetDevice.id,
      alertType: "ENVIRONMENTAL_RISK",
      severity: "WARNING",
      dedupKey: `env-risk:${farm.id}:${input.crop}`,
      title: `Documented conducive conditions observed (${input.crop})`,
      message: `${String(assessment.statement || "Environmental conditions match documented monitoring thresholds.")} (${disclaimer})`,
      metadata: {
        assessmentId: assessment.assessment_id ?? null,
        diagnosisConfirmed: false,
      },
    });
  }

  return {
    status: String(assessment.assessment_status || "ASSESSMENT_RETURNED"),
    diagnosisConfirmed: false,
    advisoryDisclaimer: disclaimer,
    assessment,
  };
}
