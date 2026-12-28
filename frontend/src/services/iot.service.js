import { apiRequest, getAccessToken, getApiBaseUrl } from "./api.js";

function toQueryString(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      qs.set(key, String(value));
    }
  });
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

export const SENSOR_METADATA = {
  TEMPERATURE: { label: "Air Temperature", unit: "°C" },
  HUMIDITY: { label: "Air Humidity", unit: "%" },
  SOIL_MOISTURE: { label: "Soil Moisture", unit: "%" },
  SOIL_TEMPERATURE: { label: "Soil Temperature", unit: "°C" },
  LIGHT_INTENSITY: { label: "Light Intensity", unit: "lux" },
  LEAF_WETNESS: { label: "Leaf Wetness", unit: "%" },
};

export const CORE_SENSOR_TYPES = [
  "TEMPERATURE",
  "HUMIDITY",
  "SOIL_MOISTURE",
  "SOIL_TEMPERATURE",
  "LIGHT_INTENSITY",
  "LEAF_WETNESS",
];

export function buildReadingsCsv(readings = []) {
  const header = ["recordedAt", "deviceRecordedAt", "deviceName", "sensorType", "value", "unit"];
  const rows = readings.map((item) => [
    item.recordedAt || "",
    item.deviceRecordedAt || "",
    `"${String(item.sensor?.device?.name || "").replace(/"/g, '""')}"`,
    item.sensor?.sensorType || "",
    item.value ?? "",
    item.sensor?.unit || "",
  ]);
  return [header.join(","), ...rows.map((r) => r.join(","))].join("\n");
}

export function computeChartSeries(readings = []) {
  return [...readings]
    .sort(
      (a, b) =>
        new Date(a.deviceRecordedAt || a.recordedAt).getTime() -
        new Date(b.deviceRecordedAt || b.recordedAt).getTime(),
    )
    .map((item) => ({
      id: item.id,
      timestamp: item.deviceRecordedAt || item.recordedAt,
      value: Number(item.value),
      unit: item.sensor?.unit || "",
    }));
}

export const iotService = {
  async listDevices(params = {}) {
    return apiRequest(`/devices${toQueryString(params)}`);
  },

  async registerDevice(payload) {
    const res = await apiRequest("/devices", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data;
  },

  async updateDevice(deviceId, payload) {
    const res = await apiRequest(`/devices/${deviceId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return res.data.device;
  },

  async deactivateDevice(deviceId) {
    const res = await apiRequest(`/devices/${deviceId}/deactivate`, {
      method: "POST",
    });
    return res.data.device;
  },

  async configureSensors(deviceId, sensors) {
    const res = await apiRequest(`/devices/${deviceId}/sensors`, {
      method: "PUT",
      body: JSON.stringify({ sensors }),
    });
    return res.data.sensors;
  },

  async rotateCredential(deviceId, label) {
    const res = await apiRequest(`/devices/${deviceId}/credentials/rotate`, {
      method: "POST",
      body: JSON.stringify(label ? { label } : {}),
    });
    return res.data.credential;
  },

  async getLatestTelemetry(farmId) {
    const res = await apiRequest(`/sensors/farms/${farmId}/latest`);
    return res.data;
  },

  async getHistoricalReadings(params = {}) {
    const res = await apiRequest(`/sensors/readings${toQueryString(params)}`);
    return res.data;
  },

  /**
   * Opens an authenticated SSE stream using fetch ReadableStream so Bearer tokens
   * never appear in URL query strings.
   */
  subscribeToFarmStream(farmId, { onTelemetry, onConnected, onError }) {
    const controller = new AbortController();
    const token = getAccessToken();
    const baseUrl = getApiBaseUrl();

    (async () => {
      try {
        const response = await fetch(`${baseUrl}/sensors/farms/${farmId}/stream`, {
          method: "GET",
          credentials: "include",
          headers: token ? { Authorization: `Bearer ${token}` } : {},
          signal: controller.signal,
        });

        if (!response.ok || !response.body) {
          onError?.(new Error(`Stream failed (${response.status})`));
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const chunks = buffer.split("\n\n");
          buffer = chunks.pop() || "";

          for (const chunk of chunks) {
            const lines = chunk.split("\n");
            let eventName = "message";
            let dataLine = "";
            for (const line of lines) {
              if (line.startsWith("event:")) {
                eventName = line.slice(6).trim();
              } else if (line.startsWith("data:")) {
                dataLine = line.slice(5).trim();
              }
            }
            if (!dataLine) continue;
            const parsed = JSON.parse(dataLine);
            if (eventName === "connected") {
              onConnected?.(parsed);
            } else if (eventName === "telemetry") {
              onTelemetry?.(parsed);
            }
          }
        }
      } catch (err) {
        if (err?.name !== "AbortError") {
          onError?.(err);
        }
      }
    })();

    return () => controller.abort();
  },
};
