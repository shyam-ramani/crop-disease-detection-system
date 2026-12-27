import { createHash, randomBytes, timingSafeEqual } from "node:crypto";
import { Prisma, type Sensor, type SensorType } from "@prisma/client";
import { AppError } from "../errors/AppError.js";
import {
  createDeviceWithCredentialAndSensors,
  deactivateDeviceAndRevokeCredentials,
  type DeviceWithRelations,
  findDeviceById,
  findDeviceCredentialById,
  findDeviceForAuthenticationByKey,
  listDevices as listDevicesRepo,
  markDeviceOnlineHeartbeat,
  revokeDeviceCredentialById,
  rotateDeviceCredentialRecord,
  type SafeDeviceCredential,
  updateDeviceById,
  type UpdateDeviceData,
  upsertDeviceSensors,
} from "../repositories/device.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import type { AuthenticatedDevice, AuthenticatedUser } from "../types/express.d.js";
import type { PaginationMeta } from "../utils/api-response.js";
import { buildPaginationMeta, parsePaginationParams } from "../utils/pagination.js";
import type {
  ConfigureSensorsInput,
  HeartbeatInput,
  ListDevicesQuery,
  RegisterDeviceInput,
  RotateCredentialInput,
  UpdateDeviceInput,
} from "../validators/device.validator.js";
import { recordAuditEvent } from "./audit-log.service.js";

const DEFAULT_SENSOR_UNITS: Record<SensorType, string> = {
  TEMPERATURE: "°C",
  HUMIDITY: "%",
  SOIL_MOISTURE: "%",
  SOIL_TEMPERATURE: "°C",
  SOIL_PH: "pH",
  LIGHT_INTENSITY: "lux",
  LEAF_WETNESS: "%",
  RAINFALL: "mm",
};

export interface ProvisionedCredentialResult {
  credentialId: string;
  deviceKey: string;
  keyPrefix: string;
  secret: string;
  expiresAt: Date | null;
}

export interface RegisterDeviceResult {
  device: DeviceWithRelations;
  credential: ProvisionedCredentialResult;
}

export interface VerifiedDeviceContext {
  device: AuthenticatedDevice;
  credentialId: string;
}

export function generateDeviceKey(): string {
  return `dev_${randomBytes(8).toString("hex")}`;
}

export function generateDeviceSecret(): {
  secret: string;
  keyPrefix: string;
  secretHash: string;
} {
  const secret = `dsec_${randomBytes(24).toString("hex")}`;
  return {
    secret,
    keyPrefix: secret.slice(0, 12),
    secretHash: hashDeviceSecret(secret),
  };
}

export function hashDeviceSecret(secret: string): string {
  return createHash("sha256").update(secret).digest("hex");
}

function timingSafeHexEquals(a: string, b: string): boolean {
  const bufA = Buffer.from(a, "utf8");
  const bufB = Buffer.from(b, "utf8");
  if (bufA.length !== bufB.length) {
    return false;
  }
  return timingSafeEqual(bufA, bufB);
}

function assertDeviceFarmAccess(
  ownerId: string,
  requester: AuthenticatedUser,
  allowAdminRead = false,
): void {
  const isOwner = ownerId === requester.id;
  const isAdmin = allowAdminRead && requester.role === "ADMIN";
  if (!isOwner && !isAdmin) {
    throw AppError.forbidden("You do not have permission to access this IoT device");
  }
}

async function getOwnedDeviceOrThrow(
  deviceId: string,
  requester: AuthenticatedUser,
  allowAdminRead = false,
): Promise<DeviceWithRelations> {
  const device = await findDeviceById(deviceId);
  if (!device) {
    throw AppError.notFound("IoT device not found");
  }
  assertDeviceFarmAccess(device.farm.ownerId, requester, allowAdminRead);
  return device;
}

