import { EventEmitter } from "node:events";
import type { SensorType } from "@prisma/client";

export interface LiveTelemetryEvent {
  farmId: string;
  deviceId: string;
  deviceKey: string;
  recordedAt: string;
  deviceRecordedAt: string;
  readings: Array<{
    sensorId: string;
    sensorType: SensorType;
    unit: string;
    value: number;
  }>;
}

const farmEmitter = new EventEmitter();
farmEmitter.setMaxListeners(200);

export function emitFarmTelemetryEvent(event: LiveTelemetryEvent): void {
  farmEmitter.emit(`farm:${event.farmId}`, event);
}

export function subscribeToFarmTelemetry(
  farmId: string,
  listener: (event: LiveTelemetryEvent) => void,
): () => void {
  const channel = `farm:${farmId}`;
  farmEmitter.on(channel, listener);
  return () => {
    farmEmitter.off(channel, listener);
  };
}
