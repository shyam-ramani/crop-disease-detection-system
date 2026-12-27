import bcrypt from "bcryptjs";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";
import {
  createRefreshToken,
  createUserWithProfile,
  findRefreshTokenByHash,
  findUserAuthByEmail,
  findUserByEmail,
  findUserById,
  revokeAllUserRefreshTokens,
  revokeRefreshTokenByHash,
  type SafeUserWithProfile,
  updateUserLastLogin,
} from "../repositories/user.repository.js";
import {
  hashToken,
  parseDurationToMs,
  signAccessToken,
  signRefreshToken,
  verifyRefreshToken,
} from "../utils/token.js";
import type { LoginInput, RegisterInput } from "../validators/auth.validator.js";
import { recordAuditEvent } from "./audit-log.service.js";

export interface AuthMetadata {
  userAgent?: string;
  ipAddress?: string;
  requestId?: string;
}

export interface AuthSessionResult {
  user: SafeUserWithProfile;
  accessToken: string;
  refreshToken: string;
  refreshMaxAgeMs: number;
}

export interface RefreshSessionResult {
  accessToken: string;
  refreshToken: string;
  refreshMaxAgeMs: number;
}

async function issueSessionTokens(
  user: SafeUserWithProfile,
  metadata: AuthMetadata = {},
): Promise<AuthSessionResult> {
  const accessToken = signAccessToken({
    id: user.id,
    email: user.email,
    role: user.role,
  });
  const { token: refreshToken } = signRefreshToken(user.id);
  const refreshMaxAgeMs = parseDurationToMs(env.JWT_REFRESH_EXPIRES_IN);

  await createRefreshToken({
    userId: user.id,
    tokenHash: hashToken(refreshToken),
    expiresAt: new Date(Date.now() + refreshMaxAgeMs),
    userAgent: metadata.userAgent ?? null,
    ipAddress: metadata.ipAddress ?? null,
  });

  return {
    user,
    accessToken,
    refreshToken,
    refreshMaxAgeMs,
  };
}

export async function registerUser(
  input: RegisterInput,
  metadata: AuthMetadata = {},
): Promise<AuthSessionResult> {
  const existing = await findUserByEmail(input.email);
  if (existing) {
    throw AppError.conflict("An account with this email already exists");
  }

  const passwordHash = await bcrypt.hash(input.password, env.BCRYPT_ROUNDS);
  const user = await createUserWithProfile({
    email: input.email,
    passwordHash,
    role: "FARMER",
    fullName: input.fullName,
    preferredLanguage: input.preferredLanguage,
  });

  const session = await issueSessionTokens(user, metadata);
  await recordAuditEvent({
    actorId: user.id,
    actorRole: user.role,
    action: "AUTH_REGISTER",
    resourceType: "USER",
    resourceId: user.id,
    ipAddress: metadata.ipAddress,
    userAgent: metadata.userAgent,
    requestId: metadata.requestId,
  });
  return session;
}

