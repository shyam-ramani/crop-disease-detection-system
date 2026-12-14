import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "@prisma/client";
import { Pool } from "pg";
import { AppError } from "../errors/AppError.js";
import { env } from "./env.js";
import { logger } from "./logger.js";

interface DatabaseState {
  prisma: PrismaClient;
  pool: Pool;
}

const globalForDatabase = globalThis as typeof globalThis & {
  __smartCropDatabase?: DatabaseState;
};

function createDatabaseState(connectionString: string): DatabaseState {
  const pool = new Pool({
    connectionString,
    connectionTimeoutMillis: 5000,
  });

  pool.on("error", (err) => {
    logger.error({ err }, "Unexpected PostgreSQL pool error");
  });

  const adapter = new PrismaPg(pool);
  const prisma = new PrismaClient({
    adapter,
    log: env.isDevelopment ? ["warn", "error"] : ["error"],
  });

  return { prisma, pool };
}

function getOrCreateDatabaseState(): DatabaseState | null {
  if (!env.DATABASE_URL) {
    return null;
  }

  if (!globalForDatabase.__smartCropDatabase) {
    globalForDatabase.__smartCropDatabase = createDatabaseState(env.DATABASE_URL);
  }

  return globalForDatabase.__smartCropDatabase;
}

export function getPrismaClient(): PrismaClient {
  const state = getOrCreateDatabaseState();
  if (!state) {
    throw AppError.serviceUnavailable("Database is not configured");
  }
  return state.prisma;
}

/**
 * Initializes the database client when DATABASE_URL is configured and verifies
 * connectivity using a read-only query. Returns true when connected, false otherwise.
 */
export async function connectDatabase(): Promise<boolean> {
  if (!env.DATABASE_URL) {
    logger.warn("DATABASE_URL is not configured; starting without database connectivity");
    return false;
  }

  try {
    const prisma = getPrismaClient();
    await prisma.$connect();
    await prisma.$queryRaw`SELECT 1`;
    logger.info("PostgreSQL database connection verified");
    return true;
  } catch (error) {
    logger.warn(
      { err: error instanceof Error ? { name: error.name, message: error.message } : undefined },
      "PostgreSQL database is unreachable during startup; readiness checks will report unavailable",
    );
    return false;
  }
}

/**
 * Verifies live database availability via a safe read-only query.
 * Never exposes database credentials or raw driver details.
 */
export async function checkDatabaseHealth(): Promise<boolean> {
  if (!env.DATABASE_URL) {
    return false;
  }

  try {
    const prisma = getPrismaClient();
    await prisma.$queryRaw`SELECT 1`;
    return true;
  } catch (error) {
    logger.warn(
      { err: error instanceof Error ? { name: error.name, message: error.message } : undefined },
      "Database readiness check failed",
    );
    return false;
  }
}

export async function disconnectDatabase(): Promise<void> {
  const state = globalForDatabase.__smartCropDatabase;
  if (!state) {
    return;
  }

  try {
    await state.prisma.$disconnect();
    await state.pool.end();
    logger.info("Database connections closed cleanly");
  } finally {
    globalForDatabase.__smartCropDatabase = undefined;
  }
}
