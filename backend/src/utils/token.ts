import { createHash, randomUUID } from "node:crypto";
import type { UserRole } from "@prisma/client";
import jwt, { type SignOptions } from "jsonwebtoken";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";

export interface AccessTokenPayload {
  sub: string;
  email: string;
  role: UserRole;
  type: "access";
}

export interface RefreshTokenPayload {
  sub: string;
  jti: string;
  type: "refresh";
}

const VALID_ROLES = new Set<string>(["FARMER", "AGRONOMIST", "ADMIN"]);

const DURATION_MULTIPLIERS_MS: Record<string, number> = {
  s: 1000,
  m: 60 * 1000,
  h: 60 * 60 * 1000,
  d: 24 * 60 * 60 * 1000,
};

export function parseDurationToMs(duration: string): number {
  const match = /^(\d+)([smhd])$/.exec(duration.trim());
  if (!match) {
    throw new Error(`Invalid duration format: ${duration}`);
  }

  const amount = Number(match[1]);
  const unit = match[2];
  const multiplier = unit ? DURATION_MULTIPLIERS_MS[unit] : undefined;

  if (!Number.isFinite(amount) || amount <= 0 || multiplier === undefined) {
    throw new Error(`Invalid duration value: ${duration}`);
  }

  return amount * multiplier;
}

export function hashToken(rawToken: string): string {
  return createHash("sha256").update(rawToken).digest("hex");
}

export function signAccessToken(input: { id: string; email: string; role: UserRole }): string {
  const payload: AccessTokenPayload = {
    sub: input.id,
    email: input.email,
    role: input.role,
    type: "access",
  };

  return jwt.sign(payload, env.JWT_ACCESS_SECRET, {
    expiresIn: env.JWT_ACCESS_EXPIRES_IN as SignOptions["expiresIn"],
  });
}

export function signRefreshToken(userId: string): { token: string; tokenId: string } {
  const tokenId = randomUUID();
  const payload: RefreshTokenPayload = {
    sub: userId,
    jti: tokenId,
    type: "refresh",
  };

  const token = jwt.sign(payload, env.JWT_REFRESH_SECRET, {
    expiresIn: env.JWT_REFRESH_EXPIRES_IN as SignOptions["expiresIn"],
  });

  return { token, tokenId };
}

export function verifyAccessToken(token: string): AccessTokenPayload {
  try {
    const decoded = jwt.verify(token, env.JWT_ACCESS_SECRET);
    if (typeof decoded !== "object" || decoded === null) {
      throw AppError.unauthorized("Invalid access token");
    }

    const record = decoded as Record<string, unknown>;
    if (
      record.type !== "access" ||
      typeof record.sub !== "string" ||
      typeof record.email !== "string" ||
      typeof record.role !== "string" ||
      !VALID_ROLES.has(record.role)
    ) {
      throw AppError.unauthorized("Invalid access token payload");
    }

    return {
      sub: record.sub,
      email: record.email,
      role: record.role as UserRole,
      type: "access",
    };
  } catch (error) {
    if (error instanceof AppError) {
      throw error;
    }
    throw AppError.unauthorized("Invalid or expired access token");
  }
}

export function verifyRefreshToken(token: string): RefreshTokenPayload {
  try {
    const decoded = jwt.verify(token, env.JWT_REFRESH_SECRET);
    if (typeof decoded !== "object" || decoded === null) {
      throw AppError.unauthorized("Invalid refresh token");
    }

    const record = decoded as Record<string, unknown>;
    if (
      record.type !== "refresh" ||
      typeof record.sub !== "string" ||
      typeof record.jti !== "string"
    ) {
      throw AppError.unauthorized("Invalid refresh token payload");
    }

    return {
      sub: record.sub,
      jti: record.jti,
      type: "refresh",
    };
  } catch (error) {
    if (error instanceof AppError) {
      throw error;
    }
    throw AppError.unauthorized("Invalid or expired refresh token");
  }
}
