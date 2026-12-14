import { env } from "../config/env.js";

export function createOpenApiSpec(apiPrefix: string = env.API_PREFIX): Record<string, unknown> {
  const healthPath = `${apiPrefix}/health`;
  const readyPath = `${apiPrefix}/health/ready`;
  const authBasePath = `${apiPrefix}/auth`;

  return {
    openapi: "3.0.3",
    info: {
      title: "Smart Crop Health API",
      version: "1.0.0",
      description:
        "Backend API for Smart Crop Health. Documents implemented Health (Phase 1.1) and Authentication (Phase 1.3) endpoints.",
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
      {
        name: "Auth",
        description: "Farmer registration, login, session refresh, and logout",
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
            "500": {
              description: "Unexpected internal server error",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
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
                },
              },
            },
            "503": {
              description: "Required dependencies are unavailable",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
          },
        },
      },
      [`${authBasePath}/register`]: {
        post: {
          tags: ["Auth"],
          summary: "Register a new farmer account",
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/RegisterRequest" },
              },
            },
          },
          responses: {
            "201": {
              description:
                "Account created; returns user and JWT access token, sets HttpOnly refresh cookie",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/AuthSessionResponse" },
                },
              },
            },
            "400": {
              description: "Validation failed",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
            "409": {
              description: "Email already registered",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
          },
        },
      },
      [`${authBasePath}/login`]: {
        post: {
          tags: ["Auth"],
          summary: "Authenticate with email and password",
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/LoginRequest" },
              },
            },
          },
          responses: {
            "200": {
              description:
                "Authenticated; returns user and JWT access token, sets HttpOnly refresh cookie",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/AuthSessionResponse" },
                },
              },
            },
            "401": {
              description: "Invalid email or password",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
          },
        },
      },
      [`${authBasePath}/refresh`]: {
        post: {
          tags: ["Auth"],
          summary: "Rotate refresh token and issue a new access token",
          responses: {
            "200": {
              description: "New access token issued and refresh cookie rotated",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/RefreshResponse" },
                },
              },
            },
            "401": {
              description: "Missing, expired, or revoked refresh token",
              content: {
                "application/json": {
                  schema: { $ref: "#/components/schemas/ErrorResponse" },
                },
              },
            },
          },
        },
      },
      [`${authBasePath}/logout`]: {
        post: {
          tags: ["Auth"],
          summary: "Revoke refresh token and clear auth cookie",
          responses: {
            "200": {
              description: "Logged out successfully",
            },
          },
        },
      },
      [`${authBasePath}/me`]: {
        get: {
          tags: ["Auth"],
          summary: "Get the currently authenticated user",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "Current user profile fetched successfully",
            },
            "401": {
              description: "Unauthorized",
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
      securitySchemes: {
        bearerAuth: {
          type: "http",
          scheme: "bearer",
          bearerFormat: "JWT",
        },
      },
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
        RegisterRequest: {
          type: "object",
          required: ["email", "password", "fullName"],
          properties: {
            email: { type: "string", format: "email" },
            password: { type: "string", minLength: 8 },
            fullName: { type: "string", minLength: 2 },
            preferredLanguage: { type: "string", default: "en" },
          },
        },
        LoginRequest: {
          type: "object",
          required: ["email", "password"],
          properties: {
            email: { type: "string", format: "email" },
            password: { type: "string" },
          },
        },
        AuthSessionResponse: {
          type: "object",
          required: ["success", "message", "data"],
          properties: {
            success: { type: "boolean", example: true },
            message: { type: "string" },
            data: {
              type: "object",
              required: ["user", "accessToken"],
              properties: {
                user: { type: "object" },
                accessToken: { type: "string" },
              },
            },
          },
        },
        RefreshResponse: {
          type: "object",
          required: ["success", "message", "data"],
          properties: {
            success: { type: "boolean", example: true },
            message: { type: "string" },
            data: {
              type: "object",
              required: ["accessToken"],
              properties: {
                accessToken: { type: "string" },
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
