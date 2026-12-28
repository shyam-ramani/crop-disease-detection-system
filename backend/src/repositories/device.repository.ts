import type {
  DeviceCredential,
  DeviceKind,
  IotDevice,
  IotDeviceStatus,
  Prisma,
  Sensor,
  SensorType,
} from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export const DEVICE_SAFE_INCLUDE = {
  farm: {
    select: {
      id: true,
      ownerId: true,
      name: true,
    },
  },
  sensors: {
    orderBy: { createdAt: "asc" },
  },
  credentials: {
    select: {
      id: true,
      deviceId: true,
      keyPrefix: true,
      label: true,
      isRevoked: true,
      revokedAt: true,
      expiresAt: true,
      lastUsedAt: true,
      createdAt: true,
    },
    orderBy: { createdAt: "desc" },
  },
} satisfies Prisma.IotDeviceInclude;

export type DeviceWithRelations = Prisma.IotDeviceGetPayload<{
  include: typeof DEVICE_SAFE_INCLUDE;
}>;

export type SafeDeviceCredential = DeviceWithRelations["credentials"][number];

export interface CreateDeviceTransactionInput {
  farmId: string;
  registeredById: string;
  deviceKey: string;
  name: string;
  deviceType: DeviceKind;
  firmwareVersion?: string | null;
  hardwareModel?: string | null;
  serialNumber?: string | null;
  metadata?: Prisma.InputJsonValue;
  credential: {
    keyPrefix: string;
    secretHash: string;
    label?: string | null;
    expiresAt?: Date | null;
  };
  sensors: Array<{
    sensorType: SensorType;
    unit: string;
    label?: string | null;
    calibrationOffset?: number | null;
    minThreshold?: number | null;
    maxThreshold?: number | null;
    isActive?: boolean;
  }>;
}

export interface ListDevicesOptions {
  ownerId?: string;
  farmId?: string;
  status?: IotDeviceStatus;
  deviceType?: DeviceKind;
  isActive?: boolean;
  search?: string;
  skip?: number;
  take?: number;
}

export interface UpdateDeviceData {
  name?: string;
  firmwareVersion?: string | null;
  hardwareModel?: string | null;
  serialNumber?: string | null;
  status?: IotDeviceStatus;
  metadata?: Prisma.InputJsonValue | Prisma.NullableJsonNullValueInput;
}

export async function createDeviceWithCredentialAndSensors(
  input: CreateDeviceTransactionInput,
  db: DbClient = getPrismaClient(),
): Promise<{ device: DeviceWithRelations; credentialId: string }> {
  const client = db;

  const runInTx = async (tx: Prisma.TransactionClient) => {
    const device = await tx.iotDevice.create({
      data: {
        farmId: input.farmId,
        registeredById: input.registeredById,
        deviceKey: input.deviceKey,
        name: input.name,
        deviceType: input.deviceType,
        firmwareVersion: input.firmwareVersion ?? null,
        hardwareModel: input.hardwareModel ?? null,
        serialNumber: input.serialNumber ?? null,
        metadata: input.metadata,
        status: "PROVISIONED",
        isActive: true,
        credentials: {
          create: {
            keyPrefix: input.credential.keyPrefix,
            secretHash: input.credential.secretHash,
            label: input.credential.label ?? "Initial credential",
            expiresAt: input.credential.expiresAt ?? null,
          },
        },
        ...(input.sensors.length > 0
          ? {
              sensors: {
                create: input.sensors.map((sensor) => ({
                  sensorType: sensor.sensorType,
                  unit: sensor.unit,
                  label: sensor.label ?? null,
                  calibrationOffset: sensor.calibrationOffset ?? null,
                  minThreshold: sensor.minThreshold ?? null,
                  maxThreshold: sensor.maxThreshold ?? null,
                  isActive: sensor.isActive ?? true,
                })),
              },
            }
          : {}),
      },
      include: DEVICE_SAFE_INCLUDE,
    });

    const credentialId = device.credentials[0]?.id ?? "";
    return { device, credentialId };
  };

  if ("$transaction" in client && typeof client.$transaction === "function") {
    return client.$transaction(runInTx);
  }

  return runInTx(client as Prisma.TransactionClient);
}

export async function findDeviceById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<DeviceWithRelations | null> {
  return db.iotDevice.findUnique({
    where: { id },
    include: DEVICE_SAFE_INCLUDE,
  });
}

