import dotenv from "dotenv";
import { z } from "zod";

if (!process.env.VITEST) {
  dotenv.config({ quiet: true });
}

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

export const envSchema = z.object({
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
          origins.length > 0 && origins.every((origin) => origin !== "*" && isValidHttpUrl(origin))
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
  LOG_LEVEL: z.enum(["fatal", "error", "warn", "info", "debug", "trace", "silent"]).default("info"),
  RATE_LIMIT_WINDOW_MS: z.coerce
    .number()
    .int()
    .positive()
    .default(15 * 60 * 1000),
  RATE_LIMIT_MAX: z.coerce.number().int().positive().default(100),
  TRUST_PROXY: booleanOrStringSchema.default(false),
});

export type RawEnvInput = Record<string, string | undefined>;

export type EnvConfig = z.infer<typeof envSchema> & {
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
    corsOrigins,
    isDevelopment: data.NODE_ENV === "development",
    isProduction: data.NODE_ENV === "production",
    isTest: data.NODE_ENV === "test",
  };
}

export const env: EnvConfig = parseEnv(process.env);
