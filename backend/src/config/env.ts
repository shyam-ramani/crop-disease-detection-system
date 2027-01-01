import { randomBytes } from "node:crypto";
import dotenv from "dotenv";
import { z } from "zod";

if (!process.env.VITEST) {
  dotenv.config({ quiet: true });
}

// Runtime-generated ephemeral secrets for non-production environments when omitted.
// Never ship static fallback secrets; production always requires explicit secrets.
const EPHEMERAL_DEV_ACCESS_SECRET = randomBytes(32).toString("hex");
const EPHEMERAL_DEV_REFRESH_SECRET = randomBytes(32).toString("hex");

const optionalNonEmptyString = z.preprocess(
  (value) => (typeof value === "string" && value.trim() === "" ? undefined : value),
  z.string().optional(),
);

const booleanOrStringSchema = z.preprocess((value) => {
  if (typeof value === "boolean") {
    return value;
  }
  if (typeof value === "string") {
    const normalized = value.trim().toLowerCase();
    if (normalized === "true" || normalized === "1") {
      return true;
    }
    if (normalized === "false" || normalized === "0" || normalized === "") {
      return false;
    }
  }
  return value;
}, z.boolean());

const isValidHttpUrl = (value: string): boolean => {
  try {
    const parsed = new URL(value);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
};

const isValidPostgresUrl = (value: string): boolean => {
  try {
    const parsed = new URL(value);
    return (
      (parsed.protocol === "postgresql:" || parsed.protocol === "postgres:") &&
      parsed.hostname.length > 0
    );
  } catch {
    return false;
  }
};

const durationPattern = /^\d+[smhd]$/;

export const envSchema = z
  .object({
    NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
    PORT: z.coerce.number().int().min(1).max(65535).default(5000),
    DATABASE_URL: optionalNonEmptyString.refine(
      (value) => value === undefined || isValidPostgresUrl(value),
      { message: "Must be a valid PostgreSQL connection URL (postgresql:// or postgres://)" },
    ),
    CLIENT_URL: z
      .string()
      .trim()
      .min(1, "CLIENT_URL must not be empty")
      .default("http://localhost:5173")
      .refine(
        (value) => {
          const origins = value
            .split(",")
            .map((origin) => origin.trim())
            .filter(Boolean);
          return (
            origins.length > 0 &&
            origins.every((origin) => origin !== "*" && isValidHttpUrl(origin))
          );
        },
        {
          message:
            "CLIENT_URL must contain one or more comma-separated http(s) origins without wildcards",
        },
      ),
    API_PREFIX: z
      .string()
      .trim()
      .default("/api/v1")
      .refine((value) => value.startsWith("/") && value.length > 1 && !value.endsWith("/"), {
        message: "API_PREFIX must start with '/' and must not end with '/'",
      }),
    LOG_LEVEL: z
      .enum(["fatal", "error", "warn", "info", "debug", "trace", "silent"])
      .default("info"),
    RATE_LIMIT_WINDOW_MS: z.coerce
      .number()
      .int()
      .positive()
      .default(15 * 60 * 1000),
    RATE_LIMIT_MAX: z.coerce.number().int().positive().default(100),
    AUTH_RATE_LIMIT_MAX: z.coerce.number().int().positive().default(20),
    TRUST_PROXY: booleanOrStringSchema.default(false),

    // Phase 1.3 — Authentication & JWT
    JWT_ACCESS_SECRET: optionalNonEmptyString,
    JWT_REFRESH_SECRET: optionalNonEmptyString,
    JWT_ACCESS_EXPIRES_IN: z
      .string()
      .trim()
      .regex(durationPattern, "Must be a duration like 15m, 1h, or 7d")
      .default("15m"),
    JWT_REFRESH_EXPIRES_IN: z
      .string()
      .trim()
      .regex(durationPattern, "Must be a duration like 15m, 1h, or 7d")
      .default("7d"),
    BCRYPT_ROUNDS: z.coerce.number().int().min(4).max(14).default(10),
    AUTH_COOKIE_SECURE: booleanOrStringSchema.optional(),
    AUTH_COOKIE_SAME_SITE: z.enum(["lax", "strict", "none"]).default("lax"),

    // Phase 1.7 / Phase 3 — Image Upload & Private Object Storage
    STORAGE_PROVIDER: z.enum(["local", "s3"]).default("local"),
    UPLOAD_DIR: z.string().trim().min(1, "UPLOAD_DIR must not be empty").default("uploads"),
    MAX_UPLOAD_SIZE_BYTES: z.coerce
      .number()
      .int()
      .positive()
      .max(25 * 1024 * 1024)
      .default(5 * 1024 * 1024),
    S3_ENDPOINT: optionalNonEmptyString.refine(
      (value) => value === undefined || isValidHttpUrl(value),
      { message: "Must be a valid http(s) URL" },
    ),
    S3_REGION: z.string().trim().min(1).default("us-east-1"),
    S3_BUCKET: optionalNonEmptyString,
    S3_ACCESS_KEY_ID: optionalNonEmptyString,
    S3_SECRET_ACCESS_KEY: optionalNonEmptyString,
    S3_FORCE_PATH_STYLE: booleanOrStringSchema.default(true),
    S3_SIGNED_URL_TTL_SECONDS: z.coerce.number().int().min(30).max(3600).default(300),

    // Phase 1.8 — AI Service Integration (FastAPI / Mock for isolated tests)
    AI_PROVIDER: z.enum(["mock", "fastapi"]).default("mock"),
    AI_SERVICE_URL: optionalNonEmptyString.refine(
      (value) => value === undefined || isValidHttpUrl(value),
      { message: "Must be a valid http(s) URL" },
    ),
    AI_SERVICE_API_KEY: optionalNonEmptyString,
    AI_SERVICE_TIMEOUT_MS: z.coerce.number().int().min(500).max(60000).default(15000),
    AI_SERVICE_MAX_RETRIES: z.coerce.number().int().min(0).max(5).optional(),
    AI_RETRY_BASE_DELAY_MS: z.coerce.number().int().min(10).max(5000).default(250),
    AI_FALLBACK_TO_MOCK: booleanOrStringSchema.default(false),
    ENABLE_AI_RELIABILITY_V2: booleanOrStringSchema.default(false),
    AI_CIRCUIT_BREAKER_THRESHOLD: z.coerce.number().int().min(1).max(50).default(5),

    // Phase 7 — MQTT Telemetry Broker & Ingestion Worker
    MQTT_ENABLED: booleanOrStringSchema.default(false),
    MQTT_BROKER_URL: optionalNonEmptyString.refine(
      (value) => {
        if (value === undefined) return true;
        try {
          const parsed = new URL(value);
          return ["mqtt:", "mqtts:", "ws:", "wss:"].includes(parsed.protocol);
        } catch {
          return false;
        }
      },
      { message: "Must be a valid mqtt(s):// or ws(s):// broker URL" },
    ),
    MQTT_USERNAME: optionalNonEmptyString,
    MQTT_PASSWORD: optionalNonEmptyString,
    MQTT_CLIENT_ID: z.string().trim().min(1).default("smart-crop-health-backend"),
    MQTT_MAX_QUEUED_MESSAGES: z.coerce.number().int().min(10).max(10000).default(500),
    SENSOR_CLOCK_TOLERANCE_SECONDS: z.coerce.number().int().min(0).max(3600).default(120),

    // Advice from the backend's own disease table. No agriculture expert has approved these texts.
    ENABLE_BACKEND_DISEASE_ADVICE: booleanOrStringSchema.default(false),
    // Agricultural advisory: off until the project lead and an agriculture expert approve it.
    AGENTIC_ADVISORY_ENABLED: booleanOrStringSchema.default(false),
    AGENTIC_ADVISORY_SHARED_KEY: optionalNonEmptyString,
  })
  .superRefine((data, ctx) => {
    if (data.NODE_ENV === "production") {
      if (!data.JWT_ACCESS_SECRET || data.JWT_ACCESS_SECRET.length < 32) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["JWT_ACCESS_SECRET"],
          message: "Must be provided and at least 32 characters in production",
        });
      }
      if (!data.JWT_REFRESH_SECRET || data.JWT_REFRESH_SECRET.length < 32) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["JWT_REFRESH_SECRET"],
          message: "Must be provided and at least 32 characters in production",
        });
      }
    }

    const access = data.JWT_ACCESS_SECRET ?? EPHEMERAL_DEV_ACCESS_SECRET;
    const refresh = data.JWT_REFRESH_SECRET ?? EPHEMERAL_DEV_REFRESH_SECRET;

    if (access.length < 32) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["JWT_ACCESS_SECRET"],
        message: "Must be at least 32 characters long",
      });
    }
    if (refresh.length < 32) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["JWT_REFRESH_SECRET"],
        message: "Must be at least 32 characters long",
      });
    }
    if (access === refresh) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["JWT_REFRESH_SECRET"],
        message: "Must be different from JWT_ACCESS_SECRET",
      });
    }

    if (data.AGENTIC_ADVISORY_ENABLED) {
      const key = data.AGENTIC_ADVISORY_SHARED_KEY;
      if (!key || key.length < 32 || [access, refresh, data.AI_SERVICE_API_KEY].includes(key)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["AGENTIC_ADVISORY_SHARED_KEY"],
          message: "Must be its own secret with at least 32 characters when the advisory is on",
        });
      }
      if (!data.AI_SERVICE_URL) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["AI_SERVICE_URL"],
          message: "Must be provided when the advisory is on",
        });
      }
    }

    if (data.AI_PROVIDER === "fastapi" && !data.AI_SERVICE_URL) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["AI_SERVICE_URL"],
        message: "Must be provided when AI_PROVIDER is set to 'fastapi'",
      });
    }

    if (data.STORAGE_PROVIDER === "s3") {
      if (!data.S3_BUCKET) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["S3_BUCKET"],
          message: "Must be provided when STORAGE_PROVIDER is set to 's3'",
        });
      }
      if (!data.S3_ACCESS_KEY_ID) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["S3_ACCESS_KEY_ID"],
          message: "Must be provided when STORAGE_PROVIDER is set to 's3'",
        });
      }
      if (!data.S3_SECRET_ACCESS_KEY) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["S3_SECRET_ACCESS_KEY"],
          message: "Must be provided when STORAGE_PROVIDER is set to 's3'",
        });
      }
    }

    if (data.MQTT_ENABLED && !data.MQTT_BROKER_URL) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["MQTT_BROKER_URL"],
        message: "Must be provided when MQTT_ENABLED is true",
      });
    }
  });