export async function listDevices(
  options: ListDevicesOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: DeviceWithRelations[]; total: number }> {
  const where: Prisma.IotDeviceWhereInput = {
    ...(options.ownerId ? { farm: { ownerId: options.ownerId } } : {}),
    ...(options.farmId ? { farmId: options.farmId } : {}),
    ...(options.status ? { status: options.status } : {}),
    ...(options.deviceType ? { deviceType: options.deviceType } : {}),
    ...(options.isActive !== undefined ? { isActive: options.isActive } : {}),
    ...(options.search
      ? {
          OR: [
            { name: { contains: options.search, mode: "insensitive" } },
            { deviceKey: { contains: options.search, mode: "insensitive" } },
            { serialNumber: { contains: options.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };

  const [items, total] = await Promise.all([
    db.iotDevice.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
      include: DEVICE_SAFE_INCLUDE,
    }),
    db.iotDevice.count({ where }),
  ]);

  return { items, total };
}

export async function updateDeviceById(
  id: string,
  data: UpdateDeviceData,
  db: DbClient = getPrismaClient(),
): Promise<DeviceWithRelations> {
  return db.iotDevice.update({
    where: { id },
    data,
    include: DEVICE_SAFE_INCLUDE,
  });
}

export async function deactivateDeviceAndRevokeCredentials(
  id: string,
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<DeviceWithRelations> {
  const runInTx = async (tx: Prisma.TransactionClient) => {
    await tx.deviceCredential.updateMany({
      where: { deviceId: id, isRevoked: false },
      data: { isRevoked: true, revokedAt: now },
    });

    return tx.iotDevice.update({
      where: { id },
      data: {
        isActive: false,
        status: "DEACTIVATED",
        deactivatedAt: now,
      },
      include: DEVICE_SAFE_INCLUDE,
    });
  };

  if ("$transaction" in db && typeof db.$transaction === "function") {
    return db.$transaction(runInTx);
  }

  return runInTx(db as Prisma.TransactionClient);
}

export async function upsertDeviceSensors(
  deviceId: string,
  sensors: Array<{
    sensorType: SensorType;
    unit: string;
    label?: string | null;
    calibrationOffset?: number | null;
    minThreshold?: number | null;
    maxThreshold?: number | null;
    isActive?: boolean;
  }>,
  db: DbClient = getPrismaClient(),
): Promise<Sensor[]> {
  const runInTx = async (tx: Prisma.TransactionClient) => {
    const existing = await tx.sensor.findMany({ where: { deviceId } });
    const byType = new Map(existing.map((s) => [s.sensorType, s]));
    const results: Sensor[] = [];

    for (const input of sensors) {
      const match = byType.get(input.sensorType);
      if (match) {
        results.push(
          await tx.sensor.update({
            where: { id: match.id },
            data: {
              unit: input.unit,
              label: input.label ?? match.label,
              calibrationOffset: input.calibrationOffset ?? match.calibrationOffset,
              minThreshold: input.minThreshold ?? null,
              maxThreshold: input.maxThreshold ?? null,
              isActive: input.isActive ?? true,
            },
          }),
        );
      } else {
        results.push(
          await tx.sensor.create({
            data: {
              deviceId,
              sensorType: input.sensorType,
              unit: input.unit,
              label: input.label ?? null,
              calibrationOffset: input.calibrationOffset ?? null,
              minThreshold: input.minThreshold ?? null,
              maxThreshold: input.maxThreshold ?? null,
              isActive: input.isActive ?? true,
            },
          }),
        );
      }
    }

    return results;
  };

  if ("$transaction" in db && typeof db.$transaction === "function") {
    return db.$transaction(runInTx);
  }

  return runInTx(db as Prisma.TransactionClient);
}

export async function rotateDeviceCredentialRecord(
  deviceId: string,
  newCredential: {
    keyPrefix: string;
    secretHash: string;
    label?: string | null;
    expiresAt?: Date | null;
  },
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<SafeDeviceCredential> {
  const runInTx = async (tx: Prisma.TransactionClient) => {
    await tx.deviceCredential.updateMany({
      where: { deviceId, isRevoked: false },
      data: { isRevoked: true, revokedAt: now },
    });

    return tx.deviceCredential.create({
      data: {
        deviceId,
        keyPrefix: newCredential.keyPrefix,
        secretHash: newCredential.secretHash,
        label: newCredential.label ?? "Rotated credential",
        expiresAt: newCredential.expiresAt ?? null,
      },
      select: DEVICE_SAFE_INCLUDE.credentials.select,
    });
  };

  if ("$transaction" in db && typeof db.$transaction === "function") {
    return db.$transaction(runInTx);
  }

  return runInTx(db as Prisma.TransactionClient);
}

export async function findDeviceCredentialById(
  credentialId: string,
  db: DbClient = getPrismaClient(),
): Promise<SafeDeviceCredential | null> {
  return db.deviceCredential.findUnique({
    where: { id: credentialId },
    select: DEVICE_SAFE_INCLUDE.credentials.select,
  });
}

export async function revokeDeviceCredentialById(
  credentialId: string,
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<SafeDeviceCredential> {
  return db.deviceCredential.update({
    where: { id: credentialId },
    data: { isRevoked: true, revokedAt: now },
    select: DEVICE_SAFE_INCLUDE.credentials.select,
  });
}

export type DeviceAuthLookupResult = IotDevice & {
  credentials: DeviceCredential[];
};

export async function findDeviceForAuthenticationByKey(
  deviceKey: string,
  db: DbClient = getPrismaClient(),
): Promise<DeviceAuthLookupResult | null> {
  return db.iotDevice.findUnique({
    where: { deviceKey },
    include: {
      credentials: {
        where: { isRevoked: false },
        orderBy: { createdAt: "desc" },
      },
    },
  });
}

export async function markDeviceOnlineHeartbeat(
  deviceId: string,
  credentialId: string,
  options: { now?: Date; firmwareVersion?: string } = {},
  db: DbClient = getPrismaClient(),
): Promise<IotDevice> {
  const now = options.now ?? new Date();

  const runInTx = async (tx: Prisma.TransactionClient) => {
    await tx.deviceCredential.update({
      where: { id: credentialId },
      data: { lastUsedAt: now },
    });

    return tx.iotDevice.update({
      where: { id: deviceId },
      data: {
        status: "ONLINE",
        lastSeenAt: now,
        ...(options.firmwareVersion ? { firmwareVersion: options.firmwareVersion } : {}),
      },
    });
  };

  if ("$transaction" in db && typeof db.$transaction === "function") {
    return db.$transaction(runInTx);
  }

  return runInTx(db as Prisma.TransactionClient);
}
