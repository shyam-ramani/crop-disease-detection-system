import { checkDatabaseHealth } from "../config/database.js";

export interface LivenessStatus {
  status: "healthy";
  timestamp: string;
  uptime: number;
}

export interface ReadinessStatus {
  isReady: boolean;
  status: "ready" | "not_ready";
  timestamp: string;
  uptime: number;
  checks: {
    database: "connected" | "unavailable";
  };
}

export function getLivenessStatus(): LivenessStatus {
  return {
    status: "healthy",
    timestamp: new Date().toISOString(),
    uptime: Math.floor(process.uptime()),
  };
}

export async function getReadinessStatus(): Promise<ReadinessStatus> {
  const isDatabaseConnected = await checkDatabaseHealth();

  return {
    isReady: isDatabaseConnected,
    status: isDatabaseConnected ? "ready" : "not_ready",
    timestamp: new Date().toISOString(),
    uptime: Math.floor(process.uptime()),
    checks: {
      database: isDatabaseConnected ? "connected" : "unavailable",
    },
  };
}
