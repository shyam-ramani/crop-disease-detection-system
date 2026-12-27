import type { AuditLog, AuditStatus, Prisma, UserRole } from "@prisma/client";
import { getPrismaClient } from "../config/database.js";
import { DEFAULT_PAGE_SIZE } from "../constants/index.js";
import type { DbClient } from "./user.repository.js";

export interface CreateAuditLogData {
  actorId?: string | null;
  actorRole?: UserRole | null;
  action: string;
  resourceType: string;
  resourceId?: string | null;
  status?: AuditStatus;
  ipAddress?: string | null;
  userAgent?: string | null;
  requestId?: string | null;
  metadata?: Prisma.InputJsonValue;
}

export async function createAuditLog(
  data: CreateAuditLogData,
  db: DbClient = getPrismaClient(),
): Promise<AuditLog> {
  return db.auditLog.create({
    data: {
      actorId: data.actorId ?? null,
      actorRole: data.actorRole ?? null,
      action: data.action,
      resourceType: data.resourceType,
      resourceId: data.resourceId ?? null,
      status: data.status ?? "SUCCESS",
      ipAddress: data.ipAddress ?? null,
      userAgent: data.userAgent ?? null,
      requestId: data.requestId ?? null,
      ...(data.metadata !== undefined ? { metadata: data.metadata } : {}),
    },
  });
}

export async function listAuditLogsByActor(
  actorId: string,
  options: { skip?: number; take?: number; action?: string } = {},
  db: DbClient = getPrismaClient(),
): Promise<{ items: AuditLog[]; total: number }> {
  const where: Prisma.AuditLogWhereInput = {
    actorId,
    ...(options.action ? { action: options.action } : {}),
  };

  const [items, total] = await Promise.all([
    db.auditLog.findMany({
      where,
      skip: options.skip ?? 0,
      take: options.take ?? DEFAULT_PAGE_SIZE,
      orderBy: { createdAt: "desc" },
    }),
    db.auditLog.count({ where }),
  ]);

  return { items, total };
}
