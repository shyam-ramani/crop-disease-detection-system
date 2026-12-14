import bcrypt from "bcryptjs";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as userRepository from "../../src/repositories/user.repository.js";
import { hashToken, signAccessToken, signRefreshToken } from "../../src/utils/token.js";

const SAMPLE_USER: userRepository.SafeUserWithProfile = {
  id: "550e8400-e29b-41d4-a716-446655440000",
  email: "farmer@example.com",
  role: "FARMER",
  isActive: true,
  isEmailVerified: false,
  lastLoginAt: null,
  createdAt: new Date("2026-12-14T00:00:00.000Z"),
  updatedAt: new Date("2026-12-14T00:00:00.000Z"),
  profile: {
    id: "660e8400-e29b-41d4-a716-446655440001",
    userId: "550e8400-e29b-41d4-a716-446655440000",
    fullName: "Test Farmer",
    phone: null,
    preferredLanguage: "en",
    location: null,
    region: null,
    experienceYears: null,
    avatarUrl: null,
    createdAt: new Date("2026-12-14T00:00:00.000Z"),
    updatedAt: new Date("2026-12-14T00:00:00.000Z"),
  },
};

describe("Authentication endpoints integration (mocked userRepository)", () => {
  it("POST /api/v1/auth/register creates farmer account, returns accessToken, and sets HttpOnly cookie", async () => {
    vi.spyOn(userRepository, "findUserByEmail").mockResolvedValueOnce(null);
    vi.spyOn(userRepository, "createUserWithProfile").mockResolvedValueOnce(SAMPLE_USER);
    vi.spyOn(userRepository, "createRefreshToken").mockResolvedValueOnce({
      id: "rt-1",
      userId: SAMPLE_USER.id,
      tokenHash: "hash",
      expiresAt: new Date(Date.now() + 3600_000),
      revokedAt: null,
      userAgent: null,
      ipAddress: null,
      createdAt: new Date(),
    });

    const response = await request(app).post("/api/v1/auth/register").send({
      email: "farmer@example.com",
      password: "Password123",
      fullName: "Test Farmer",
    });

    expect(response.status).toBe(201);
    expect(response.body.success).toBe(true);
    expect(response.body.data.user.email).toBe("farmer@example.com");
    expect(response.body.data.user.passwordHash).toBeUndefined();
    expect(typeof response.body.data.accessToken).toBe("string");

    const setCookie = response.headers["set-cookie"]?.[0] ?? "";
    expect(setCookie).toContain("refreshToken=");
    expect(setCookie).toContain("HttpOnly");
  });

  it("POST /api/v1/auth/register rejects duplicate email with 409 and weak password with 400", async () => {
    vi.spyOn(userRepository, "findUserByEmail").mockResolvedValueOnce(SAMPLE_USER);

    const conflictRes = await request(app).post("/api/v1/auth/register").send({
      email: "farmer@example.com",
      password: "Password123",
      fullName: "Test Farmer",
    });
    expect(conflictRes.status).toBe(409);
    expect(conflictRes.body.error.code).toBe("CONFLICT");

    const weakRes = await request(app).post("/api/v1/auth/register").send({
      email: "new@example.com",
      password: "weak",
      fullName: "New Farmer",
    });
    expect(weakRes.status).toBe(400);
    expect(weakRes.body.error.code).toBe("VALIDATION_ERROR");
  });

  it("POST /api/v1/auth/login authenticates valid credentials and rejects wrong passwords", async () => {
    const passwordHash = await bcrypt.hash("Password123", 4);
    vi.spyOn(userRepository, "findUserAuthByEmail").mockResolvedValue({
      ...SAMPLE_USER,
      passwordHash,
    });
    vi.spyOn(userRepository, "updateUserLastLogin").mockResolvedValue();
    vi.spyOn(userRepository, "createRefreshToken").mockResolvedValue({
      id: "rt-2",
      userId: SAMPLE_USER.id,
      tokenHash: "hash",
      expiresAt: new Date(Date.now() + 3600_000),
      revokedAt: null,
      userAgent: null,
      ipAddress: null,
      createdAt: new Date(),
    });

    const okRes = await request(app).post("/api/v1/auth/login").send({
      email: "farmer@example.com",
      password: "Password123",
    });
    expect(okRes.status).toBe(200);
    expect(okRes.body.data.user.passwordHash).toBeUndefined();
    expect(typeof okRes.body.data.accessToken).toBe("string");

    const badRes = await request(app).post("/api/v1/auth/login").send({
      email: "farmer@example.com",
      password: "WrongPassword1",
    });
    expect(badRes.status).toBe(401);
    expect(badRes.body.error.code).toBe("UNAUTHORIZED");
  });

  it("POST /api/v1/auth/refresh rotates valid token and revokes all tokens on replay", async () => {
    const { token: rawRefresh } = signRefreshToken(SAMPLE_USER.id);
    const tokenHash = hashToken(rawRefresh);

    vi.spyOn(userRepository, "findRefreshTokenByHash").mockResolvedValueOnce({
      id: "rt-3",
      userId: SAMPLE_USER.id,
      tokenHash,
      expiresAt: new Date(Date.now() + 3600_000),
      revokedAt: null,
      userAgent: null,
      ipAddress: null,
      createdAt: new Date(),
    });
    vi.spyOn(userRepository, "findUserById").mockResolvedValueOnce(SAMPLE_USER);
    vi.spyOn(userRepository, "revokeRefreshTokenByHash").mockResolvedValueOnce(1);
    vi.spyOn(userRepository, "createRefreshToken").mockResolvedValueOnce({
      id: "rt-4",
      userId: SAMPLE_USER.id,
      tokenHash: "new-hash",
      expiresAt: new Date(Date.now() + 3600_000),
      revokedAt: null,
      userAgent: null,
      ipAddress: null,
      createdAt: new Date(),
    });

    const refreshRes = await request(app)
      .post("/api/v1/auth/refresh")
      .set("Cookie", [`refreshToken=${rawRefresh}`]);

    expect(refreshRes.status).toBe(200);
    expect(typeof refreshRes.body.data.accessToken).toBe("string");

    // Simulate replayed revoked refresh token
    vi.spyOn(userRepository, "findRefreshTokenByHash").mockResolvedValueOnce({
      id: "rt-3",
      userId: SAMPLE_USER.id,
      tokenHash,
      expiresAt: new Date(Date.now() + 3600_000),
      revokedAt: new Date(),
      userAgent: null,
      ipAddress: null,
      createdAt: new Date(),
    });
    const revokeAllSpy = vi
      .spyOn(userRepository, "revokeAllUserRefreshTokens")
      .mockResolvedValueOnce(1);

    const replayRes = await request(app)
      .post("/api/v1/auth/refresh")
      .set("Cookie", [`refreshToken=${rawRefresh}`]);

    expect(replayRes.status).toBe(401);
    expect(revokeAllSpy).toHaveBeenCalledWith(SAMPLE_USER.id);
  });

  it("POST /api/v1/auth/logout revokes cookie token and clears cookie", async () => {
    const { token: rawRefresh } = signRefreshToken(SAMPLE_USER.id);
    const revokeSpy = vi.spyOn(userRepository, "revokeRefreshTokenByHash").mockResolvedValueOnce(1);

    const res = await request(app)
      .post("/api/v1/auth/logout")
      .set("Cookie", [`refreshToken=${rawRefresh}`]);

    expect(res.status).toBe(200);
    expect(revokeSpy).toHaveBeenCalledWith(hashToken(rawRefresh));
    const clearedCookie = res.headers["set-cookie"]?.[0] ?? "";
    expect(clearedCookie).toContain("refreshToken=;");
  });

  it("GET /api/v1/auth/me requires Bearer token and returns current user", async () => {
    const unauthRes = await request(app).get("/api/v1/auth/me");
    expect(unauthRes.status).toBe(401);

    const accessToken = signAccessToken({
      id: SAMPLE_USER.id,
      email: SAMPLE_USER.email,
      role: SAMPLE_USER.role,
    });
    vi.spyOn(userRepository, "findUserById").mockResolvedValueOnce(SAMPLE_USER);

    const okRes = await request(app)
      .get("/api/v1/auth/me")
      .set("Authorization", `Bearer ${accessToken}`);

    expect(okRes.status).toBe(200);
    expect(okRes.body.data.user.id).toBe(SAMPLE_USER.id);
    expect(okRes.body.data.user.passwordHash).toBeUndefined();
  });
});
