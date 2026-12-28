import { readFile } from "node:fs/promises";
import path from "node:path";
import { VirtualSensorDevice } from "./simulator.js";

async function main() {
  const brokerUrl = process.env.MQTT_BROKER_URL || "mqtt://localhost:1883";
  const publishIntervalMs = Number(process.env.PUBLISH_INTERVAL_MS || 5000);
  const heartbeatIntervalMs = Number(process.env.HEARTBEAT_INTERVAL_MS || 15000);
  const scenario = process.env.SCENARIO || "normal";
  const seed = Number(process.env.SIMULATOR_SEED || 20261228);
  const allowFaultInjection = process.env.ALLOW_FAULT_INJECTION === "true";
  const configPath = path.resolve(process.env.DEVICES_CONFIG_PATH || "./devices.example.json");

  const raw = await readFile(configPath, "utf8");
  const deviceConfigs = JSON.parse(raw);

  let replayRecords = null;
  if (process.env.REPLAY_FILE_PATH) {
    const replayRaw = await readFile(path.resolve(process.env.REPLAY_FILE_PATH), "utf8");
    replayRecords = JSON.parse(replayRaw);
  }

  const devices = deviceConfigs.map(
    (cfg, idx) =>
      new VirtualSensorDevice({
        ...cfg,
        brokerUrl,
        publishIntervalMs,
        heartbeatIntervalMs,
        scenario,
        seed: seed + idx * 101,
        allowFaultInjection,
        replayRecords,
      }),
  );

  for (const device of devices) {
    device.start();
    console.log(`[simulator] Started ${device.name} (${device.deviceKey}) -> ${brokerUrl} [${scenario}]`);
  }

  const shutdown = async () => {
    await Promise.all(devices.map((d) => d.stop()));
    process.exit(0);
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

main().catch((err) => {
  console.error("[simulator] Fatal startup error:", err.message);
  process.exit(1);
});