export type RawEnvInput = Record<string, string | undefined>;

export type EnvConfig = Omit<
  z.infer<typeof envSchema>,
  "JWT_ACCESS_SECRET" | "JWT_REFRESH_SECRET" | "AUTH_COOKIE_SECURE" | "AI_SERVICE_MAX_RETRIES"
> & {
  JWT_ACCESS_SECRET: string;
  JWT_REFRESH_SECRET: string;
  AUTH_COOKIE_SECURE: boolean;
  AI_SERVICE_MAX_RETRIES: number;
  corsOrigins: string[];
  isDevelopment: boolean;
  isProduction: boolean;
  isTest: boolean;
};

/**
 * Parses and validates environment variables without exposing secret values in error messages.
 */
export function parseEnv(rawEnv: RawEnvInput): EnvConfig {
  const result = envSchema.safeParse(rawEnv);

  if (!result.success) {
    const formattedErrors = result.error.issues
      .map((issue) => {
        const path = issue.path.length > 0 ? issue.path.join(".") : "environment";
        return `${path}: ${issue.message}`;
      })
      .join("; ");

    throw new Error(`Invalid environment configuration: ${formattedErrors}`);
  }

  const data = result.data;
  const corsOrigins = data.CLIENT_URL.split(",")
    .map((origin) => origin.trim())
    .filter(Boolean);

  return {
    ...data,
    JWT_ACCESS_SECRET: data.JWT_ACCESS_SECRET ?? EPHEMERAL_DEV_ACCESS_SECRET,
    JWT_REFRESH_SECRET: data.JWT_REFRESH_SECRET ?? EPHEMERAL_DEV_REFRESH_SECRET,
    AUTH_COOKIE_SECURE: data.AUTH_COOKIE_SECURE ?? data.NODE_ENV === "production",
    AI_SERVICE_MAX_RETRIES: data.AI_SERVICE_MAX_RETRIES ?? (data.NODE_ENV === "test" ? 0 : 2),
    corsOrigins,
    isDevelopment: data.NODE_ENV === "development",
    isProduction: data.NODE_ENV === "production",
    isTest: data.NODE_ENV === "test",
  };
}

export const env: EnvConfig = parseEnv(process.env);
