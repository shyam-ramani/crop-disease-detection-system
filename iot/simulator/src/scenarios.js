import { randomUUID } from "node:crypto";

export const SUPPORTED_SCENARIOS = [
  "normal",
  "high_temperature",
  "high_humidity",
  "low_soil_moisture",
  "prolonged_leaf_wetness",
  "missing_readings",
  "duplicate_telemetry",
  "malformed_telemetry",
  "delayed_telemetry",
  "out_of_order_telemetry",
  "device_offline",
  "device_reconnection",
  "broker_restart",
  "multi_device_concurrent",
  "backend_unavailable",
];

export const FAULT_INJECTION_SCENARIOS = new Set([
  "missing_readings",
  "duplicate_telemetry",
  "malformed_telemetry",
  "delayed_telemetry",
  "out_of_order_telemetry",
  "device_offline",
  "broker_restart",
  "backend_unavailable",
]);

export function assertScenarioAllowed(
  scenario,
  { allowFaultInjection = false, nodeEnv = process.env.NODE_ENV || "development" } = {},
) {
  if (!SUPPORTED_SCENARIOS.includes(scenario)) {
    throw new Error(`Unsupported simulator scenario: ${scenario}`);
  }
  if (FAULT_INJECTION_SCENARIOS.has(scenario)) {
    if (nodeEnv === "production") {
      throw new Error(`Fault-injection scenario '${scenario}' is prohibited in production`);
    }
    if (!allowFaultInjection) {
      throw new Error(
        `Fault-injection scenario '${scenario}' requires ALLOW_FAULT_INJECTION=true`,
      );
    }
  }
}

/**
 * Produces one or more MQTT frames according to the active test scenario.
 */
export function buildScenarioMessages({
  scenario = "normal",
  deviceKey,
  baseReadings,
  tickIndex = 0,
  now = new Date(),
  lastMessage = null,
}) {
  const readings = { ...baseReadings };
  let timestamp = new Date(now.getTime());
  const messageId = randomUUID();

  switch (scenario) {
    case "high_temperature":
      readings.temperature = 41.5 + (tickIndex % 3) * 0.6;
      readings.humidity = Math.min(readings.humidity, 38.0);
      break;
    case "high_humidity":
      readings.humidity = 92.4 + (tickIndex % 4) * 0.5;
      break;
    case "low_soil_moisture":
      readings.soilMoisture = 11.5 - (tickIndex % 3) * 0.4;
      break;
    case "prolonged_leaf_wetness":
      readings.leafWetness = 88.0 + (tickIndex % 3) * 1.2;
      readings.humidity = Math.max(readings.humidity, 85.0);
      break;
    case "missing_readings":
      delete readings.soilMoisture;
      delete readings.leafWetness;
      break;
    case "malformed_telemetry":
      return [
        {
          rawPayload: '{"schemaVersion":"1.0","messageId":"bad-json"',
          qos: 1,
          scenarioTag: scenario,
        },
      ];
    case "delayed_telemetry":
      timestamp = new Date(now.getTime() - 25 * 60 * 1000);
      break;
    case "out_of_order_telemetry": {
      const earlier = new Date(now.getTime() - 10 * 60 * 1000);
      const newer = new Date(now.getTime());
      return [
        {
          payload: {
            schemaVersion: "1.0",
            messageId: randomUUID(),
            deviceKey,
            timestamp: newer.toISOString(),
            readings,
          },
          qos: 1,
          scenarioTag: scenario,
        },
        {
          payload: {
            schemaVersion: "1.0",
            messageId: randomUUID(),
            deviceKey,
            timestamp: earlier.toISOString(),
            readings: { ...readings, temperature: readings.temperature - 1.5 },
          },
          qos: 1,
          scenarioTag: scenario,
        },
      ];
    }
    case "duplicate_telemetry": {
      const frame = lastMessage ?? {
        schemaVersion: "1.0",
        messageId,
        deviceKey,
        timestamp: timestamp.toISOString(),
        readings,
      };
      return [
        { payload: frame, qos: 1, scenarioTag: scenario },
        { payload: frame, qos: 1, scenarioTag: scenario },
      ];
    }
    case "device_offline":
      return [];
    default:
      break;
  }

  return [
    {
      payload: {
        schemaVersion: "1.0",
        messageId,
        deviceKey,
        timestamp: timestamp.toISOString(),
        readings,
      },
      qos: 1,
      scenarioTag: scenario,
    },
  ];
}
