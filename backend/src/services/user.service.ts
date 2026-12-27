import bcrypt from "bcryptjs";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";
import {
  findUserById,
  findUserWithPasswordById,
  revokeAllUserRefreshTokens,
  type SafeUserWithProfile,
  type UpsertFarmerProfileInput,
  updateUserPassword,
  upsertFarmerProfile,
} from "../repositories/user.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";
import type { ChangePasswordInput, UpdateProfileInput } from "../validators/user.validator.js";
import { recordAuditEvent } from "./audit-log.service.js";

function toUpsertProfilePayload(input: UpdateProfileInput): UpsertFarmerProfileInput {
  const payload: UpsertFarmerProfileInput = {};

  if (input.fullName !== undefined) {
    payload.fullName = input.fullName;
  }
  if (input.phone !== undefined) {
    payload.phone = input.phone;
  }
  if (input.preferredLanguage !== undefined) {
    payload.preferredLanguage = input.preferredLanguage;
  }
  if (input.location !== undefined) {
    payload.location = input.location;
  }
  if (input.region !== undefined) {
    payload.region = input.region;
  }
  if (input.experienceYears !== undefined) {
    payload.experienceYears = input.experienceYears;
  }
  if (input.avatarUrl !== undefined) {
    payload.avatarUrl = input.avatarUrl;
  }

  return payload;
}

export async function getMyProfile(userId: string): Promise<SafeUserWithProfile> {
  const user = await findUserById(userId);
  if (!user) {
    throw AppError.notFound("User account not found");
  }
  if (!user.isActive) {
    throw AppError.forbidden("Account is deactivated");
  }
  return user;
}

export async function updateMyProfile(
  userId: string,
  input: UpdateProfileInput,
): Promise<SafeUserWithProfile> {
  const existingUser = await findUserById(userId);
  if (!existingUser) {
    throw AppError.notFound("User account not found");
  }
  if (!existingUser.isActive) {
    throw AppError.forbidden("Account is deactivated");
  }

  const profilePayload = toUpsertProfilePayload(input);
  await upsertFarmerProfile(userId, {
    ...profilePayload,
    ...(profilePayload.fullName === undefined && existingUser.profile?.fullName
      ? { fullName: existingUser.profile.fullName }
      : {}),
  });

  const updatedUser = await findUserById(userId);
  if (!updatedUser) {
    throw AppError.notFound("User account not found");
  }

  await recordAuditEvent({
    actorId: updatedUser.id,
    actorRole: updatedUser.role,
    action: "USER_PROFILE_UPDATED",
    resourceType: "USER_PROFILE",
    resourceId: updatedUser.id,
  });

  return updatedUser;
}

export async function changeMyPassword(userId: string, input: ChangePasswordInput): Promise<void> {
  const user = await findUserWithPasswordById(userId);
  if (!user) {
    throw AppError.notFound("User account not found");
  }
  if (!user.isActive) {
    throw AppError.forbidden("Account is deactivated");
  }

  const isCurrentValid = await bcrypt.compare(input.currentPassword, user.passwordHash);
  if (!isCurrentValid) {
    throw AppError.unauthorized("Current password is incorrect");
  }

  const newPasswordHash = await bcrypt.hash(input.newPassword, env.BCRYPT_ROUNDS);
  await updateUserPassword(userId, newPasswordHash);
  // Invalidate existing refresh sessions after password change.
  await revokeAllUserRefreshTokens(userId);
  await recordAuditEvent({
    actorId: userId,
    actorRole: user.role,
    action: "USER_PASSWORD_CHANGED",
    resourceType: "USER",
    resourceId: userId,
  });
}

export async function getUserProfileById(
  targetUserId: string,
  requester: AuthenticatedUser,
): Promise<SafeUserWithProfile> {
  const isOwner = requester.id === targetUserId;
  const isPrivileged = requester.role === "ADMIN" || requester.role === "AGRONOMIST";

  if (!isOwner && !isPrivileged) {
    throw AppError.forbidden("You do not have permission to view this profile");
  }

  const user = await findUserById(targetUserId);
  if (!user) {
    throw AppError.notFound("User not found");
  }

  return user;
}
