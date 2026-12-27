import { describe, expect, it } from "vitest";
import { parseEnv } from "../../src/config/env.js";

describe("Phase 2 & 3 environment security and storage validation", () => {
  it("generates runtime ephemeral non-static JWT secrets outside production when omitted", () => {
    const devEnv = parseEnv({ NODE_ENV: "development" });

    expect(devEnv.JWT_ACCESS_SECRET.length).toBeGreaterThanOrEqual(64);
    expect(devEnv.JWT_REFRESH_SECRET.length).toBeGreaterThanOrEqual(64);
    expect(devEnv.JWT_ACCESS_SECRET).not.toBe(devEnv.JWT_REFRESH_SECRET);
    expect(devEnv.JWT_ACCESS_SECRET).not.toContain("DEV_ONLY");
    expect(devEnv.JWT_REFRESH_SECRET).not.toContain("DEV_ONLY");
    expect(devEnv.AUTH_COOKIE_SECURE).toBe(false);
  });

  it("enforces secure cookie default and explicit S3 credentials when STORAGE_PROVIDER=s3", () => {
    expect(() =>
      parseEnv({
        NODE_ENV: "development",
        STORAGE_PROVIDER: "s3",
      }),
    ).toThrowError(/S3_BUCKET/);

    const validS3Prod = parseEnv({
      NODE_ENV: "production",
      JWT_ACCESS_SECRET: "a".repeat(32),
      JWT_REFRESH_SECRET: "b".repeat(32),
      STORAGE_PROVIDER: "s3",
      S3_ENDPOINT: "https://s3.example.test",
      S3_BUCKET: "smart-crop-private",
      S3_ACCESS_KEY_ID: "AKIA1234567890",
      S3_SECRET_ACCESS_KEY: "secret-key-example-value",
    });

    expect(validS3Prod.AUTH_COOKIE_SECURE).toBe(true);
    expect(validS3Prod.STORAGE_PROVIDER).toBe("s3");
    expect(validS3Prod.S3_SIGNED_URL_TTL_SECONDS).toBe(300);
  });
});
