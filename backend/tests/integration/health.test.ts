import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as database from "../../src/config/database.js";

describe("Health & OpenAPI endpoints (mocked DB readiness)", () => {
  it("GET /api/v1/health returns HTTP 200 with standardized format", async () => {
    const response = await request(app).get("/api/v1/health");

    expect(response.status).toBe(200);
    expect(response.body).toMatchObject({
      success: true,
      message: "Service is healthy",
      data: {
        status: "healthy",
      },
    });
    expect(typeof response.body.data.timestamp).toBe("string");
    expect(Number.isNaN(Date.parse(response.body.data.timestamp))).toBe(false);
    expect(typeof response.body.data.uptime).toBe("number");
    expect(response.body.data.uptime).toBeGreaterThanOrEqual(0);
  });

  it("GET /api/v1/health/ready returns HTTP 200 when database is available (mocked)", async () => {
    const healthSpy = vi.spyOn(database, "checkDatabaseHealth").mockResolvedValueOnce(true);

    const response = await request(app).get("/api/v1/health/ready");

    expect(healthSpy).toHaveBeenCalledTimes(1);
    expect(response.status).toBe(200);
    expect(response.body).toMatchObject({
      success: true,
      message: "Service is ready",
      data: {
        status: "ready",
        checks: {
          database: "connected",
        },
      },
    });
  });

  it("GET /api/v1/health/ready returns HTTP 503 without internal DB details when database is unavailable (mocked)", async () => {
    const healthSpy = vi.spyOn(database, "checkDatabaseHealth").mockResolvedValueOnce(false);

    const response = await request(app).get("/api/v1/health/ready");

    expect(healthSpy).toHaveBeenCalledTimes(1);
    expect(response.status).toBe(503);
    expect(response.body).toMatchObject({
      success: false,
      message: "Service is not ready",
      error: {
        code: "DATABASE_UNAVAILABLE",
        details: {
          status: "not_ready",
          checks: {
            database: "unavailable",
          },
        },
      },
    });
    expect(typeof response.body.requestId).toBe("string");
  });

  it("exposes OpenAPI specification and Swagger UI in non-production environments", async () => {
    const specResponse = await request(app).get("/api-docs.json");
    expect(specResponse.status).toBe(200);
    expect(specResponse.body.openapi).toBe("3.0.3");
    expect(specResponse.body.paths).toHaveProperty("/api/v1/health");
    expect(specResponse.body.paths).toHaveProperty("/api/v1/health/ready");

    const uiResponse = await request(app).get("/api-docs/");
    expect(uiResponse.status).toBe(200);
    expect(uiResponse.text).toContain("Swagger UI");
  });
});
