import { env } from "../config/env.js";

export function createOpenApiSpec(apiPrefix: string = env.API_PREFIX): Record<string, unknown> {
  const healthPath = `${apiPrefix}/health`;
  const readyPath = `${apiPrefix}/health/ready`;

  return {
    openapi: "3.0.3",
    info: {
      title: "Smart Crop Health API",
      version: "1.0.0",
      description:
        "Backend API foundation for Smart Crop Health (Phase 1.1). Only currently implemented health endpoints are documented.",
    },
    servers: [
      {
        url: `http://localhost:${env.PORT}`,
        description: "Local development server",
      },
    ],
    tags: [
      {
        name: "Health",
        description: "Service liveness and dependency readiness probes",
      },
    ],
    paths: {
      [healthPath]: {
        get: {
          tags: ["Health"],
          summary: "Liveness check",
          description:
            "Confirms that the backend Node.js HTTP process is running. Does not depend on database availability.",
          responses: {
            "200": {
              description: "Service process is operational",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/LivenessResponse" },
                  example: {
                    success: true,
                    message: "Service is healthy",
                    data: {
                      status: "healthy",
                      timestamp: "2026-12-14T08:00:00.000Z",
                      uptime: 120,
                    },
                  },
                },
              },
            },
            "429": {
              description: "Rate limit exceeded",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                  example: {
                    success: false,
                    message: "Too many requests, please try again later",
                    error: {
                      code: "RATE_LIMIT_EXCEEDED",
                    },
                    requestId: "550e8400-e29b-41d4-a716-446655440000",
                  },
                },
              },
            },
            "500": {
              description: "Unexpected internal server error",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                  example: {
                    success: false,
                    message: "An unexpected internal server error occurred",
                    error: {
                      code: "INTERNAL_SERVER_ERROR",
                    },
                    requestId: "550e8400-e29b-41d4-a716-446655440000",
                  },
                },
              },
            },
          },
        },
      },
      [readyPath]: {
        get: {
          tags: ["Health"],
          summary: "Readiness check",
          description:
            "Verifies whether required infrastructure dependencies (PostgreSQL) are available.",
          responses: {
            "200": {
              description: "Service and required dependencies are ready",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ReadinessResponse" },
                  example: {
                    success: true,
                    message: "Service is ready",
                    data: {
                      status: "ready",
                      timestamp: "2026-12-14T08:00:00.000Z",
                      uptime: 120,
                      checks: {
                        database: "connected",
                      },
                    },
                  },
                },
              },
            },
            "503": {
              description: "Required dependencies are unavailable",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                  example: {
                    success: false,
                    message: "Service is not ready",
                    error: {
                      code: "DATABASE_UNAVAILABLE",
                      details: {
                        status: "not_ready",
                        timestamp: "2026-12-14T08:00:00.000Z",
                        uptime: 120,
                        checks: {
                          database: "unavailable",
                        },
                      },
                    },
                    requestId: "550e8400-e29b-41d4-a716-446655440000",
                  },
                },
              },
            },
            "429": {
              description: "Rate limit exceeded",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
          },
        },
      },
    },
    components: {
      schemas: {
        LivenessResponse: {
          type: "object",
          required: ["success", "message", "data"],
          properties: {
            success: { type: "boolean", example: true },
            message: { type: "string", example: "Service is healthy" },
            data: {
              type: "object",
              required: ["status", "timestamp", "uptime"],
              properties: {
                status: { type: "string", enum: ["healthy"] },
                timestamp: { type: "string", format: "date-time" },
                uptime: { type: "integer", minimum: 0 },
              },
            },
          },
        },
        ReadinessResponse: {
          type: "object",
          required: ["success", "message", "data"],
          properties: {
            success: { type: "boolean", example: true },
            message: { type: "string", example: "Service is ready" },
            data: {
              type: "object",
              required: ["status", "timestamp", "uptime", "checks"],
              properties: {
                status: { type: "string", enum: ["ready"] },
                timestamp: { type: "string", format: "date-time" },
                uptime: { type: "integer", minimum: 0 },
                checks: {
                  type: "object",
                  required: ["database"],
                  properties: {
                    database: { type: "string", enum: ["connected", "unavailable"] },
                  },
                },
              },
            },
          },
        },
        ErrorResponse: {
          type: "object",
          required: ["success", "message", "error"],
          properties: {
            success: { type: "boolean", example: false },
            message: { type: "string", example: "Validation failed" },
            error: {
              type: "object",
              required: ["code"],
              properties: {
                code: { type: "string", example: "VALIDATION_ERROR" },
                details: {},
              },
            },
            requestId: { type: "string", example: "550e8400-e29b-41d4-a716-446655440000" },
          },
        },
      },
    },
  };
}
