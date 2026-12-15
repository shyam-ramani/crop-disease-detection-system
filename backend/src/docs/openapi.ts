import { env } from "../config/env.js";

export function createOpenApiSpec(apiPrefix: string = env.API_PREFIX): Record<string, unknown> {
  const healthPath = `${apiPrefix}/health`;
  const readyPath = `${apiPrefix}/health/ready`;
  const authBasePath = `${apiPrefix}/auth`;
  const usersBasePath = `${apiPrefix}/users`;

  return {
    openapi: "3.0.3",
    info: {
      title: "Smart Crop Health API",
      version: "1.0.0",
      description:
        "Backend API for Smart Crop Health. Documents implemented Health (Phase 1.1), Authentication (Phase 1.3), and Farmer Profile (Phase 1.4) endpoints.",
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
      {
        name: "Users",
        description: "Farmer profile management and account password updates",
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
      [`${usersBasePath}/profile`]: {
        get: {
          tags: ["Users"],
          summary: "Get the authenticated farmer's profile",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "Farmer profile fetched successfully" },
            "401": { description: "Unauthorized" },
          },
        },
        patch: {
          tags: ["Users"],
          summary: "Update the authenticated farmer's profile and language preference",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/UpdateProfileRequest" },
              },
            },
          },
          responses: {
            "200": { description: "Farmer profile updated successfully" },
            "400": { description: "Validation failed" },
            "401": { description: "Unauthorized" },
          },
        },
      },
      [`${usersBasePath}/password`]: {
        patch: {
          tags: ["Users"],
          summary: "Change the authenticated user's password and revoke active refresh sessions",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ChangePasswordRequest" },
              },
            },
          },
          responses: {
            "200": { description: "Password updated successfully" },
            "400": { description: "Validation failed" },
            "401": { description: "Incorrect current password or unauthorized" },
          },
        },
      },
      [`${usersBasePath}/{id}`]: {
        get: {
          tags: ["Users"],
          summary: "Get a user profile by ID (owner, agronomist, or admin)",
          security: [{ bearerAuth: [] }],
          parameters: [
            {
              name: "id",
              in: "path",
              required: true,
              schema: { type: "string", format: "uuid" },
            },
          ],
          responses: {
            "200": { description: "User profile fetched successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "User not found" },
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
        UpdateProfileRequest: {
          type: "object",
          properties: {
            fullName: { type: "string", minLength: 2, maxLength: 120 },
            phone: { type: "string", nullable: true },
            preferredLanguage: { type: "string", example: "hi" },
            location: { type: "string", nullable: true },
            region: { type: "string", nullable: true },
            experienceYears: { type: "integer", minimum: 0, maximum: 80, nullable: true },
            avatarUrl: { type: "string", format: "uri", nullable: true },
          },
        },
        ChangePasswordRequest: {
          type: "object",
          required: ["currentPassword", "newPassword"],
          properties: {
            currentPassword: { type: "string" },
            newPassword: { type: "string", minLength: 8 },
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
