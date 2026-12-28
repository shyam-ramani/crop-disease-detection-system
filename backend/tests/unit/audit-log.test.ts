import { describe, expect, it, vi } from "vitest";
import { AppError } from "../../src/errors/AppError.js";
import * as auditLogRepository from "../../src/repositories/audit-log.repository.js";
import { recordAuditEvent, sanitizeAuditMetadata } from "../../src/services/audit-log.service.js";

describe("Audit logging service", () => {
  it("redacts nested sensitive credentials and tokens in audit metadata", () => {
    const sanitized = sanitizeAuditMetadata({
      farmId: "farm-1",
      password: "super-secret-password",
      refreshToken: "rt-123",
      nested: {
        secretAccessKey: "aws-secret",
        authorization: "Bearer abc",
        safeField: "cotton",
      },
    }) as Record<string, unknown>;

    expect(sanitized.farmId).toBe("farm-1");
    expect(sanitized.password).toBe("[REDACTED]");
    expect(sanitized.refreshToken).toBe("[REDACTED]");
    expect(sanitized.nested).toEqual({
      secretAccessKey: "[REDACTED]",
      authorization: "[REDACTED]",
      safeField: "cotton",
    });
  });

  it("persists sanitized metadata through auditLogRepository.createAuditLog", async () => {
    const createSpy = vi.spyOn(auditLogRepository, "createAuditLog").mockResolvedValueOnce({
      id: "audit-1",
      actorId: "user-1",
      actorRole: "FARMER",
      action: "FARM_CREATED",
      resourceType: "FARM",
      resourceId: "farm-1",
      status: "SUCCESS",
      ipAddress: "127.0.0.1",
      userAgent: "vitest",
      requestId: "req-1",
      metadata: { name: "Plot A" },
      createdAt: new Date(),
    });

    await recordAuditEvent({
      actorId: "user-1",
      actorRole: "FARMER",
      action: "FARM_CREATED",
      resourceType: "FARM",
      resourceId: "farm-1",
      ipAddress: "127.0.0.1",
      userAgent: "vitest",
      requestId: "req-1",
      metadata: { name: "Plot A", apiKey: "secret-key" },
    });

    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        actorId: "user-1",
        action: "FARM_CREATED",
        status: "SUCCESS",
        metadata: { name: "Plot A", apiKey: "[REDACTED]" },
      }),
    );
  });

  it("does not throw when the database is unconfigured or audit insert fails", async () => {
    vi.spyOn(auditLogRepository, "createAuditLog").mockRejectedValueOnce(
      AppError.serviceUnavailable("Database is not configured"),
    );

    await expect(
      recordAuditEvent({
        action: "AUTH_LOGIN_SUCCESS",
        resourceType: "USER",
        resourceId: "user-1",
      }),
    ).resolves.toBeUndefined();

    vi.spyOn(auditLogRepository, "createAuditLog").mockRejectedValueOnce(
      new Error("Temporary DB connection issue"),
    );

    await expect(
      recordAuditEvent({
        action: "AUTH_LOGIN_SUCCESS",
        resourceType: "USER",
        resourceId: "user-1",
      }),
    ).resolves.toBeUndefined();
  });
});