export async function registerDevice(
  requester: AuthenticatedUser,
  input: RegisterDeviceInput,
): Promise<RegisterDeviceResult> {
  const farm = await findFarmById(input.farmId);
  if (!farm) {
    throw AppError.notFound("Farm not found");
  }
  assertDeviceFarmAccess(farm.ownerId, requester, false);

  const deviceKey = generateDeviceKey();
  const { secret, keyPrefix, secretHash } = generateDeviceSecret();

  const sensorInputs = (input.sensors ?? []).map((sensor) => ({
    sensorType: sensor.sensorType,
    unit: sensor.unit ?? DEFAULT_SENSOR_UNITS[sensor.sensorType],
    label: sensor.label ?? null,
    calibrationOffset: sensor.calibrationOffset ?? null,
    minThreshold: sensor.minThreshold ?? null,
    maxThreshold: sensor.maxThreshold ?? null,
    isActive: sensor.isActive ?? true,
  }));

  const { device, credentialId } = await createDeviceWithCredentialAndSensors({
    farmId: farm.id,
    registeredById: requester.id,
    deviceKey,
    name: input.name,
    deviceType: input.deviceType,
    firmwareVersion: input.firmwareVersion ?? null,
    hardwareModel: input.hardwareModel ?? null,
    serialNumber: input.serialNumber ?? null,
    metadata: input.metadata as Prisma.InputJsonValue | undefined,
    credential: {
      keyPrefix,
      secretHash,
      label: input.credentialLabel ?? "Initial provisioning credential",
    },
    sensors: sensorInputs,
  });

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_REGISTERED",
    resourceType: "IOT_DEVICE",
    resourceId: device.id,
    metadata: {
      farmId: farm.id,
      deviceKey: device.deviceKey,
      deviceType: device.deviceType,
      sensorCount: device.sensors.length,
    },
  });

  return {
    device,
    credential: {
      credentialId,
      deviceKey: device.deviceKey,
      keyPrefix,
      secret,
      expiresAt: null,
    },
  };
}

export async function listOwnedDevices(
  requester: AuthenticatedUser,
  query: Partial<ListDevicesQuery> = {},
): Promise<{ items: DeviceWithRelations[]; meta: PaginationMeta }> {
  if (query.farmId) {
    const farm = await findFarmById(query.farmId);
    if (!farm) {
      throw AppError.notFound("Farm not found");
    }
    assertDeviceFarmAccess(farm.ownerId, requester, true);
  }

  const { page, limit, skip, take } = parsePaginationParams(query);
  const { items, total } = await listDevicesRepo({
    ownerId: requester.role === "ADMIN" ? undefined : requester.id,
    farmId: query.farmId,
    status: query.status,
    deviceType: query.deviceType,
    isActive: query.isActive,
    search: query.search,
    skip,
    take,
  });

  return {
    items,
    meta: buildPaginationMeta(total, page, limit),
  };
}

export async function getOwnedDeviceById(
  deviceId: string,
  requester: AuthenticatedUser,
): Promise<DeviceWithRelations> {
  return getOwnedDeviceOrThrow(deviceId, requester, true);
}

export async function updateOwnedDevice(
  deviceId: string,
  requester: AuthenticatedUser,
  input: UpdateDeviceInput,
): Promise<DeviceWithRelations> {
  const existing = await getOwnedDeviceOrThrow(deviceId, requester, false);
  if (!existing.isActive) {
    throw AppError.badRequest("Deactivated devices cannot be modified");
  }

  const data: UpdateDeviceData = {};
  if (input.name !== undefined) data.name = input.name;
  if (input.firmwareVersion !== undefined) data.firmwareVersion = input.firmwareVersion;
  if (input.hardwareModel !== undefined) data.hardwareModel = input.hardwareModel;
  if (input.serialNumber !== undefined) data.serialNumber = input.serialNumber;
  if (input.status !== undefined) data.status = input.status;
  if (input.metadata !== undefined) {
    data.metadata =
      input.metadata === null ? Prisma.JsonNull : (input.metadata as Prisma.InputJsonValue);
  }

  const updated = await updateDeviceById(deviceId, data);

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_UPDATED",
    resourceType: "IOT_DEVICE",
    resourceId: deviceId,
  });

  return updated;
}

export async function deactivateOwnedDevice(
  deviceId: string,
  requester: AuthenticatedUser,
): Promise<DeviceWithRelations> {
  const existing = await getOwnedDeviceOrThrow(deviceId, requester, false);
  if (!existing.isActive) {
    return existing;
  }

  const deactivated = await deactivateDeviceAndRevokeCredentials(deviceId);

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_DEACTIVATED",
    resourceType: "IOT_DEVICE",
    resourceId: deviceId,
    metadata: { farmId: existing.farmId, deviceKey: existing.deviceKey },
  });

  return deactivated;
}

export async function configureOwnedDeviceSensors(
  deviceId: string,
  requester: AuthenticatedUser,
  input: ConfigureSensorsInput,
): Promise<Sensor[]> {
  const existing = await getOwnedDeviceOrThrow(deviceId, requester, false);
  if (!existing.isActive) {
    throw AppError.badRequest("Cannot configure sensors on a deactivated device");
  }

  const mapped = input.sensors.map((sensor) => ({
    sensorType: sensor.sensorType,
    unit: sensor.unit ?? DEFAULT_SENSOR_UNITS[sensor.sensorType],
    label: sensor.label ?? null,
    calibrationOffset: sensor.calibrationOffset ?? null,
    minThreshold: sensor.minThreshold ?? null,
    maxThreshold: sensor.maxThreshold ?? null,
    isActive: sensor.isActive ?? true,
  }));

  const sensors = await upsertDeviceSensors(deviceId, mapped);

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_SENSORS_UPDATED",
    resourceType: "IOT_DEVICE",
    resourceId: deviceId,
    metadata: { sensorTypes: sensors.map((s) => s.sensorType) },
  });

  return sensors;
}

