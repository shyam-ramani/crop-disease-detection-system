import type { NextFunction, Request, Response } from "express";
import { describe, expect, it, vi } from "vitest";
import { AppError } from "../../src/errors/AppError.js";
import { authenticate, authorize } from "../../src/middlewares/auth.middleware.js";
import { verifyCookieOrigin } from "../../src/middlewares/csrf.middleware.js";
import {
  hashToken,
  parseDurationToMs,
  signAccessToken,
  signRefreshToken,
  verifyAccessToken,
  verifyRefreshToken,
} from "../../src/utils/token.js";

describe("Token utilities", () => {
  it("parses valid duration strings and hashes tokens deterministically", () => {
    expect(parseDurationToMs("15m")).toBe(900_000);
    expect(parseDurationToMs("7d")).toBe(7 * 24 * 60 * 60 * 1000);
    expect(() => parseDurationToMs("invalid")).toThrowError(/Invalid duration/);

    const h1 = hashToken("sample-token");
    const h2 = hashToken("sample-token");
    expect(h1).toBe(h2);
    expect(h1).not.toBe("sample-token");
    expect(h1).toHaveLength(64);
  });

  it("signs and verifies access and refresh tokens with strict type checks", () => {
    const access = signAccessToken({
      id: "user-1",
      email: "farmer@example.com",
      role: "FARMER",
    });
    const decodedAccess = verifyAccessToken(access);
    expect(decodedAccess).toMatchObject({
      sub: "user-1",
      email: "farmer@example.com",
      role: "FARMER",
      type: "access",
    });

    const { token: refresh, tokenId } = signRefreshToken("user-1");
    const decodedRefresh = verifyRefreshToken(refresh);
    expect(decodedRefresh).toMatchObject({
      sub: "user-1",
      jti: tokenId,
      type: "refresh",
    });

    // Cross-token misuse must fail
    expect(() => verifyAccessToken(refresh)).toThrowError(AppError);
    expect(() => verifyRefreshToken(access)).toThrowError(AppError);
  });
});

describe("Auth, RBAC, and CSRF origin middlewares", () => {
  it("authenticates valid Bearer tokens and rejects missing ones", () => {
    const token = signAccessToken({
      id: "user-1",
      email: "farmer@example.com",
      role: "FARMER",
    });

    const req = {
      header: (name: string) =>
        name.toLowerCase() === "authorization" ? `Bearer ${token}` : undefined,
    } as unknown as Request;
    const next = vi.fn() as unknown as NextFunction;

    authenticate(req, {} as Response, next);
    expect(next).toHaveBeenCalledWith();
    expect(req.user).toEqual({
      id: "user-1",
      email: "farmer@example.com",
      role: "FARMER",
    });

    const unauthReq = { header: () => undefined } as unknown as Request;
    const nextUnauth = vi.fn() as unknown as NextFunction;
    authenticate(unauthReq, {} as Response, nextUnauth);
    const forwarded = (nextUnauth as unknown as ReturnType<typeof vi.fn>).mock.calls[0]?.[0];
    expect(forwarded).toBeInstanceOf(AppError);
    expect((forwarded as AppError).statusCode).toBe(401);
  });

  it("enforces role-based authorization", () => {
    const guard = authorize("ADMIN", "AGRONOMIST");

    const farmerReq = {
      user: { id: "u1", email: "f@example.com", role: "FARMER" },
    } as unknown as Request;
    const nextDenied = vi.fn() as unknown as NextFunction;
    guard(farmerReq, {} as Response, nextDenied);
    const deniedErr = (nextDenied as unknown as ReturnType<typeof vi.fn>).mock.calls[0]?.[0];
    expect(deniedErr).toBeInstanceOf(AppError);
    expect((deniedErr as AppError).statusCode).toBe(403);

    const adminReq = {
      user: { id: "u2", email: "a@example.com", role: "ADMIN" },
    } as unknown as Request;
    const nextAllowed = vi.fn() as unknown as NextFunction;
    guard(adminReq, {} as Response, nextAllowed);
    expect(nextAllowed).toHaveBeenCalledWith();
  });

  it("blocks mismatched Origin or Referer on cookie-protected endpoints", () => {
    const allowedReq = {
      header: (name: string) =>
        name.toLowerCase() === "origin" ? "http://localhost:5173" : undefined,
    } as unknown as Request;
    const nextOk = vi.fn() as unknown as NextFunction;
    verifyCookieOrigin(allowedReq, {} as Response, nextOk);
    expect(nextOk).toHaveBeenCalledWith();

    const evilReq = {
      header: (name: string) =>
        name.toLowerCase() === "origin" ? "https://evil.example" : undefined,
    } as unknown as Request;
    const nextBlocked = vi.fn() as unknown as NextFunction;
    verifyCookieOrigin(evilReq, {} as Response, nextBlocked);
    const err = (nextBlocked as unknown as ReturnType<typeof vi.fn>).mock.calls[0]?.[0];
    expect(err).toBeInstanceOf(AppError);
    expect((err as AppError).statusCode).toBe(403);
  });
});
