import type { FarmerProfile, Prisma, PrismaClient, RefreshToken, UserRole } from "@prisma/client";
import { getPrismaClient } from "../config/database.js";

export type DbClient = PrismaClient | Prisma.TransactionClient;

export const SAFE_USER_SELECT = {
  id: true,
  email: true,
  role: true,
  isActive: true,
  isEmailVerified: true,
  lastLoginAt: true,
  createdAt: true,
  updatedAt: true,
  profile: true,
} satisfies Prisma.UserSelect;

export type SafeUserWithProfile = Prisma.UserGetPayload<{
  select: typeof SAFE_USER_SELECT;
}>;

export interface CreateUserWithProfileInput {
  email: string;
  passwordHash: string;
  role?: UserRole;
  fullName: string;
  preferredLanguage?: string;
}

export interface UpsertFarmerProfileInput {
  fullName?: string;
  phone?: string | null;
  preferredLanguage?: string;
  location?: string | null;
  region?: string | null;
  experienceYears?: number | null;
  avatarUrl?: string | null;
}

export interface CreateRefreshTokenInput {
  userId: string;
  tokenHash: string;
  expiresAt: Date;
  userAgent?: string | null;
  ipAddress?: string | null;
}

export async function findUserById(
  id: string,
  db: DbClient = getPrismaClient(),
): Promise<SafeUserWithProfile | null> {
  return db.user.findUnique({
    where: { id },
    select: SAFE_USER_SELECT,
  });
}

export async function findUserByEmail(
  email: string,
  db: DbClient = getPrismaClient(),
): Promise<SafeUserWithProfile | null> {
  return db.user.findUnique({
    where: { email: email.toLowerCase() },
    select: SAFE_USER_SELECT,
  });
}

export async function findUserAuthByEmail(email: string, db: DbClient = getPrismaClient()) {
  return db.user.findUnique({
    where: { email: email.toLowerCase() },
    include: { profile: true },
  });
}

export async function createUserWithProfile(
  input: CreateUserWithProfileInput,
  db: DbClient = getPrismaClient(),
): Promise<SafeUserWithProfile> {
  return db.user.create({
    data: {
      email: input.email.toLowerCase(),
      passwordHash: input.passwordHash,
      role: input.role ?? "FARMER",
      profile: {
        create: {
          fullName: input.fullName,
          preferredLanguage: input.preferredLanguage ?? "en",
        },
      },
    },
    select: SAFE_USER_SELECT,
  });
}

export async function findUserWithPasswordById(id: string, db: DbClient = getPrismaClient()) {
  return db.user.findUnique({
    where: { id },
    include: { profile: true },
  });
}

export async function updateUserPassword(
  userId: string,
  passwordHash: string,
  db: DbClient = getPrismaClient(),
): Promise<void> {
  await db.user.update({
    where: { id: userId },
    data: { passwordHash },
  });
}

export async function updateUserLastLogin(
  userId: string,
  db: DbClient = getPrismaClient(),
): Promise<void> {
  await db.user.update({
    where: { id: userId },
    data: { lastLoginAt: new Date() },
  });
}

export async function upsertFarmerProfile(
  userId: string,
  input: UpsertFarmerProfileInput,
  db: DbClient = getPrismaClient(),
): Promise<FarmerProfile> {
  return db.farmerProfile.upsert({
    where: { userId },
    update: input,
    create: {
      userId,
      fullName: input.fullName ?? "Farmer",
      phone: input.phone ?? null,
      preferredLanguage: input.preferredLanguage ?? "en",
      location: input.location ?? null,
      region: input.region ?? null,
      experienceYears: input.experienceYears ?? null,
      avatarUrl: input.avatarUrl ?? null,
    },
  });
}

export async function createRefreshToken(
  input: CreateRefreshTokenInput,
  db: DbClient = getPrismaClient(),
): Promise<RefreshToken> {
  return db.refreshToken.create({
    data: {
      userId: input.userId,
      tokenHash: input.tokenHash,
      expiresAt: input.expiresAt,
      userAgent: input.userAgent ?? null,
      ipAddress: input.ipAddress ?? null,
    },
  });
}

export async function findRefreshTokenByHash(
  tokenHash: string,
  db: DbClient = getPrismaClient(),
): Promise<RefreshToken | null> {
  return db.refreshToken.findUnique({
    where: { tokenHash },
  });
}

export async function revokeRefreshTokenByHash(
  tokenHash: string,
  db: DbClient = getPrismaClient(),
): Promise<number> {
  const result = await db.refreshToken.updateMany({
    where: { tokenHash, revokedAt: null },
    data: { revokedAt: new Date() },
  });
  return result.count;
}

export async function revokeAllUserRefreshTokens(
  userId: string,
  db: DbClient = getPrismaClient(),
): Promise<number> {
  const result = await db.refreshToken.updateMany({
    where: { userId, revokedAt: null },
    data: { revokedAt: new Date() },
  });
  return result.count;
}
