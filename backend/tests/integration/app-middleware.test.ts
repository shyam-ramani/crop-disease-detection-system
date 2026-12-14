import express from "express";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { z } from "zod";
import { app, createApp } from "../../src/app.js";
import { errorMiddleware } from "../../src/middlewares/error.middleware.js";
import { createRateLimiter } from "../../src/middlewares/rate-limit.middleware.js";
import { requestIdMiddleware } from "../../src/middlewares/request-id.middleware.js";
import { getValidated, validateRequest } from "../../src/middlewares/validate.middleware.js";
import * as healthService from "../../src/services/health.service.js";

describe("Core Express middleware & security integration", () => {
  it("returns standardized HTTP 404 for unknown API routes", async () => {
    const response = await request(app).get("/api/v1/non-existent-route");

    expect(response.status).toBe(404);
    expect(response.body).toMatchObject({
      success: false,
      error: {
        code: "ROUTE_NOT_FOUND",
      },
    });
    expect(typeof response.body.requestId).toBe("string");
  });

  it("returns safe HTTP 400 INVALID_JSON for malformed JSON payloads", async () => {
    const response = await request(app)
      .post("/api/v1/health")
      .set("Content-Type", "application/json")
      .send('{"invalid": }');

    expect(response.status).toBe(400);
    expect(response.body).toMatchObject({
      success: false,
      message: "Malformed JSON request payload",
      error: {
        code: "INVALID_JSON",
      },
    });
    expect(typeof response.body.requestId).toBe("string");
  });

  it("generates a request ID and sets x-request-id response header", async () => {
    const response = await request(app).get("/api/v1/health");

    const headerId = response.headers["x-request-id"];
    expect(typeof headerId).toBe("string");
    expect(headerId).toBeTruthy();

    const customResponse = await request(app)
      .get("/api/v1/health")
      .set("x-request-id", "client-trace-123");
    expect(customResponse.headers["x-request-id"]).toBe("client-trace-123");
  });

  it("sets Helmet security headers", async () => {
    const response = await request(app).get("/api/v1/health");

    expect(response.headers["x-content-type-options"]).toBe("nosniff");
    expect(response.headers["x-frame-options"]).toBe("SAMEORIGIN");
    expect(response.headers["x-powered-by"]).toBeUndefined();
  });

  it("allows configured CORS origins and rejects disallowed origins", async () => {
    const allowedResponse = await request(app)
      .get("/api/v1/health")
      .set("Origin", "http://localhost:5173");

    expect(allowedResponse.status).toBe(200);
    expect(allowedResponse.headers["access-control-allow-origin"]).toBe("http://localhost:5173");
    expect(allowedResponse.headers["access-control-allow-credentials"]).toBe("true");

    const disallowedResponse = await request(app)
      .get("/api/v1/health")
      .set("Origin", "https://malicious.example.com");

    expect(disallowedResponse.status).toBe(403);
    expect(disallowedResponse.body).toMatchObject({
      success: false,
      error: {
        code: "FORBIDDEN",
      },
    });
  });

  it("enforces rate limiting and returns standardized HTTP 429", async () => {
    const rateLimitedApp = createApp({
      rateLimiter: createRateLimiter({ windowMs: 60_000, max: 2 }),
      enableDocs: false,
    });

    const first = await request(rateLimitedApp).get("/api/v1/health");
    const second = await request(rateLimitedApp).get("/api/v1/health");
    const third = await request(rateLimitedApp).get("/api/v1/health");

    expect(first.status).toBe(200);
    expect(second.status).toBe(200);
    expect(third.status).toBe(429);
    expect(third.body).toMatchObject({
      success: false,
      error: {
        code: "RATE_LIMIT_EXCEEDED",
      },
    });
    expect(typeof third.body.requestId).toBe("string");
  });

  it("sanitizes unexpected server errors and never leaks sensitive details", async () => {
    const spy = vi.spyOn(healthService, "getLivenessStatus").mockImplementationOnce(() => {
      throw new Error("FATAL: postgresql://admin:secretpassword@internal-db:5432/prod");
    });

    const response = await request(app).get("/api/v1/health");

    expect(spy).toHaveBeenCalledTimes(1);
    expect(response.status).toBe(500);
    expect(response.body).toMatchObject({
      success: false,
      message: "An unexpected internal server error occurred",
      error: {
        code: "INTERNAL_SERVER_ERROR",
      },
    });
    const serialized = JSON.stringify(response.body);
    expect(serialized).not.toContain("secretpassword");
    expect(serialized).not.toContain("postgresql://");
    expect(serialized).not.toContain("at ");
  });

  it("validates HTTP request body/query via validateRequest middleware in Express 5", async () => {
    const testApp = express();
    testApp.use(requestIdMiddleware);
    testApp.use(express.json());
    testApp.post(
      "/test-validation",
      validateRequest({
        body: z.object({ cropName: z.string().min(2) }),
        query: z.object({ page: z.coerce.number().int().positive().default(1) }),
      }),
      (req, res) => {
        const validated = getValidated<{ cropName: string }, { page: number }>(req);
        res.status(200).json({ success: true, validated });
      },
    );
    testApp.use(errorMiddleware);

    const badResponse = await request(testApp)
      .post("/test-validation?page=0")
      .send({ cropName: "x" });

    expect(badResponse.status).toBe(400);
    expect(badResponse.body).toMatchObject({
      success: false,
      message: "Validation failed",
      error: {
        code: "VALIDATION_ERROR",
      },
    });

    const goodResponse = await request(testApp)
      .post("/test-validation?page=2")
      .send({ cropName: "Tomato" });

    expect(goodResponse.status).toBe(200);
    expect(goodResponse.body).toEqual({
      success: true,
      validated: {
        body: { cropName: "Tomato" },
        query: { page: 2 },
      },
    });
  });
});
