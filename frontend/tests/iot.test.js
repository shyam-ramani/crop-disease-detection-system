import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { buildReadingsCsv, computeChartSeries, SENSOR_METADATA } from "../src/services/iot.service.js";

describe("Frontend IoT service utilities", () => {
  it("formats CSV rows cleanly with escaped device names", () => {
    const csv = buildReadingsCsv([
      {
        recordedAt: "2026-12-28T10:00:00.000Z",
        deviceRecordedAt: "2026-12-28T09:59:55.000Z",
        value: 29.4,
        sensor: {
          sensorType: "TEMPERATURE",
          unit: "°C",
          device: { name: 'Cotton "North" Plot' },
        },
      },
    ]);

    assert.match(csv, /^recordedAt,deviceRecordedAt,deviceName,sensorType,value,unit/);
    assert.match(csv, /"Cotton ""North"" Plot",TEMPERATURE,29.4,°C/);
  });

  it("sorts time-series chart points chronologically", () => {
    const series = computeChartSeries([
      { id: "2", recordedAt: "2026-12-28T12:00:00.000Z", value: 31.2, sensor: { unit: "°C" } },
      { id: "1", recordedAt: "2026-12-28T10:00:00.000Z", value: 26.8, sensor: { unit: "°C" } },
    ]);

    assert.equal(series[0].id, "1");
    assert.equal(series[1].id, "2");
    assert.equal(series[0].value, 26.8);
    assert.equal(SENSOR_METADATA.LEAF_WETNESS.unit, "%");
  });
});
