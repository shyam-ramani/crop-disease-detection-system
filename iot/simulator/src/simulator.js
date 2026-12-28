import mqtt from "mqtt";
import { createSeededRng, generateRealisticReadingState } from "./prng.js";
import { assertScenarioAllowed, buildScenarioMessages } from "./scenarios.js";

export function buildDeviceTopics(farmId, deviceKey) {
  const base = `v1/farms/${farmId}/devices/${deviceKey}`;
  return {
    telemetry: `${base}/telemetry`,
    status: `${base}/status`,
    commands: `${base}/commands`,
    ack: `${base}/ack`,
  };
}

export class VirtualSensorDevice {
  constructor(options) {
    this.farmId = options.farmId;
    this.deviceKey = options.deviceKey;
    this.deviceSecret = options.deviceSecret;
    this.name = options.name || options.deviceKey;
    this.firmwareVersion = options.firmwareVersion || "1.0.0-sim";
    this.brokerUrl = options.brokerUrl || "mqtt://localhost:1883";
    this.publishIntervalMs = options.publishIntervalMs ?? 5000;
    this.heartbeatIntervalMs = options.heartbeatIntervalMs ?? 15000;
    this.scenario = options.scenario || "normal";
    this.allowFaultInjection = Boolean(options.allowFaultInjection);
    this.replayRecords = options.replayRecords || null;
    this.rng = createSeededRng(options.seed ?? 20261228);
    this.topics = buildDeviceTopics(this.farmId, this.deviceKey);
    this.client = null;
    this.telemetryTimer = null;
    this.heartbeatTimer = null;
    this.lastReadings = undefined;
    this.lastPublishedFrame = null;
    this.tickCount = 0;

    assertScenarioAllowed(this.scenario, {
      allowFaultInjection: this.allowFaultInjection,
    });
  }

  start() {
    if (this.client) return;

    this.client = mqtt.connect(this.brokerUrl, {
      clientId: this.deviceKey,
      username: this.deviceKey,
      password: this.deviceSecret,
      reconnectPeriod: 3000,
      will: {
        topic: this.topics.status,
        payload: JSON.stringify({
          status: "OFFLINE",
          reason: "unexpected_disconnect",
          virtual: true,
        }),
        qos: 1,
        retain: true,
      },
    });

    this.client.on("connect", () => {
      this.publishStatus("ONLINE", "device_connected");
      this.client?.subscribe(this.topics.commands, { qos: 1 });
      this.scheduleLoops();
    });

    this.client.on("message", (_topic, buffer) => {
      this.handleIncomingCommand(buffer);
    });
  }

  scheduleLoops() {
    if (this.telemetryTimer) clearInterval(this.telemetryTimer);
    if (this.heartbeatTimer) clearInterval(this.heartbeatTimer);

    this.telemetryTimer = setInterval(() => {
      this.publishTick();
    }, this.publishIntervalMs);

    this.heartbeatTimer = setInterval(() => {
      this.publishStatus("ONLINE", "periodic_heartbeat");
    }, this.heartbeatIntervalMs);
  }

  publishStatus(status, reason) {
    if (!this.client?.connected) return;
    this.client.publish(
      this.topics.status,
      JSON.stringify({
        status,
        reason,
        firmwareVersion: this.firmwareVersion,
        virtual: true,
        timestamp: new Date().toISOString(),
      }),
      { qos: 1, retain: true },
    );
  }

  publishTick(now = new Date()) {
    if (!this.client?.connected) return;

    if (this.replayRecords && this.tickCount < this.replayRecords.length) {
      const record = this.replayRecords[this.tickCount];
      this.tickCount += 1;
      this.client.publish(
        this.topics.telemetry,
        JSON.stringify({
          schemaVersion: "1.0",
          messageId: record.messageId || `replay-${this.deviceKey}-${this.tickCount}`,
          deviceKey: this.deviceKey,
          timestamp: record.timestamp || now.toISOString(),
          readings: record.readings,
        }),
        { qos: 1 },
      );
      return;
    }

    this.lastReadings = generateRealisticReadingState(this.lastReadings, now, this.rng);
    const messages = buildScenarioMessages({
      scenario: this.scenario,
      deviceKey: this.deviceKey,
      baseReadings: this.lastReadings,
      tickIndex: this.tickCount,
      now,
      lastMessage: this.lastPublishedFrame,
    });
    this.tickCount += 1;

    for (const msg of messages) {
      if (msg.payload) {
        this.lastPublishedFrame = msg.payload;
        this.client.publish(this.topics.telemetry, JSON.stringify(msg.payload), { qos: msg.qos });
      } else if (msg.rawPayload) {
        this.client.publish(this.topics.telemetry, msg.rawPayload, { qos: msg.qos });
      }
    }

    if (this.scenario === "device_offline" || (this.scenario === "device_reconnection" && this.tickCount === 3)) {
      this.publishStatus("OFFLINE", `scenario:${this.scenario}`);
      this.client?.end(true);
    }
  }

  handleIncomingCommand(buffer) {
    let command;
    try {
      command = JSON.parse(buffer.toString("utf8"));
    } catch {
      return;
    }

    if (!command?.correlationId) return;

    if (command.commandType === "SET_INTERVAL" && Number(command.payload?.intervalMs) >= 1000) {
      this.publishIntervalMs = Number(command.payload.intervalMs);
      this.scheduleLoops();
    }

    this.client?.publish(
      this.topics.ack,
      JSON.stringify({
        correlationId: command.correlationId,
        status: "ACKED",
        result: { executedCommand: command.commandType, virtual: true },
        timestamp: new Date().toISOString(),
      }),
      { qos: 1 },
    );
  }

  async stop() {
    if (this.telemetryTimer) clearInterval(this.telemetryTimer);
    if (this.heartbeatTimer) clearInterval(this.heartbeatTimer);
    if (!this.client) return;

    this.publishStatus("OFFLINE", "graceful_shutdown");
    const activeClient = this.client;
    this.client = null;
    await new Promise((resolve) => activeClient.end(false, {}, resolve));
  }
}
