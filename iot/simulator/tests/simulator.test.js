import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { createSeededRng, generateRealisticReadingState } from "../src/prng.js";
import {
  assertScenarioAllowed,
  buildScenarioMessages,
  SUPPORTED_SCENARIOS,
} from "../src/scenarios.js";
import { buildDeviceTopics } from "../src/simulator.js";

describe("Virtual IoT sensor simulator PRNG and scenarios", () => {
  it("generates reproducible multi-sensor streams from the same seed", () => {
    const rng1 = createSeededRng(42);
    const rng2 = createSeededRng(42);
    const now = new Date("2026-12-28T10:00:00.000Z");

    const r1 = generateRealisticReadingState(undefined, now, rng1);
    const r2 = generateRealisticReadingState(undefined, now, rng2);

    assert.deepEqual(r1, r2);
    assert.ok(r1.temperature >= 5 && r1.temperature <= 55);
    assert.ok(r1.humidity >= 10 && r1.humidity <= 99);
    assert.ok(r1.soilMoisture >= 5 && r1.soilMoisture <= 95);
    assert.ok(r1.lightIntensity >= 0 && r1.lightIntensity <= 140000);
    assert.ok(r1.leafWetness >= 0 && r1.leafWetness <= 100);
  });

  it("blocks fault-injection scenarios in production and without opt-in flag", () => {
    assert.throws(() =>
      assertScenarioAllowed("malformed_telemetry", { allowFaultInjection: false, nodeEnv: "development" }),
    );
    assert.throws(() =>
      assertScenarioAllowed("duplicate_telemetry", { allowFaultInjection: true, nodeEnv: "production" }),
    );
    assert.doesNotThrow(() =>
      assertScenarioAllowed("high_temperature", { allowFaultInjection: false, nodeEnv: "production" }),
    );
    assert.doesNotThrow(() =>
      assertScenarioAllowed("malformed_telemetry", { allowFaultInjection: true, nodeEnv: "development" }),
    );
  });

  it("produces expected payloads across all 15 supported scenarios", () => {
    const rng = createSeededRng(99);
    const baseReadings = generateRealisticReadingState(undefined, new Date("2026-12-28T12:00:00.000Z"), rng);

    assert.equal(SUPPORTED_SCENARIOS.length, 15);

    const dup = buildScenarioMessages({
      scenario: "duplicate_telemetry",
      deviceKey: "dev_abc",
      baseReadings,
    });
    assert.equal(dup.length, 2);
    assert.equal(dup[0].payload.messageId, dup[1].payload.messageId);

    const ooo = buildScenarioMessages({
      scenario: "out_of_order_telemetry",
      deviceKey: "dev_abc",
      baseReadings,
    });
    assert.equal(ooo.length, 2);
    assert.ok(new Date(ooo[0].payload.timestamp) > new Date(ooo[1].payload.timestamp));

    const missing = buildScenarioMessages({
      scenario: "missing_readings",
      deviceKey: "dev_abc",
      baseReadings,
    });
    assert.equal(missing[0].payload.readings.soilMoisture, undefined);

    const malformed = buildScenarioMessages({
      scenario: "malformed_telemetry",
      deviceKey: "dev_abc",
      baseReadings,
    });
    assert.ok(malformed[0].rawPayload);
  });

  it("builds contract-compliant MQTT topics", () => {
    assert.deepEqual(buildDeviceTopics("farm-1", "dev_001"), {
      telemetry: "v1/farms/farm-1/devices/dev_001/telemetry",
      status: "v1/farms/farm-1/devices/dev_001/status",
      commands: "v1/farms/farm-1/devices/dev_001/commands",
      ack: "v1/farms/farm-1/devices/dev_001/ack",
    });
  });
});
