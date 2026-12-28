import mqtt, { type MqttClient } from "mqtt";
import { env } from "../../config/env.js";
import { logger } from "../../config/logger.js";
import {
  ingestMqttAckMessage,
  ingestMqttStatusMessage,
  ingestMqttTelemetryMessage,
  registerCommandPublisher,
} from "../../services/telemetry.service.js";
import { parseDeviceTopic } from "./topic-parser.js";

const TELEMETRY_WILDCARD = "v1/farms/+/devices/+/telemetry";
const STATUS_WILDCARD = "v1/farms/+/devices/+/status";
const ACK_WILDCARD = "v1/farms/+/devices/+/ack";

let client: MqttClient | null = null;
let inFlightQueueCount = 0;

export function getMqttConnectionStatus(): {
  enabled: boolean;
  connected: boolean;
  queuedMessages: number;
} {
  return {
    enabled: env.MQTT_ENABLED,
    connected: Boolean(client?.connected),
    queuedMessages: inFlightQueueCount,
  };
}

async function handleIncomingMessage(topic: string, payload: Buffer): Promise<void> {
  if (inFlightQueueCount >= env.MQTT_MAX_QUEUED_MESSAGES) {
    logger.warn(
      { topic, inFlightQueueCount, maxQueued: env.MQTT_MAX_QUEUED_MESSAGES },
      "Dropping MQTT message because backend ingestion queue reached capacity",
    );
    return;
  }

  inFlightQueueCount += 1;
  try {
    const parsedTopic = parseDeviceTopic(topic);
    if (!parsedTopic) {
      return;
    }

    if (parsedTopic.channel === "telemetry") {
      await ingestMqttTelemetryMessage(topic, payload);
    } else if (parsedTopic.channel === "status") {
      await ingestMqttStatusMessage(topic, payload);
    } else if (parsedTopic.channel === "ack") {
      await ingestMqttAckMessage(topic, payload);
    }
  } catch (error) {
    logger.error(
      {
        topic,
        err: error instanceof Error ? { name: error.name, message: error.message } : undefined,
      },
      "Failed processing incoming MQTT message",
    );
  } finally {
    inFlightQueueCount = Math.max(0, inFlightQueueCount - 1);
  }
}

export async function startMqttWorker(): Promise<void> {
  if (!env.MQTT_ENABLED || !env.MQTT_BROKER_URL) {
    logger.info("MQTT telemetry worker disabled (MQTT_ENABLED=false)");
    return;
  }

  if (client) {
    return;
  }

  client = mqtt.connect(env.MQTT_BROKER_URL, {
    clientId: env.MQTT_CLIENT_ID,
    username: env.MQTT_USERNAME,
    password: env.MQTT_PASSWORD,
    reconnectPeriod: 5000,
    connectTimeout: 10_000,
    clean: false,
  });

  client.on("connect", () => {
    logger.info({ clientId: env.MQTT_CLIENT_ID }, "Connected to MQTT broker");
    client?.subscribe([TELEMETRY_WILDCARD, STATUS_WILDCARD, ACK_WILDCARD], { qos: 1 }, (err) => {
      if (err) {
        logger.error({ err: { message: err.message } }, "Failed subscribing to MQTT topics");
      }
    });
  });

  client.on("reconnect", () => {
    logger.warn("Reconnecting to MQTT broker");
  });

  client.on("error", (error) => {
    logger.warn({ err: { name: error.name, message: error.message } }, "MQTT client error");
  });

  client.on("message", (topic, payload) => {
    void handleIncomingMessage(topic, payload);
  });

  registerCommandPublisher(async (topic, payload) => {
    if (!client?.connected) {
      return false;
    }

    return new Promise<boolean>((resolve) => {
      client?.publish(topic, JSON.stringify(payload), { qos: 1 }, (err) => {
        if (err) {
          logger.warn({ topic, err: { message: err.message } }, "Failed publishing MQTT command");
          resolve(false);
          return;
        }
        resolve(true);
      });
    });
  });
}

export async function stopMqttWorker(): Promise<void> {
  registerCommandPublisher(null);
  if (!client) {
    return;
  }

  const activeClient = client;
  client = null;
  await new Promise<void>((resolve) => {
    activeClient.end(false, {}, () => {
      resolve();
    });
  });
  logger.info("Disconnected MQTT telemetry worker");
}
