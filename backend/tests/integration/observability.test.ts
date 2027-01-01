import request from "supertest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as databaseConfig from "../../src/config/database.js";
import * as aiService from "../../src/services/ai.service.js";
import {
  recordStorageFailureMetric,
  recordTelemetryIngestionMetric,
  resetRuntimeMetrics,
} from "../../src/services/metrics.service.js";
import { signAccessToken } from "../../src/utils/token.js";

function makeToken(role: "FARMER" | "ADMIN" | "AGRONOMIST"): string {
  return signAccessToken({
    id: "550e8400-e29b-41d4-a716-446655440000",
    email: `${role.toLowerCase()}@example.com`,
    role,
  });
}

describe("Phase 15 operational observability and metrics", () => {
  afterEach(() => {
    resetRuntimeMetrics();
    vi.restoreAllMocks();
  });

  it("enforces ADMIN/AGRONOMIST authorization on GET /api/v1/health/metrics", async () => {
    const unauth = await request(app).get("/api/v1/health/metrics");
    expect(unauth.status).toBe(401);

    const farmerRes = await request(app)
      .get("/api/v1/health/metrics")
      .set("Authorization", `Bearer ${makeToken("FARMER")}`);
    expect(farmerRes.status).toBe(403);
  });

  it("reports dependency health, HTTP latency stats, telemetry counts, and storage failures", async () => {
    resetRuntimeMetrics();
    recordTelemetryIngestionMetric({ accepted: true, insertedCount: 4, deduplicatedCount: 1 });
    recordTelemetryIngestionMetric({ accepted: false, insertedCount: 0, deduplicatedCount: 0 });
    recordStorageFailureMetric();

    vi.spyOn(databaseConfig, "checkDatabaseHealth").mockResolvedValueOnce(true);
    vi.spyOn(aiService, "getAiServiceStatus").mockResolvedValueOnce({
      configuredProvider: "mock",
      fallbackEnabled: false,
      health: { available: true, provider: "MOCK", details: "Mock active" },
    });

    // Generate HTTP metric sample first
    await request(app).get("/api/v1/health");

    const res = await request(app)
      .get("/api/v1/health/metrics")
      .set("Authorization", `Bearer ${makeToken("ADMIN")}`);

    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
    expect(res.body.data.dependencies.database).toBe("connected");
    expect(res.body.data.dependencies.aiService.health.available).toBe(true);
    expect(res.body.data.http.requestsTotal).toBeGreaterThanOrEqual(1);
    expect(res.body.data.telemetry).toEqual({
      messagesTotal: 2,
      acceptedReadingsTotal: 4,
      rejectedMessagesTotal: 1,
      deduplicatedReadingsTotal: 1,
    });
    expect(res.body.data.storage.failuresTotal).toBe(1);
  });
});
