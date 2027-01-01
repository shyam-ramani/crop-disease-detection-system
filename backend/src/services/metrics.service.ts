import { checkDatabaseHealth, getPrismaClient } from "../config/database.js";
import { getMqttConnectionStatus } from "../integrations/mqtt/mqtt-worker.service.js";
import { AppError } from "../errors/AppError.js";
import { getAiServiceStatus } from "./ai.service.js";

const MAX_LATENCY_SAMPLES = 500;
const latencySamplesMs: number[] = [];

const counters = {
  httpRequestsTotal: 0,
  httpClientErrorsTotal: 0,
  httpServerErrorsTotal: 0,
  telemetryMessagesTotal: 0,
  telemetryAcceptedTotal: 0,
  telemetryRejectedTotal: 0,
  telemetryDeduplicatedTotal: 0,
  storageFailuresTotal: 0,
};

export function recordHttpRequestMetric(durationMs: number, statusCode: number): void {
  counters.httpRequestsTotal += 1;
  if (statusCode >= 400 && statusCode < 500) {
    counters.httpClientErrorsTotal += 1;
  } else if (statusCode >= 500) {
    counters.httpServerErrorsTotal += 1;
  }

  latencySamplesMs.push(Math.max(0, Number(durationMs.toFixed(2))));
  if (latencySamplesMs.length > MAX_LATENCY_SAMPLES) {
    latencySamplesMs.shift();
  }
}

export function recordTelemetryIngestionMetric(outcome: {
  accepted: boolean;
  insertedCount: number;
  deduplicatedCount: number;
}): void {
  counters.telemetryMessagesTotal += 1;
  if (!outcome.accepted) {
    counters.telemetryRejectedTotal += 1;
    return;
  }
  if (outcome.insertedCount > 0) {
    counters.telemetryAcceptedTotal += outcome.insertedCount;
  }
  if (outcome.deduplicatedCount > 0) {
    counters.telemetryDeduplicatedTotal += outcome.deduplicatedCount;
  }
}

export function recordStorageFailureMetric(): void {
  counters.storageFailuresTotal += 1;
}

export function resetRuntimeMetrics(): void {
  latencySamplesMs.length = 0;
  counters.httpRequestsTotal = 0;
  counters.httpClientErrorsTotal = 0;
  counters.httpServerErrorsTotal = 0;
  counters.telemetryMessagesTotal = 0;
  counters.telemetryAcceptedTotal = 0;
  counters.telemetryRejectedTotal = 0;
  counters.telemetryDeduplicatedTotal = 0;
  counters.storageFailuresTotal = 0;
}

function computePercentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length));
  return sorted[idx] ?? 0;
}

async function getDeviceFleetSummary(): Promise<{
  available: boolean;
  totalActive: number;
  onlineCount: number;
}> {
  try {
    const db = getPrismaClient();
    const [totalActive, onlineCount] = await Promise.all([
      db.iotDevice.count({ where: { isActive: true } }),
      db.iotDevice.count({ where: { isActive: true, status: "ONLINE" } }),
    ]);
    return { available: true, totalActive, onlineCount };
  } catch (error) {
    if (error instanceof AppError && error.message === "Database is not configured") {
      return { available: false, totalActive: 0, onlineCount: 0 };
    }
    return { available: false, totalActive: 0, onlineCount: 0 };
  }
}

export async function getOperationalMetricsSnapshot() {
  const [databaseHealthy, aiStatus, deviceFleet] = await Promise.all([
    checkDatabaseHealth(),
    getAiServiceStatus().catch(() => ({
      configuredProvider: "unknown",
      fallbackEnabled: false,
      health: { available: false, provider: "UNKNOWN", details: "Health check failed" },
    })),
    getDeviceFleetSummary(),
  ]);

  const sortedLatencies = [...latencySamplesMs].sort((a, b) => a - b);
  const avgLatencyMs =
    sortedLatencies.length > 0
      ? Number(
          (sortedLatencies.reduce((sum, val) => sum + val, 0) / sortedLatencies.length).toFixed(2),
        )
      : 0;

  const mem = process.memoryUsage();

  return {
    timestamp: new Date().toISOString(),
    uptimeSeconds: Math.floor(process.uptime()),
    memory: {
      rssMb: Number((mem.rss / (1024 * 1024)).toFixed(1)),
      heapUsedMb: Number((mem.heapUsed / (1024 * 1024)).toFixed(1)),
    },
    dependencies: {
      database: databaseHealthy ? "connected" : "unavailable",
      aiService: aiStatus,
      mqtt: getMqttConnectionStatus(),
    },
    iotFleet: deviceFleet,
    http: {
      requestsTotal: counters.httpRequestsTotal,
      clientErrorsTotal: counters.httpClientErrorsTotal,
      serverErrorsTotal: counters.httpServerErrorsTotal,
      avgLatencyMs,
      p95LatencyMs: computePercentile(sortedLatencies, 95),
      p99LatencyMs: computePercentile(sortedLatencies, 99),
    },
    telemetry: {
      messagesTotal: counters.telemetryMessagesTotal,
      acceptedReadingsTotal: counters.telemetryAcceptedTotal,
      rejectedMessagesTotal: counters.telemetryRejectedTotal,
      deduplicatedReadingsTotal: counters.telemetryDeduplicatedTotal,
    },
    storage: {
      failuresTotal: counters.storageFailuresTotal,
    },
  };
}
