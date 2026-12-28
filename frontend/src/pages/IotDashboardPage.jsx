import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  Cpu,
  Download,
  KeyRound,
  Plus,
  PowerOff,
  RefreshCw,
  Thermometer,
  Wifi,
  WifiOff,
} from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { TelemetryLineChart } from "../components/TelemetryLineChart.jsx";
import { farmService } from "../services/farm.service.js";
import {
  buildReadingsCsv,
  computeChartSeries,
  CORE_SENSOR_TYPES,
  iotService,
  SENSOR_METADATA,
} from "../services/iot.service.js";

function deviceStatusVariant(status) {
  if (status === "ONLINE") return "success";
  if (status === "PROVISIONED" || status === "MAINTENANCE") return "info";
  if (status === "OFFLINE") return "warning";
  return "danger";
}

function trendLabel(trend) {
  if (trend === "UP") return "Rising";
  if (trend === "DOWN") return "Falling";
  if (trend === "STABLE") return "Steady";
  return "No trend yet";
}

export function IotDashboardPage() {
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [devices, setDevices] = useState([]);
  const [latestSnapshots, setLatestSnapshots] = useState([]);
  const [lastSyncAt, setLastSyncAt] = useState("");
  const [streamState, setStreamState] = useState("connecting");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Historical filters
  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [selectedSensorType, setSelectedSensorType] = useState("TEMPERATURE");
  const [range, setRange] = useState("24h");
  const [customFrom, setCustomFrom] = useState("");
  const [customTo, setCustomTo] = useState("");
  const [historyItems, setHistoryItems] = useState([]);
  const [historySummary, setHistorySummary] = useState({ count: 0, min: null, max: null, avg: null });
  const [historyLoading, setHistoryLoading] = useState(false);

  // Device registration & credential state
  const [showRegisterForm, setShowRegisterForm] = useState(false);
  const [deviceName, setDeviceName] = useState("");
  const [deviceType, setDeviceType] = useState("VIRTUAL");
  const [firmwareVersion, setFirmwareVersion] = useState("1.0.0-sim");
  const [registerBusy, setRegisterBusy] = useState(false);
  const [provisionedSecret, setProvisionedSecret] = useState(null);

  const loadFarmAndDevices = useCallback(async (farmId) => {
    if (!farmId) return;
    setLoading(true);
    setError("");
    try {
      const [devicesRes, latestRes] = await Promise.all([
        iotService.listDevices({ farmId, limit: 50 }),
        iotService.getLatestTelemetry(farmId),
      ]);
      setDevices(devicesRes.data || []);
      setLatestSnapshots(latestRes.sensors || []);
      setLastSyncAt(latestRes.serverTimestamp || new Date().toISOString());
    } catch (err) {
      setError(err?.message || "Unable to load IoT devices and live telemetry.");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    if (!selectedFarmId) return;
    setHistoryLoading(true);
    try {
      const params = {
        farmId: selectedFarmId,
        deviceId: selectedDeviceId || undefined,
        sensorType: selectedSensorType || undefined,
        limit: 100,
      };
      if (range === "custom") {
        if (customFrom) params.from = new Date(customFrom).toISOString();
        if (customTo) params.to = new Date(customTo).toISOString();
      } else {
        params.range = range;
      }

      const data = await iotService.getHistoricalReadings(params);
      setHistoryItems(data.items || []);
      setHistorySummary(data.summary || { count: 0, min: null, max: null, avg: null });
    } catch (err) {
      setError(err?.message || "Failed to fetch historical sensor readings.");
    } finally {
      setHistoryLoading(false);
    }
  }, [selectedFarmId, selectedDeviceId, selectedSensorType, range, customFrom, customTo]);

  useEffect(() => {
    let active = true;
    farmService
      .list({ limit: 50 })
      .then((res) => {
        if (!active) return;
        const list = res.data || [];
        setFarms(list);
        if (list.length > 0) {
          setSelectedFarmId(list[0].id);
        } else {
          setLoading(false);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err?.message || "Failed to load farms.");
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!selectedFarmId) return undefined;
    let active = true;

    Promise.all([
      iotService.listDevices({ farmId: selectedFarmId, limit: 50 }),
      iotService.getLatestTelemetry(selectedFarmId),
    ])
      .then(([devicesRes, latestRes]) => {
        if (!active) return;
        setDevices(devicesRes.data || []);
        setLatestSnapshots(latestRes.sensors || []);
        setLastSyncAt(latestRes.serverTimestamp || new Date().toISOString());
        setError("");
      })
      .catch((err) => {
        if (active) {
          setError(err?.message || "Unable to load IoT devices and live telemetry.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [selectedFarmId]);

  useEffect(() => {
    if (!selectedFarmId) return undefined;
    let active = true;

    const params = {
      farmId: selectedFarmId,
      deviceId: selectedDeviceId || undefined,
      sensorType: selectedSensorType || undefined,
      limit: 100,
    };
    if (range === "custom") {
      if (customFrom) params.from = new Date(customFrom).toISOString();
      if (customTo) params.to = new Date(customTo).toISOString();
    } else {
      params.range = range;
    }

    iotService
      .getHistoricalReadings(params)
      .then((data) => {
        if (!active) return;
        setHistoryItems(data.items || []);
        setHistorySummary(data.summary || { count: 0, min: null, max: null, avg: null });
      })
      .catch((err) => {
        if (active) {
          setError(err?.message || "Failed to fetch historical sensor readings.");
        }
      })
      .finally(() => {
        if (active) {
          setHistoryLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [selectedFarmId, selectedDeviceId, selectedSensorType, range, customFrom, customTo]);

  // Live SSE telemetry stream + visibility-aware fallback polling
  useEffect(() => {
    if (!selectedFarmId) return undefined;
    let isConnected = false;

    const unsubscribe = iotService.subscribeToFarmStream(selectedFarmId, {
      onConnected: () => {
        isConnected = true;
        setStreamState("connected");
      },
      onError: () => {
        isConnected = false;
        setStreamState("reconnecting");
      },
      onTelemetry: () => {
        isConnected = true;
        setStreamState("connected");
        void loadFarmAndDevices(selectedFarmId);
      },
    });

    const fallbackInterval = setInterval(() => {
      if (document.visibilityState === "visible" && !isConnected) {
        void loadFarmAndDevices(selectedFarmId);
      }
    }, 15_000);

    return () => {
      unsubscribe();
      clearInterval(fallbackInterval);
    };
  }, [selectedFarmId, loadFarmAndDevices]);

  const metricCards = useMemo(() => {
    return CORE_SENSOR_TYPES.map((sensorType) => {
      const meta = SENSOR_METADATA[sensorType];
      const matches = latestSnapshots.filter((s) => s.sensorType === sensorType);
      const preferred =
        matches.find((m) => m.value !== null && !m.isStale) ||
        matches.find((m) => m.value !== null) ||
        matches[0] ||
        null;
      return {
        sensorType,
        label: meta.label,
        unit: preferred?.unit || meta.unit,
        snapshot: preferred,
      };
    });
  }, [latestSnapshots]);

  const chartSeries = useMemo(() => computeChartSeries(historyItems), [historyItems]);

  async function handleRegisterDevice(event) {
    event.preventDefault();
    if (!selectedFarmId || !deviceName.trim()) return;

    setRegisterBusy(true);
    setError("");
    try {
      const created = await iotService.registerDevice({
        farmId: selectedFarmId,
        name: deviceName.trim(),
        deviceType,
        firmwareVersion: firmwareVersion.trim() || undefined,
        sensors: CORE_SENSOR_TYPES.map((sensorType) => ({ sensorType })),
      });
      setProvisionedSecret({
        deviceName: created.device?.name,
        ...created.credential,
      });
      setDeviceName("");
      setShowRegisterForm(false);
      await loadFarmAndDevices(selectedFarmId);
    } catch (err) {
      setError(err?.message || "Failed to register IoT device.");
    } finally {
      setRegisterBusy(false);
    }
  }

  async function handleRotateSecret(deviceId, name) {
    setError("");
    try {
      const rotated = await iotService.rotateCredential(deviceId, "Dashboard rotation");
      setProvisionedSecret({ deviceName: name, ...rotated });
      await loadFarmAndDevices(selectedFarmId);
    } catch (err) {
      setError(err?.message || "Failed to rotate device credential.");
    }
  }

  async function handleDeactivate(deviceId) {
    setError("");
    try {
      await iotService.deactivateDevice(deviceId);
      await loadFarmAndDevices(selectedFarmId);
    } catch (err) {
      setError(err?.message || "Failed to deactivate device.");
    }
  }

  function handleExportCsv() {
    const csv = buildReadingsCsv(historyItems);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `sensor-telemetry-${selectedSensorType.toLowerCase()}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">IoT Farm Monitoring & Devices</h1>
          <p className="page-subtitle">
            Track live microclimate readings, manage virtual or ESP32 sensors, and inspect historical trends.
          </p>
        </div>

        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <StatusBadge variant={streamState === "connected" ? "success" : "warning"}>
            {streamState === "connected" ? <Wifi size={13} /> : <WifiOff size={13} />}
            <span>{streamState === "connected" ? "Live Stream" : "Sync Polling"}</span>
          </StatusBadge>
          {lastSyncAt ? (
            <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
              Synced {new Date(lastSyncAt).toLocaleTimeString()}
            </span>
          ) : null}
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              void loadFarmAndDevices(selectedFarmId);
              void loadHistory();
            }}
          >
            <RefreshCw size={14} />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => setShowRegisterForm((v) => !v)}
            disabled={!selectedFarmId}
          >
            <Plus size={14} />
            <span>Register Device</span>
          </button>
        </div>
      </div>

      {error ? (
        <div className="alert alert-error" role="alert" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>{error}</span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => void loadFarmAndDevices(selectedFarmId)}
          >
            Retry
          </button>
        </div>
      ) : null}

      {provisionedSecret ? (
        <div className="card" style={{ marginBottom: 18, borderColor: "var(--brand-accent)", background: "var(--brand-soft)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
            <div>
              <strong>Save Device Credentials Now (Shown Once)</strong>
              <p style={{ margin: "4px 0 8px", fontSize: "0.86rem", color: "var(--text-secondary)" }}>
                Configure these credentials in your Virtual Simulator or ESP32 firmware for{" "}
                <strong>{provisionedSecret.deviceName}</strong>.
              </p>
              <div style={{ fontFamily: "monospace", fontSize: "0.84rem" }}>
                <div>Device Key: {provisionedSecret.deviceKey}</div>
                <div>Device Secret: {provisionedSecret.secret}</div>
              </div>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setProvisionedSecret(null)}
            >
              Dismiss
            </button>
          </div>
        </div>
      ) : null}

      {farms.length === 0 && !loading ? (
        <EmptyState
          title="No farms registered yet"
          description="Create a farm first before onboarding virtual simulators or ESP32 sensor nodes."
        />
      ) : (
        <>
          <div className="card" style={{ marginBottom: 18 }}>
            <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
              <label htmlFor="iot-farm-select" style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                Active Farm:
              </label>
              <select
                id="iot-farm-select"
                className="form-control"
                style={{ maxWidth: 320 }}
                value={selectedFarmId}
                onChange={(e) => {
                  setSelectedFarmId(e.target.value);
                  setSelectedDeviceId("");
                }}
              >
                {farms.map((farm) => (
                  <option key={farm.id} value={farm.id}>
                    {farm.name}
                  </option>
                ))}
              </select>
            </div>

            {showRegisterForm ? (
              <form
                onSubmit={handleRegisterDevice}
                style={{
                  marginTop: 16,
                  paddingTop: 16,
                  borderTop: "1px solid var(--border-color)",
                  display: "grid",
                  gap: 12,
                  gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                }}
              >
                <div>
                  <label className="form-label" htmlFor="device-name-input">
                    Device Name
                  </label>
                  <input
                    id="device-name-input"
                    className="form-control"
                    placeholder="e.g. Cotton North Plot Sim 1"
                    value={deviceName}
                    onChange={(e) => setDeviceName(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="form-label" htmlFor="device-type-select">
                    Device Kind
                  </label>
                  <select
                    id="device-type-select"
                    className="form-control"
                    value={deviceType}
                    onChange={(e) => setDeviceType(e.target.value)}
                  >
                    <option value="VIRTUAL">Virtual Simulator</option>
                    <option value="PHYSICAL">Physical ESP32 Hardware</option>
                  </select>
                </div>
                <div>
                  <label className="form-label" htmlFor="firmware-input">
                    Firmware Version
                  </label>
                  <input
                    id="firmware-input"
                    className="form-control"
                    value={firmwareVersion}
                    onChange={(e) => setFirmwareVersion(e.target.value)}
                  />
                </div>
                <div style={{ display: "flex", alignItems: "flex-end", gap: 8 }}>
                  <button type="submit" className="btn btn-primary" disabled={registerBusy}>
                    {registerBusy ? "Registering..." : "Create Device & Keys"}
                  </button>
                </div>
              </form>
            ) : null}
          </div>

          <h2 style={{ fontSize: "1.05rem", marginBottom: 10 }}>Live Environmental Telemetry</h2>
          <div className="grid-cards" style={{ marginBottom: 22 }}>
            {metricCards.map(({ sensorType, label, unit, snapshot }) => (
              <div key={sensorType} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span className="stat-card-label">
                    <Thermometer size={13} style={{ verticalAlign: "text-bottom" }} /> {label}
                  </span>
                  {snapshot?.value !== null && snapshot?.value !== undefined ? (
                    <StatusBadge variant={snapshot.isStale ? "warning" : "success"}>
                      {snapshot.isStale ? "Stale" : "Live"}
                    </StatusBadge>
                  ) : (
                    <StatusBadge variant="neutral">No Data</StatusBadge>
                  )}
                </div>

                <div className="stat-card-value" style={{ marginTop: 8 }}>
                  {loading
                    ? "..."
                    : snapshot?.value !== null && snapshot?.value !== undefined
                      ? `${snapshot.value} ${unit}`
                      : "—"}
                </div>

                <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>
                  {snapshot?.value !== null && snapshot?.value !== undefined ? (
                    <>
                      <div>Trend: {trendLabel(snapshot.trend)}</div>
                      <div>
                        Updated:{" "}
                        {new Date(snapshot.deviceRecordedAt || snapshot.recordedAt).toLocaleString()}
                      </div>
                    </>
                  ) : (
                    <span>Waiting for sensor telemetry</span>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="card" style={{ marginBottom: 22 }}>
            <div className="page-header" style={{ marginBottom: 12 }}>
              <div>
                <h2 style={{ margin: 0, fontSize: "1.05rem" }}>Historical Sensor Analytics</h2>
                <p className="page-subtitle">
                  Filter time-series data across devices and export CSV reports.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleExportCsv}
                disabled={historyItems.length === 0}
              >
                <Download size={14} />
                <span>Export CSV</span>
              </button>
            </div>

            <div
              style={{
                display: "grid",
                gap: 10,
                gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
                marginBottom: 16,
              }}
            >
              <select
                className="form-control"
                aria-label="Filter by device"
                value={selectedDeviceId}
                onChange={(e) => setSelectedDeviceId(e.target.value)}
              >
                <option value="">All Devices</option>
                {devices.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>

              <select
                className="form-control"
                aria-label="Filter by sensor metric"
                value={selectedSensorType}
                onChange={(e) => setSelectedSensorType(e.target.value)}
              >
                {CORE_SENSOR_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {SENSOR_METADATA[type].label} ({SENSOR_METADATA[type].unit})
                  </option>
                ))}
              </select>

              <select
                className="form-control"
                aria-label="Filter by time range"
                value={range}
                onChange={(e) => setRange(e.target.value)}
              >
                <option value="24h">Last 24 Hours</option>
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
                <option value="custom">Custom Range</option>
              </select>

              {range === "custom" ? (
                <>
                  <input
                    type="datetime-local"
                    className="form-control"
                    aria-label="Start date"
                    value={customFrom}
                    onChange={(e) => setCustomFrom(e.target.value)}
                  />
                  <input
                    type="datetime-local"
                    className="form-control"
                    aria-label="End date"
                    value={customTo}
                    onChange={(e) => setCustomTo(e.target.value)}
                  />
                </>
              ) : null}
            </div>

            <div style={{ display: "flex", gap: 18, marginBottom: 14, flexWrap: "wrap", fontSize: "0.85rem" }}>
              <span>
                Readings: <strong>{historySummary.count}</strong>
              </span>
              <span>
                Min: <strong>{historySummary.min ?? "—"}</strong>
              </span>
              <span>
                Avg: <strong>{historySummary.avg ?? "—"}</strong>
              </span>
              <span>
                Max: <strong>{historySummary.max ?? "—"}</strong>
              </span>
            </div>

            {historyLoading ? (
              <p style={{ color: "var(--text-secondary)" }}>Loading sensor history...</p>
            ) : (
              <TelemetryLineChart
                series={chartSeries}
                title={SENSOR_METADATA[selectedSensorType]?.label || selectedSensorType}
                unit={SENSOR_METADATA[selectedSensorType]?.unit || ""}
              />
            )}
          </div>

          <div className="card">
            <div className="page-header" style={{ marginBottom: 12 }}>
              <div>
                <h2 style={{ margin: 0, fontSize: "1.05rem" }}>Connected & Provisioned Devices</h2>
                <p className="page-subtitle">
                  Virtual simulators and physical ESP32 nodes share identical MQTT security contracts.
                </p>
              </div>
            </div>

            {devices.length === 0 ? (
              <EmptyState
                title="No IoT devices registered for this farm"
                description="Register a virtual simulator device to stream live environmental telemetry."
              />
            ) : (
              <div style={{ display: "grid", gap: 12 }}>
                {devices.map((device) => (
                  <div
                    key={device.id}
                    style={{
                      border: "1px solid var(--border-color)",
                      borderRadius: "var(--radius-md)",
                      padding: 14,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      flexWrap: "wrap",
                      gap: 12,
                    }}
                  >
                    <div>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <Cpu size={16} />
                        <strong>{device.name}</strong>
                        <StatusBadge variant={device.deviceType === "VIRTUAL" ? "info" : "neutral"}>
                          {device.deviceType === "VIRTUAL" ? "Virtual Simulator" : "Physical ESP32"}
                        </StatusBadge>
                        <StatusBadge variant={deviceStatusVariant(device.status)}>
                          <Activity size={12} />
                          <span>{device.status}</span>
                        </StatusBadge>
                      </div>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: 4 }}>
                        Key: <code>{device.deviceKey}</code> · Sensors: {device.sensors?.length ?? 0} · Last
                        seen:{" "}
                        {device.lastSeenAt ? new Date(device.lastSeenAt).toLocaleString() : "Never"}
                      </div>
                    </div>

                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={!device.isActive}
                        onClick={() => void handleRotateSecret(device.id, device.name)}
                      >
                        <KeyRound size={14} />
                        <span>Rotate Key</span>
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={!device.isActive}
                        onClick={() => void handleDeactivate(device.id)}
                      >
                        <PowerOff size={14} />
                        <span>Deactivate</span>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