export async function loginUser(
  input: LoginInput,
  metadata: AuthMetadata = {},
): Promise<AuthSessionResult> {
  const userRecord = await findUserAuthByEmail(input.email);
  if (!userRecord) {
    await recordAuditEvent({
      action: "AUTH_LOGIN_FAILED",
      resourceType: "AUTH",
      status: "FAILURE",
      ipAddress: metadata.ipAddress,
      userAgent: metadata.userAgent,
      requestId: metadata.requestId,
      metadata: { reason: "unknown_email" },
    });
    throw AppError.unauthorized("Invalid email or password");
  }

  const isPasswordValid = await bcrypt.compare(input.password, userRecord.passwordHash);
  if (!isPasswordValid) {
    await recordAuditEvent({
      actorId: userRecord.id,
      actorRole: userRecord.role,
      action: "AUTH_LOGIN_FAILED",
      resourceType: "AUTH",
      resourceId: userRecord.id,
      status: "FAILURE",
      ipAddress: metadata.ipAddress,
      userAgent: metadata.userAgent,
      requestId: metadata.requestId,
      metadata: { reason: "invalid_password" },
    });
    throw AppError.unauthorized("Invalid email or password");
  }

  if (!userRecord.isActive) {
    await recordAuditEvent({
      actorId: userRecord.id,
      actorRole: userRecord.role,
      action: "AUTH_LOGIN_FAILED",
      resourceType: "AUTH",
      resourceId: userRecord.id,
      status: "FAILURE",
      ipAddress: metadata.ipAddress,
      userAgent: metadata.userAgent,
      requestId: metadata.requestId,
      metadata: { reason: "inactive_account" },
    });
    throw AppError.forbidden("Account is deactivated");
  }

  await updateUserLastLogin(userRecord.id);

  const safeUser: SafeUserWithProfile = {
    id: userRecord.id,
    email: userRecord.email,
    role: userRecord.role,
    isActive: userRecord.isActive,
    isEmailVerified: userRecord.isEmailVerified,
    lastLoginAt: new Date(),
    createdAt: userRecord.createdAt,
    updatedAt: userRecord.updatedAt,
    profile: userRecord.profile,
  };

  const session = await issueSessionTokens(safeUser, metadata);
  await recordAuditEvent({
    actorId: safeUser.id,
    actorRole: safeUser.role,
    action: "AUTH_LOGIN_SUCCESS",
    resourceType: "AUTH",
    resourceId: safeUser.id,
    ipAddress: metadata.ipAddress,
    userAgent: metadata.userAgent,
    requestId: metadata.requestId,
  });
  return session;
}

export async function refreshUserSession(
  rawRefreshToken: string | undefined,
  metadata: AuthMetadata = {},
): Promise<RefreshSessionResult> {
  if (!rawRefreshToken) {
    throw AppError.unauthorized("Refresh token is required");
  }

  const decoded = verifyRefreshToken(rawRefreshToken);
  const tokenHash = hashToken(rawRefreshToken);
  const storedToken = await findRefreshTokenByHash(tokenHash);

  if (!storedToken) {
    throw AppError.unauthorized("Invalid or expired refresh token");
  }

  if (storedToken.revokedAt !== null) {
    // Reuse detection: revoke all active sessions if a previously rotated token is replayed.
    await revokeAllUserRefreshTokens(storedToken.userId);
    await recordAuditEvent({
      actorId: storedToken.userId,
      action: "AUTH_REFRESH_REUSE_DETECTED",
      resourceType: "AUTH",
      resourceId: storedToken.userId,
      status: "FAILURE",
      ipAddress: metadata.ipAddress,
      userAgent: metadata.userAgent,
      requestId: metadata.requestId,
    });
    throw AppError.unauthorized("Refresh token has been revoked");
  }

  if (storedToken.expiresAt.getTime() <= Date.now()) {
    throw AppError.unauthorized("Refresh token has expired");
  }

  const user = await findUserById(decoded.sub);
  if (!user) {
    throw AppError.unauthorized("User account no longer exists");
  }
  if (!user.isActive) {
    throw AppError.forbidden("Account is deactivated");
  }

  await revokeRefreshTokenByHash(tokenHash);
  const session = await issueSessionTokens(user, metadata);

  return {
    accessToken: session.accessToken,
    refreshToken: session.refreshToken,
    refreshMaxAgeMs: session.refreshMaxAgeMs,
  };
}

export async function logoutUser(rawRefreshToken: string | undefined): Promise<void> {
  if (!rawRefreshToken) {
    return;
  }

  await revokeRefreshTokenByHash(hashToken(rawRefreshToken));
}

export async function getCurrentUser(userId: string): Promise<SafeUserWithProfile> {
  const user = await findUserById(userId);
  if (!user) {
    throw AppError.unauthorized("User account not found");
  }
  if (!user.isActive) {
    throw AppError.forbidden("Account is deactivated");
  }
  return user;
}
