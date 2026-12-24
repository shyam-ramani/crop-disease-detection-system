import { env } from "../config/env.js";

export function createOpenApiSpec(apiPrefix: string = env.API_PREFIX): Record<string, unknown> {
  const healthPath = `${apiPrefix}/health`;
  const readyPath = `${apiPrefix}/health/ready`;
  const authBasePath = `${apiPrefix}/auth`;
  const usersBasePath = `${apiPrefix}/users`;
  const farmsBasePath = `${apiPrefix}/farms`;
  const cropsBasePath = `${apiPrefix}/crops`;
  const uploadsBasePath = `${apiPrefix}/uploads`;
  const predictionsBasePath = `${apiPrefix}/predictions`;
  const intelligenceBasePath = `${apiPrefix}/intelligence`;

  return {
    openapi: "3.0.3",
    info: {
      title: "Smart Crop Health API",
      version: "1.0.0",
      description:
        "Backend API for Smart Crop Health. Documents implemented Health, Auth, Farmer Profile, Farms, Crops, Uploads, and Disease Predictions & History endpoints.",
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
      {
        name: "Farms",
        description: "Multi-farm CRUD, pagination, filtering, and ownership enforcement",
      },
      {
        name: "Crops",
        description: "Crop varieties and cultivation cycle CRUD scoped to owned farms",
      },
      {
        name: "Uploads",
        description: "Crop image upload, validation, retrieval, and storage lifecycle",
      },
      {
        name: "Predictions",
        description: "AI disease inference, recommendations, and prediction history",
      },
      {
        name: "Intelligence",
        description: "Disease knowledge base, evidence-based severity, and grounded guidance",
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
      [farmsBasePath]: {
        get: {
          tags: ["Farms"],
          summary: "List farms owned by the authenticated farmer",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
            {
              name: "limit",
              in: "query",
              schema: { type: "integer", minimum: 1, maximum: 100, default: 10 },
            },
            { name: "search", in: "query", schema: { type: "string" } },
            { name: "soilType", in: "query", schema: { type: "string" } },
            { name: "irrigationType", in: "query", schema: { type: "string" } },
          ],
          responses: {
            "200": { description: "Paginated list of farms" },
            "401": { description: "Unauthorized" },
          },
        },
        post: {
          tags: ["Farms"],
          summary: "Create a new farm for the authenticated farmer",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/CreateFarmRequest" },
              },
            },
          },
          responses: {
            "201": { description: "Farm created successfully" },
            "400": { description: "Validation failed" },
            "401": { description: "Unauthorized" },
          },
        },
      },
      [`${farmsBasePath}/{id}`]: {
        get: {
          tags: ["Farms"],
          summary: "Get a farm by ID",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Farm fetched successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Farm not found" },
          },
        },
        patch: {
          tags: ["Farms"],
          summary: "Update a farm owned by the authenticated farmer",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/UpdateFarmRequest" },
              },
            },
          },
          responses: {
            "200": { description: "Farm updated successfully" },
            "400": { description: "Validation failed" },
            "403": { description: "Forbidden" },
            "404": { description: "Farm not found" },
          },
        },
        delete: {
          tags: ["Farms"],
          summary: "Delete a farm owned by the authenticated farmer",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Farm deleted successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Farm not found" },
          },
        },
      },
      [`${cropsBasePath}/varieties`]: {
        get: {
          tags: ["Crops"],
          summary: "List supported crop varieties catalog",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "Crop varieties fetched successfully" },
            "401": { description: "Unauthorized" },
          },
        },
      },
      [cropsBasePath]: {
        get: {
          tags: ["Crops"],
          summary: "List crops across owned farms or filtered by farmId/status/search",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
            {
              name: "limit",
              in: "query",
              schema: { type: "integer", minimum: 1, maximum: 100, default: 10 },
            },
            { name: "farmId", in: "query", schema: { type: "string", format: "uuid" } },
            {
              name: "status",
              in: "query",
              schema: { type: "string", enum: ["PLANNED", "ACTIVE", "HARVESTED", "FAILED"] },
            },
            { name: "search", in: "query", schema: { type: "string" } },
          ],
          responses: {
            "200": { description: "Paginated list of crops" },
            "403": { description: "Forbidden" },
            "404": { description: "Farm not found (when farmId filter does not exist)" },
          },
        },
        post: {
          tags: ["Crops"],
          summary: "Create a crop / cultivation cycle on an owned farm",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/CreateCropRequest" },
              },
            },
          },
          responses: {
            "201": { description: "Crop created successfully" },
            "400": { description: "Validation failed" },
            "403": { description: "Forbidden" },
            "404": { description: "Farm or crop variety not found" },
          },
        },
      },
      [`${cropsBasePath}/{id}`]: {
        get: {
          tags: ["Crops"],
          summary: "Get crop details by ID",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Crop fetched successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop not found" },
          },
        },
        patch: {
          tags: ["Crops"],
          summary: "Update crop details or harvest status",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/UpdateCropRequest" },
              },
            },
          },
          responses: {
            "200": { description: "Crop updated successfully" },
            "400": { description: "Validation failed" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop or crop variety not found" },
          },
        },
        delete: {
          tags: ["Crops"],
          summary: "Delete a crop from an owned farm",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Crop deleted successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop not found" },
          },
        },
      },
      [uploadsBasePath]: {
        get: {
          tags: ["Uploads"],
          summary: "List crop images uploaded by the authenticated farmer",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
            {
              name: "limit",
              in: "query",
              schema: { type: "integer", minimum: 1, maximum: 100, default: 10 },
            },
            { name: "farmId", in: "query", schema: { type: "string", format: "uuid" } },
            { name: "cropId", in: "query", schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Paginated list of uploaded crop images" },
          },
        },
        post: {
          tags: ["Uploads"],
          summary: "Upload a crop image (JPEG, PNG, or WebP)",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "multipart/form-data": {
                schema: {
                  type: "object",
                  required: ["image"],
                  properties: {
                    image: { type: "string", format: "binary" },
                    farmId: { type: "string", format: "uuid" },
                    cropId: { type: "string", format: "uuid" },
                  },
                },
              },
            },
          },
          responses: {
            "201": { description: "Crop image uploaded successfully" },
            "400": { description: "Missing file, invalid MIME type, or corrupted signature" },
            "403": { description: "Forbidden" },
            "413": { description: "File exceeds maximum allowed upload size" },
          },
        },
      },
      [`${uploadsBasePath}/{id}`]: {
        get: {
          tags: ["Uploads"],
          summary: "Get uploaded crop image metadata",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Crop image metadata fetched successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop image not found" },
          },
        },
        delete: {
          tags: ["Uploads"],
          summary: "Delete an uploaded crop image and its stored file",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Crop image deleted successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop image not found" },
          },
        },
      },
      [`${uploadsBasePath}/{id}/file`]: {
        get: {
          tags: ["Uploads"],
          summary: "Download/preview the uploaded crop image binary",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Raw image binary stream" },
            "403": { description: "Forbidden" },
            "404": { description: "Crop image not found" },
          },
        },
      },
      [`${predictionsBasePath}/ai-status`]: {
        get: {
          tags: ["Predictions"],
          summary: "Check active AI inference provider (mock or FastAPI) and availability",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "AI inference status fetched successfully" },
          },
        },
      },
      [`${predictionsBasePath}/summary`]: {
        get: {
          tags: ["Predictions"],
          summary: "Get farmer prediction summary counts for dashboard KPIs",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "Prediction summary fetched successfully" },
          },
        },
      },
      [predictionsBasePath]: {
        get: {
          tags: ["Predictions"],
          summary: "List farmer disease prediction history with filters & pagination",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
            {
              name: "limit",
              in: "query",
              schema: { type: "integer", minimum: 1, maximum: 100, default: 10 },
            },
            { name: "farmId", in: "query", schema: { type: "string", format: "uuid" } },
            { name: "cropId", in: "query", schema: { type: "string", format: "uuid" } },
            {
              name: "status",
              in: "query",
              schema: { type: "string", enum: ["PENDING", "COMPLETED", "FAILED"] },
            },
            { name: "isHealthy", in: "query", schema: { type: "boolean" } },
            { name: "search", in: "query", schema: { type: "string" } },
          ],
          responses: {
            "200": { description: "Paginated prediction history" },
          },
        },
        post: {
          tags: ["Predictions"],
          summary: "Run AI disease diagnosis on uploaded crop image(s) and persist result",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    imageId: { type: "string", format: "uuid" },
                    imageIds: {
                      type: "array",
                      items: { type: "string", format: "uuid" },
                      maxItems: 5,
                    },
                    farmId: { type: "string", format: "uuid" },
                    cropId: { type: "string", format: "uuid" },
                    cropName: { type: "string" },
                    region: { type: "string" },
                    fieldEvidence: {
                      type: "object",
                      properties: {
                        estimatedAffectedLeafPercent: { type: "number", minimum: 0, maximum: 100 },
                        fieldSpread: {
                          type: "string",
                          enum: ["SINGLE_LEAF", "ISOLATED_PLANTS", "PATCHY_AREA", "WIDESPREAD"],
                        },
                        symptomProgression: {
                          type: "string",
                          enum: ["EARLY", "MODERATE", "ADVANCED"],
                        },
                        systemicSymptomsObserved: { type: "boolean" },
                      },
                    },
                  },
                },
              },
            },
          },
          responses: {
            "201": { description: "Disease prediction completed and saved" },
            "400": { description: "Validation error" },
            "403": { description: "Forbidden" },
            "404": { description: "Image, farm, or crop not found" },
            "502": { description: "External AI inference service failure" },
          },
        },
      },
      [`${predictionsBasePath}/{id}`]: {
        get: {
          tags: ["Predictions"],
          summary: "Get prediction details, images, and recommendations by ID",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Prediction fetched successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Prediction not found" },
          },
        },
        delete: {
          tags: ["Predictions"],
          summary: "Delete a prediction from history",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } },
          ],
          responses: {
            "200": { description: "Prediction deleted successfully" },
            "403": { description: "Forbidden" },
            "404": { description: "Prediction not found" },
          },
        },
      },
      [`${intelligenceBasePath}/diseases`]: {
        get: {
          tags: ["Intelligence"],
          summary: "List disease knowledge base entries with filters & pagination",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
            {
              name: "limit",
              in: "query",
              schema: { type: "integer", minimum: 1, maximum: 100, default: 10 },
            },
            { name: "crop", in: "query", schema: { type: "string" } },
            {
              name: "causalAgentType",
              in: "query",
              schema: {
                type: "string",
                enum: [
                  "FUNGAL",
                  "BACTERIAL",
                  "VIRAL",
                  "PEST",
                  "ABIOTIC",
                  "NUTRIENT",
                  "MIXED",
                  "HEALTHY",
                ],
              },
            },
            { name: "verifiedOnly", in: "query", schema: { type: "boolean" } },
            { name: "search", in: "query", schema: { type: "string" } },
          ],
          responses: {
            "200": { description: "Paginated disease knowledge entries" },
            "401": { description: "Unauthorized" },
          },
        },
      },
      [`${intelligenceBasePath}/diseases/{crop}/{diseaseKey}`]: {
        get: {
          tags: ["Intelligence"],
          summary: "Retrieve verified disease knowledge and grounded recommendations",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "crop", in: "path", required: true, schema: { type: "string" } },
            { name: "diseaseKey", in: "path", required: true, schema: { type: "string" } },
            { name: "region", in: "query", schema: { type: "string" } },
          ],
          responses: {
            "200": { description: "Disease knowledge entry fetched successfully" },
            "401": { description: "Unauthorized" },
            "404": { description: "Disease knowledge entry not found" },
          },
        },
      },
      [`${intelligenceBasePath}/assess`]: {
        post: {
          tags: ["Intelligence"],
          summary: "Assess severity, evidence-backed recommendations, and farmer explanation",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  required: ["predictedDisease", "isHealthy", "confidence"],
                  properties: {
                    crop: { type: "string" },
                    predictedDisease: { type: "string" },
                    isHealthy: { type: "boolean" },
                    confidence: { type: "number", minimum: 0, maximum: 1 },
                    lowConfidence: { type: "boolean" },
                    region: { type: "string" },
                    fieldEvidence: { type: "object" },
                  },
                },
              },
            },
          },
          responses: {
            "200": { description: "Agricultural intelligence assessment completed" },
            "400": { description: "Validation error" },
            "401": { description: "Unauthorized" },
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
        CreateFarmRequest: {
          type: "object",
          required: ["name"],
          properties: {
            name: { type: "string", minLength: 2, maxLength: 120 },
            locationName: { type: "string", nullable: true },
            latitude: { type: "number", minimum: -90, maximum: 90, nullable: true },
            longitude: { type: "number", minimum: -180, maximum: 180, nullable: true },
            areaHectares: { type: "number", exclusiveMinimum: 0, nullable: true },
            soilType: { type: "string", nullable: true },
            irrigationType: { type: "string", nullable: true },
            notes: { type: "string", nullable: true },
          },
        },
        UpdateFarmRequest: {
          type: "object",
          properties: {
            name: { type: "string", minLength: 2, maxLength: 120 },
            locationName: { type: "string", nullable: true },
            latitude: { type: "number", minimum: -90, maximum: 90, nullable: true },
            longitude: { type: "number", minimum: -180, maximum: 180, nullable: true },
            areaHectares: { type: "number", exclusiveMinimum: 0, nullable: true },
            soilType: { type: "string", nullable: true },
            irrigationType: { type: "string", nullable: true },
            notes: { type: "string", nullable: true },
          },
        },
        CreateCropRequest: {
          type: "object",
          required: ["farmId", "cropName"],
          properties: {
            farmId: { type: "string", format: "uuid" },
            varietyId: { type: "string", format: "uuid", nullable: true },
            cropName: { type: "string", minLength: 2, maxLength: 120 },
            varietyName: { type: "string", nullable: true },
            status: { type: "string", enum: ["PLANNED", "ACTIVE", "HARVESTED", "FAILED"] },
            plantedAt: { type: "string", format: "date-time", nullable: true },
            expectedHarvestAt: { type: "string", format: "date-time", nullable: true },
            areaHectares: { type: "number", exclusiveMinimum: 0, nullable: true },
            notes: { type: "string", nullable: true },
          },
        },
        UpdateCropRequest: {
          type: "object",
          properties: {
            varietyId: { type: "string", format: "uuid", nullable: true },
            cropName: { type: "string", minLength: 2, maxLength: 120 },
            varietyName: { type: "string", nullable: true },
            status: { type: "string", enum: ["PLANNED", "ACTIVE", "HARVESTED", "FAILED"] },
            plantedAt: { type: "string", format: "date-time", nullable: true },
            expectedHarvestAt: { type: "string", format: "date-time", nullable: true },
            actualHarvestAt: { type: "string", format: "date-time", nullable: true },
            areaHectares: { type: "number", exclusiveMinimum: 0, nullable: true },
            notes: { type: "string", nullable: true },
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
