import type {
  DeviceCommand,
  DeviceCommandStatus,
  IotDevice,
  IotDeviceStatus,
  Prisma,
  Sensor,
  SensorReading,
  SensorType,
} from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export type DeviceTelemetryTarget = IotDevice & {
  sensors: Sensor[];
};

export interface InsertSensorReadingRow {
  sensorId: string;
  messageId: string;
  value: number;
  deviceRecordedAt: Date;
  recordedAt: Date;
}

export interface QueryReadingsOptions {
  ownerId?: string;
  farmId?: string;
  deviceId?: string;
  sensorId?: string;
  sensorType?: SensorType;
  from?: Date;
  to?: Date;
  cursor?: string;
  skip?: number;
  take?: number;
}

export type ReadingWithSensorDevice = SensorReading & {
  sensor: {
    id: string;
    sensorType: SensorType;
    unit: string;
    label: string | null;
    minThreshold: number | null;
    maxThreshold: number | null;
    device: {
      id: string;
      name: string;
      deviceKey: string;
      farmId: string;
      deviceType: string;
    };
  };
};

export interface ReadingAggregateSummary {
  count: number;
  min: number | null;
  max: number | null;
  avg: number | null;
}

export type FarmDeviceWithLatestSensors = IotDevice & {
  sensors: Array<
    Sensor & {
      readings: SensorReading[];
    }
  >;
};

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export async function findDeviceForTelemetry(
  farmId: string,
  deviceIdentifier: string,
  db: DbClient = getPrismaClient(),
): Promise<DeviceTelemetryTarget | null> {
  const where: Prisma.IotDeviceWhereInput = UUID_REGEX.test(deviceIdentifier)
    ? { farmId, OR: [{ id: deviceIdentifier }, { deviceKey: deviceIdentifier }] }
    : { farmId, deviceKey: deviceIdentifier };

  return db.iotDevice.findFirst({
    where,
    include: {
      sensors: {
        where: { isActive: true },
      },
    },
  });
}

export async function insertDeduplicatedReadings(
  rows: InsertSensorReadingRow[],
  db: DbClient = getPrismaClient(),
): Promise<{ insertedCount: number }> {
  if (rows.length === 0) {
    return { insertedCount: 0 };
  }

  const result = await db.sensorReading.createMany({
    data: rows,
    skipDuplicates: true,
  });

  return { insertedCount: result.count };
}

export async function updateDeviceConnectivityIfNewer(
  deviceId: string,
  status: IotDeviceStatus,
  candidateTimestamp: Date,
  firmwareVersion?: string,
  db: DbClient = getPrismaClient(),
): Promise<void> {
  const existing = await db.iotDevice.findUnique({
    where: { id: deviceId },
    select: { lastSeenAt: true, isActive: true },
  });

  if (!existing || !existing.isActive) {
    return;
  }

  const shouldAdvanceTimestamp =
    !existing.lastSeenAt || candidateTimestamp.getTime() >= existing.lastSeenAt.getTime();

  if (!shouldAdvanceTimestamp && status === "ONLINE") {
    return;
  }

  await db.iotDevice.update({
    where: { id: deviceId },
    data: {
      status,
      ...(shouldAdvanceTimestamp ? { lastSeenAt: candidateTimestamp } : {}),
      ...(firmwareVersion ? { firmwareVersion } : {}),
    },
  });
}

export async function createDeviceCommandRecord(
  data: {
    deviceId: string;
    issuedById: string;
    commandType: string;
    payload: Prisma.InputJsonValue;
    correlationId: string;
    status?: DeviceCommandStatus;
  },
  db: DbClient = getPrismaClient(),
): Promise<DeviceCommand> {
  return db.deviceCommand.create({
    data: {
      deviceId: data.deviceId,
      issuedById: data.issuedById,
      commandType: data.commandType,
      payload: data.payload,
      correlationId: data.correlationId,
      status: data.status ?? "PENDING",
    },
  });
}

export async function updateDeviceCommandStatusByCorrelation(
  correlationId: string,
  status: DeviceCommandStatus,
  ackPayload?: Prisma.InputJsonValue,
  ackedAt?: Date,
  db: DbClient = getPrismaClient(),
): Promise<DeviceCommand | null> {
  const existing = await db.deviceCommand.findUnique({ where: { correlationId } });
  if (!existing) {
    return null;
  }

  return db.deviceCommand.update({
    where: { correlationId },
    data: {
      status,
      ...(ackPayload !== undefined ? { ackPayload } : {}),
      ...(ackedAt ? { ackedAt } : {}),
    },
  });
}

