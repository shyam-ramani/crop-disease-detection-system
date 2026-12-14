import { describe, expect, it } from "vitest";
import { parseEnv } from "../../src/config/env.js";

describe("Environment configuration validation", () => {
  it("parses valid minimal configuration with safe defaults", () => {
    const config = parseEnv({
      NODE_ENV: "development",
    });

    expect(config.NODE_ENV).toBe("development");
    expect(config.PORT).toBe(5000);
    expect(config.API_PREFIX).toBe("/api/v1");
    expect(config.LOG_LEVEL).toBe("info");
    expect(config.corsOrigins).toEqual(["http://localhost:5173"]);
    expect(config.DATABASE_URL).toBeUndefined();
    expect(config.isDevelopment).toBe(true);
    expect(config.isProduction).toBe(false);
  });

  it("parses multiple comma-separated CORS origins and valid DATABASE_URL in production", () => {
    const config = parseEnv({
      NODE_ENV: "production",
      PORT: "8080",
      DATABASE_URL: "postgresql://user:pass@localhost:5432/smart_crop_health",
      CLIENT_URL: "http://localhost:5173, https://app.smartcrop.example",
      API_PREFIX: "/api/v1",
      LOG_LEVEL: "warn",
      TRUST_PROXY: "true",
      JWT_ACCESS_SECRET: "prod-access-secret-minimum-32-characters-long",
      JWT_REFRESH_SECRET: "prod-refresh-secret-minimum-32-characters-long",
    });

    expect(config.PORT).toBe(8080);
    expect(config.corsOrigins).toEqual(["http://localhost:5173", "https://app.smartcrop.example"]);
    expect(config.TRUST_PROXY).toBe(true);
    expect(config.AUTH_COOKIE_SECURE).toBe(true);
    expect(config.isProduction).toBe(true);
  });

  it("rejects missing, short, or identical JWT secrets in production", () => {
    expect(() => parseEnv({ NODE_ENV: "production" })).toThrowError(/JWT_ACCESS_SECRET/);
    expect(() =>
      parseEnv({
        NODE_ENV: "production",
        JWT_ACCESS_SECRET: "short",
        JWT_REFRESH_SECRET: "short-refresh",
      }),
    ).toThrowError(/at least 32 characters/);
    expect(() =>
      parseEnv({
        NODE_ENV: "production",
        JWT_ACCESS_SECRET: "identical-secret-that-is-over-32-characters",
        JWT_REFRESH_SECRET: "identical-secret-that-is-over-32-characters",
      }),
    ).toThrowError(/Must be different/);
  });

  it("rejects invalid PORT values", () => {
    expect(() => parseEnv({ PORT: "0" })).toThrowError(/Invalid environment configuration/);
    expect(() => parseEnv({ PORT: "70000" })).toThrowError(/Invalid environment configuration/);
    expect(() => parseEnv({ PORT: "not-a-number" })).toThrowError(
      /Invalid environment configuration/,
    );
  });

  it("rejects invalid NODE_ENV and LOG_LEVEL", () => {
    expect(() => parseEnv({ NODE_ENV: "staging" })).toThrowError(
      /Invalid environment configuration/,
    );
    expect(() => parseEnv({ LOG_LEVEL: "verbose" })).toThrowError(
      /Invalid environment configuration/,
    );
  });

  it("rejects invalid DATABASE_URL without revealing credentials in the error message", () => {
    const secretValue = "mysql://supersecretuser:supersecretpass@localhost:3306/db";
    let caughtError: Error | undefined;

    try {
      parseEnv({ DATABASE_URL: secretValue });
    } catch (error) {
      caughtError = error as Error;
    }

    expect(caughtError).toBeDefined();
    expect(caughtError?.message).toContain("DATABASE_URL");
    expect(caughtError?.message).not.toContain("supersecretuser");
    expect(caughtError?.message).not.toContain("supersecretpass");
  });

  it("rejects wildcard or invalid CLIENT_URL origins", () => {
    expect(() => parseEnv({ CLIENT_URL: "*" })).toThrowError(/CLIENT_URL/);
    expect(() => parseEnv({ CLIENT_URL: "not-a-url" })).toThrowError(/CLIENT_URL/);
  });

  it("rejects malformed API_PREFIX values", () => {
    expect(() => parseEnv({ API_PREFIX: "api/v1" })).toThrowError(/API_PREFIX/);
    expect(() => parseEnv({ API_PREFIX: "/api/v1/" })).toThrowError(/API_PREFIX/);
  });
});
