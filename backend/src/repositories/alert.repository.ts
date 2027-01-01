import type {
  Alert,
  AlertSeverity,
  AlertType,
  NotificationPreference,
  Prisma,
} from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export interface CreateAlertData {
  userId: string;
  farmId?: string | null;
  cropId?: string | null;
  deviceId?: string | null;
  alertType: AlertType;
  severity: AlertSeverity;
  dedupKey?: string | null;
  title: string;
  message: string;
  metadata?: Prisma.InputJsonValue;
}

export interface ListAlertsOptions {
  cursor?: string;
  farmId?: string;
  deviceId?: string;
  alertType?: AlertType;
  severity?: AlertSeverity;
  isRead?: boolean;
  isAcknowledged?: boolean;
  isResolved?: boolean;
  skip?: number;
  take?: number;
}

export interface UpdatePreferencesData {
  inAppEnabled?: boolean;
  emailEnabled?: boolean;
  pushEnabled?: boolean;
  offlineAlerts?: boolean;
  missingTelemetryAlerts?: boolean;
  malfunctionAlerts?: boolean;
  environmentalRiskAlerts?: boolean;
  cooldownMinutes?: number;
}

export async function createAlertRecord(
  data: CreateAlertData,
  db: DbClient = getPrismaClient(),
): Promise<Alert> {
  return db.alert.create({ data });
}

export async function findRecentAlertByDedupKey(
  userId: string,
  dedupKey: string,
  sinceDate: Date,
  db: DbClient = getPrismaClient(),
): Promise<Alert | null> {
  return db.alert.findFirst({
    where: {
      userId,
      dedupKey,
      isResolved: false,
      createdAt: { gte: sinceDate },
    },
    orderBy: { createdAt: "desc" },
  });
}

export async function resolveOpenAlertsByDedupKey(
  userId: string,
  dedupKey: string,
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<number> {
  const res = await db.alert.updateMany({
    where: {
      userId,
      dedupKey,
      isResolved: false,
    },
    data: {
      isResolved: true,
      resolvedAt: now,
    },
  });
  return res.count;
}

export async function findAlertById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<Alert | null> {
  return db.alert.findUnique({ where: { id } });
}

export async function listAlertsForUser(
  userId: string,
  options: ListAlertsOptions = {},
  db: DbClient = getPrismaClient(),
): Promise<{
  items: Alert[];
  total: number;
  unreadCount: number;
  nextCursor: string | null;
}> {
  const where: Prisma.AlertWhereInput = {
    userId,
    ...(options.farmId ? { farmId: options.farmId } : {}),
    ...(options.deviceId ? { deviceId: options.deviceId } : {}),
    ...(options.alertType ? { alertType: options.alertType } : {}),
    ...(options.severity ? { severity: options.severity } : {}),
    ...(options.isRead !== undefined ? { isRead: options.isRead } : {}),
    ...(options.isAcknowledged !== undefined ? { isAcknowledged: options.isAcknowledged } : {}),
    ...(options.isResolved !== undefined ? { isResolved: options.isResolved } : {}),
  };

  const take = options.take ?? DEFAULT_PAGE_SIZE;

  const [fetched, total, unreadCount] = await Promise.all([
    db.alert.findMany({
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
      orderBy: [{ createdAt: "desc" }, { id: "desc" }],
    }),
    db.alert.count({ where }),
    db.alert.count({ where: { userId, isRead: false } }),
  ]);

  const hasMore = fetched.length > take;
  const items = hasMore ? fetched.slice(0, take) : fetched;
  const nextCursor = hasMore ? (items[items.length - 1]?.id ?? null) : null;

  return { items, total, unreadCount, nextCursor };
}

export async function markAlertAsRead(
  id: string,
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<Alert> {
  return db.alert.update({
    where: { id },
    data: { isRead: true, readAt: now },
  });
}

export async function acknowledgeAlertRecord(
  id: string,
  now: Date = new Date(),
  db: DbClient = getPrismaClient(),
): Promise<Alert> {
  return db.alert.update({
    where: { id },
    data: {
      isRead: true,
      readAt: now,
      isAcknowledged: true,
      acknowledgedAt: now,
    },
  });
}

export async function getOrCreatePreferences(
  userId: string,
  db: DbClient = getPrismaClient(),
): Promise<NotificationPreference> {
  const existing = await db.notificationPreference.findUnique({ where: { userId } });
  if (existing) {
    return existing;
  }

  return db.notificationPreference.create({
    data: { userId },
  });
}

export async function upsertPreferences(
  userId: string,
  data: UpdatePreferencesData,
  db: DbClient = getPrismaClient(),
): Promise<NotificationPreference> {
  return db.notificationPreference.upsert({
    where: { userId },
    create: { userId, ...data },
    update: data,
  });
}
