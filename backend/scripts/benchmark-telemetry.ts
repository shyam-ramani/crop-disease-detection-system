/**
 * Controlled local Phase 12 telemetry ingestion benchmark.
 * Evaluates validation, clock checks, and deduplicated ingestion throughput across
 * 10, 50, and 100 concurrent simulated devices in isolated memory mode (never touches prod DB).
 *
 * Usage: npx tsx scripts/benchmark-telemetry.ts
 */
import { performance } from "node:perf_hooks";
import type { IotDevice, Sensor } from "@prisma/client";
import {
  ingestMqttTelemetryMessage,
  type TelemetryIngestionDeps,
} from "../src/services/telemetry.service.js";

const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";

function makeDevice(idx: number): IotDevice & { sensors: Sensor[] } {
  const devId = `880e8400-e29b-41d4-a716-${String(idx).padStart(12, "0")}`;
  return {
    id: devId,
    farmId: FARM_ID,
    registeredById: null,
    deviceKey: `dev_bench_${idx}`,
    name: `Bench Device ${idx}`,
    deviceType: "VIRTUAL",
    firmwareVersion: "1.0.0",
    hardwareModel: null,
    serialNumber: null,
    metadata: null,
    status: "ONLINE",
    isActive: true,
    deactivatedAt: null,
    lastSeenAt: null,
    createdAt: new Date(),
    updatedAt: new Date(),
    sensors: [
      {
        id: `110e8400-e29b-41d4-a716-${String(idx).padStart(12, "0")}`,
        deviceId: devId,
        sensorType: "TEMPERATURE",
        unit: "°C",
        label: "Temp",
        calibrationOffset: null,
        minThreshold: null,
        maxThreshold: null,
        isActive: true,
        createdAt: new Date(),
        updatedAt: new Date(),
      },
      {
        id: `220e8400-e29b-41d4-a716-${String(idx).padStart(12, "0")}`,
        deviceId: devId,
        sensorType: "HUMIDITY",
        unit: "%",
        label: "Hum",
        calibrationOffset: null,
        minThreshold: null,
        maxThreshold: null,
        isActive: true,
        createdAt: new Date(),
        updatedAt: new Date(),
      },
    ],
  };
}

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length));
  return Number((sorted[idx] ?? 0).toFixed(2));
}

async function runScenario(deviceCount: number, messagesPerDevice: number): Promise<void> {
  const devices = Array.from({ length: deviceCount }, (_, i) => makeDevice(i + 1));
  const lookupMap = new Map(devices.map((d) => [d.deviceKey, d]));

  const deps: TelemetryIngestionDeps = {
    findDevice: async (_farmId, identifier) => lookupMap.get(identifier) ?? null,
    insertReadings: async (rows) => ({ insertedCount: rows.length }),
    updateConnectivity: async () => undefined,
  };

  const latenciesMs: number[] = [];
  let errorCount = 0;
  const rssBeforeMb = process.memoryUsage().rss / (1024 * 1024);
  const startWall = performance.now();

  await Promise.all(
    devices.map(async (dev) => {
      for (let m = 0; m < messagesPerDevice; m += 1) {
        const t0 = performance.now();
        const topic = `v1/farms/${FARM_ID}/devices/${dev.deviceKey}/telemetry`;
        const payload = JSON.stringify({
          schemaVersion: "1.0",
          messageId: `bench-${dev.deviceKey}-${m}`,
          deviceKey: dev.deviceKey,
          timestamp: new Date().toISOString(),
          readings: { temperature: 28 + (m % 5), humidity: 68 + (m % 7) },
        });
        const res = await ingestMqttTelemetryMessage(topic, payload, new Date(), deps);
        if (!res.accepted) errorCount += 1;
        latenciesMs.push(performance.now() - t0);
      }
    }),
  );

  const totalMs = performance.now() - startWall;
  const rssAfterMb = process.memoryUsage().rss / (1024 * 1024);
  latenciesMs.sort((a, b) => a - b);
  const totalMsgs = deviceCount * messagesPerDevice;
  const avg = latenciesMs.reduce((a, b) => a + b, 0) / latenciesMs.length;

  process.stdout.write(
    `${JSON.stringify({
      concurrentDevices: deviceCount,
      totalMessages: totalMsgs,
      throughputMsgPerSec: Number(((totalMsgs / totalMs) * 1000).toFixed(1)),
      avgLatencyMs: Number(avg.toFixed(2)),
      p95LatencyMs: percentile(latenciesMs, 95),
      p99LatencyMs: percentile(latenciesMs, 99),
      errorRate: Number((errorCount / totalMsgs).toFixed(4)),
      rssDeltaMb: Number((rssAfterMb - rssBeforeMb).toFixed(2)),
    })}\n`,
  );
}

async function main(): Promise<void> {
  await runScenario(10, 20);
  await runScenario(50, 20);
  await runScenario(100, 20);
}

void main();