export async function rotateOwnedDeviceCredential(
  deviceId: string,
  requester: AuthenticatedUser,
  input: RotateCredentialInput = {},
): Promise<ProvisionedCredentialResult> {
  const existing = await getOwnedDeviceOrThrow(deviceId, requester, false);
  if (!existing.isActive) {
    throw AppError.badRequest("Cannot rotate credentials for a deactivated device");
  }

  const { secret, keyPrefix, secretHash } = generateDeviceSecret();
  const expiresAt = input.expiresInDays
    ? new Date(Date.now() + input.expiresInDays * 24 * 60 * 60 * 1000)
    : null;

  const created = await rotateDeviceCredentialRecord(deviceId, {
    keyPrefix,
    secretHash,
    label: input.label ?? "Rotated device credential",
    expiresAt,
  });

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_CREDENTIAL_ROTATED",
    resourceType: "IOT_DEVICE",
    resourceId: deviceId,
    metadata: { keyPrefix, credentialId: created.id },
  });

  return {
    credentialId: created.id,
    deviceKey: existing.deviceKey,
    keyPrefix,
    secret,
    expiresAt: created.expiresAt,
  };
}

export async function revokeOwnedDeviceCredential(
  deviceId: string,
  credentialId: string,
  requester: AuthenticatedUser,
): Promise<SafeDeviceCredential> {
  await getOwnedDeviceOrThrow(deviceId, requester, false);

  const credential = await findDeviceCredentialById(credentialId);
  if (!credential || credential.deviceId !== deviceId) {
    throw AppError.notFound("Device credential not found");
  }

  if (credential.isRevoked) {
    return credential;
  }

  const revoked = await revokeDeviceCredentialById(credentialId);

  await recordAuditEvent({
    actorId: requester.id,
    actorRole: requester.role,
    action: "DEVICE_CREDENTIAL_REVOKED",
    resourceType: "DEVICE_CREDENTIAL",
    resourceId: credentialId,
    metadata: { deviceId, keyPrefix: credential.keyPrefix },
  });

  return revoked;
}

/**
 * Authenticates an IoT device independently from Farmer JWTs using its unique
 * device key and per-device secret verified via constant-time digest comparison.
 */
export async function verifyDeviceIdentity(
  deviceKey: string,
  deviceSecret: string,
): Promise<VerifiedDeviceContext> {
  const device = await findDeviceForAuthenticationByKey(deviceKey);
  if (!device || !device.isActive || device.status === "DEACTIVATED") {
    throw AppError.unauthorized("Invalid or inactive device identity");
  }

  const incomingHash = hashDeviceSecret(deviceSecret);
  const now = Date.now();
  const matchedCredential = device.credentials.find(
    (cred) =>
      !cred.isRevoked &&
      (!cred.expiresAt || cred.expiresAt.getTime() > now) &&
      timingSafeHexEquals(cred.secretHash, incomingHash),
  );

  if (!matchedCredential) {
    await recordAuditEvent({
      action: "DEVICE_HEARTBEAT_AUTH_FAILED",
      resourceType: "IOT_DEVICE",
      resourceId: device.id,
      status: "FAILURE",
      metadata: { deviceKey: device.deviceKey },
    });
    throw AppError.unauthorized("Invalid or expired device credentials");
  }

  return {
    device: {
      id: device.id,
      farmId: device.farmId,
      deviceKey: device.deviceKey,
      name: device.name,
      deviceType: device.deviceType,
      credentialId: matchedCredential.id,
    },
    credentialId: matchedCredential.id,
  };
}

export async function recordDeviceHeartbeat(
  authenticatedDevice: AuthenticatedDevice,
  input: HeartbeatInput = {},
): Promise<{
  deviceId: string;
  deviceKey: string;
  status: string;
  lastSeenAt: Date | null;
  serverTimestamp: string;
}> {
  const now = new Date();
  const updated = await markDeviceOnlineHeartbeat(
    authenticatedDevice.id,
    authenticatedDevice.credentialId,
    {
      now,
      firmwareVersion: input.firmwareVersion,
    },
  );

  return {
    deviceId: updated.id,
    deviceKey: updated.deviceKey,
    status: updated.status,
    lastSeenAt: updated.lastSeenAt,
    serverTimestamp: now.toISOString(),
  };
}
