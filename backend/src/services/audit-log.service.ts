import type { AuditStatus, Prisma, UserRole } from "@prisma/client";
import { logger } from "../config/logger.js";
import { AppError } from "../errors/AppError.js";
import { createAuditLog } from "../repositories/audit-log.repository.js";

export interface RecordAuditEventInput {
  actorId?: string | null;
  actorRole?: UserRole | null;
  action: string;
  resourceType: string;
  resourceId?: string | null;
  status?: AuditStatus;
  ipAddress?: string | null;
  userAgent?: string | null;
  requestId?: string | null;
  metadata?: Record<string, unknown>;
}

const SENSITIVE_KEY_PATTERN =
  /password|token|secret|apikey|api_key|cookie|authorization|credential/i;

export function sanitizeAuditMetadata(
  raw?: Record<string, unknown>,
): Prisma.InputJsonValue | undefined {
  if (!raw) {
    return undefined;
  }

  const sanitized: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (SENSITIVE_KEY_PATTERN.test(key)) {
      sanitized[key] = "[REDACTED]";
      continue;
    }

    if (value && typeof value === "object" && !Array.isArray(value)) {
      sanitized[key] = sanitizeAuditMetadata(value as Record<string, unknown>);
      continue;
    }

    sanitized[key] = value;
  }

  return sanitized as Prisma.InputJsonValue;
}

function isDatabaseUnconfiguredError(error: unknown): boolean {
  return error instanceof AppError && error.message === "Database is not configured";
}

/**
 * Records a security or domain audit event. Never throws if PostgreSQL is
 * unconfigured in isolated tests or if an auxiliary audit insert fails.
 */
export async function recordAuditEvent(input: RecordAuditEventInput): Promise<void> {
  try {
    await createAuditLog({
      actorId: input.actorId ?? null,
      actorRole: input.actorRole ?? null,
      action: input.action,
      resourceType: input.resourceType,
      resourceId: input.resourceId ?? null,
      status: input.status ?? "SUCCESS",
      ipAddress: input.ipAddress ?? null,
      userAgent: input.userAgent?.slice(0, 300) ?? null,
      requestId: input.requestId ?? null,
      metadata: sanitizeAuditMetadata(input.metadata),
    });
  } catch (error) {
    if (isDatabaseUnconfiguredError(error)) {
      return;
    }

    logger.warn(
      {
        action: input.action,
        resourceType: input.resourceType,
        err: error instanceof Error ? { name: error.name, message: error.message } : undefined,
      },
      "Failed to persist audit log entry",
    );
  }
}