export async function listDeviceCommandHistory(
  deviceId: string,
  skip = 0,
  take = DEFAULT_PAGE_SIZE,
  db: DbClient = getPrismaClient(),
): Promise<{ items: DeviceCommand[]; total: number }> {
  const [items, total] = await Promise.all([
    db.deviceCommand.findMany({
      where: { deviceId },
      skip,
      take,
      orderBy: { issuedAt: "desc" },
    }),
    db.deviceCommand.count({ where: { deviceId } }),
  ]);

  return { items, total };
}

export async function querySensorReadingsHistory(
  options: QueryReadingsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{
  items: ReadingWithSensorDevice[];
  total: number;
  summary: ReadingAggregateSummary;
  nextCursor?: string | null;
}> {
  const recordedWindow: Prisma.DateTimeFilter | undefined =
    options.from || options.to
      ? {
          ...(options.from ? { gte: options.from } : {}),
          ...(options.to ? { lte: options.to } : {}),
        }
      : undefined;

  const where: Prisma.SensorReadingWhereInput = {
    ...(options.sensorId ? { sensorId: options.sensorId } : {}),
    ...(recordedWindow ? { recordedAt: recordedWindow } : {}),
    sensor: {
      ...(options.sensorType ? { sensorType: options.sensorType } : {}),
      device: {
        ...(options.deviceId ? { id: options.deviceId } : {}),
        ...(options.farmId ? { farmId: options.farmId } : {}),
        ...(options.ownerId ? { farm: { ownerId: options.ownerId } } : {}),
      },
    },
  };

  const take = options.take ?? DEFAULT_PAGE_SIZE;

  const [fetched, total, agg] = await Promise.all([
    db.sensorReading.findMany({
      where,
      ...(options.cursor
        ? {
            cursor: { id: options.cursor },
            skip: 1,
          }
        : {
            skip: options.skip ?? 0,
          }),
      take: take + 1,
      orderBy: [{ deviceRecordedAt: "desc" }, { recordedAt: "desc" }, { id: "desc" }],
      include: {
        sensor: {
          select: {
            id: true,
            sensorType: true,
            unit: true,
            label: true,
            minThreshold: true,
            maxThreshold: true,
            device: {
              select: {
                id: true,
                name: true,
                deviceKey: true,
                farmId: true,
                deviceType: true,
              },
            },
          },
        },
      },
    }),
    db.sensorReading.count({ where }),
    db.sensorReading.aggregate({
      where,
      _min: { value: true },
      _max: { value: true },
      _avg: { value: true },
      _count: true,
    }),
  ]);

  const hasMore = fetched.length > take;
  const items = hasMore ? fetched.slice(0, take) : fetched;
  const nextCursor = hasMore ? (items[items.length - 1]?.id ?? null) : null;

  return {
    items,
    total,
    nextCursor,
    summary: {
      count: agg._count,
      min: agg._min.value,
      max: agg._max.value,
      avg: agg._avg.value !== null ? Number(agg._avg.value.toFixed(2)) : null,
    },
  };
}

export async function listSensorReadingsForAggregation(
  options: {
    farmId: string;
    deviceId?: string;
    sensorType: SensorType;
    from: Date;
    to: Date;
  },
  db: DbClient = getPrismaClient(),
): Promise<Array<{ value: number; recordedAt: Date; deviceRecordedAt: Date | null }>> {
  return db.sensorReading.findMany({
    where: {
      recordedAt: { gte: options.from, lte: options.to },
      sensor: {
        sensorType: options.sensorType,
        device: {
          farmId: options.farmId,
          ...(options.deviceId ? { id: options.deviceId } : {}),
        },
      },
    },
    select: {
      value: true,
      recordedAt: true,
      deviceRecordedAt: true,
    },
    orderBy: { recordedAt: "asc" },
    take: 25_000,
  });
}

export async function deleteSensorReadingsBefore(
  cutoffDate: Date,
  db: DbClient = getPrismaClient(),
): Promise<number> {
  const result = await db.sensorReading.deleteMany({
    where: {
      recordedAt: { lt: cutoffDate },
    },
  });
  return result.count;
}

export async function getFarmDevicesWithLatestReadings(
  farmId: string,
  db: DbClient = getPrismaClient(),
): Promise<FarmDeviceWithLatestSensors[]> {
  return db.iotDevice.findMany({
    where: { farmId },
    orderBy: { createdAt: "asc" },
    include: {
      sensors: {
        where: { isActive: true },
        orderBy: { sensorType: "asc" },
        include: {
          readings: {
            orderBy: [{ deviceRecordedAt: "desc" }, { recordedAt: "desc" }],
            take: 2,
          },
        },
      },
    },
  });
}
