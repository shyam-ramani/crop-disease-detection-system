import { useEffect, useState } from "react";
import { AlertTriangle, Bell, Check, CheckCheck, RefreshCw, ShieldAlert } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { useI18n } from "../context/i18n-context.js";
import { alertService } from "../services/alert.service.js";
import { farmService } from "../services/farm.service.js";

function alertVariant(severity) {
  if (severity === "CRITICAL") return "danger";
  if (severity === "WARNING") return "warning";
  return "info";
}

export function AlertsPage() {
  const { t } = useI18n();
  const [alerts, setAlerts] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [preferences, setPreferences] = useState(null);
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [selectedCrop, setSelectedCrop] = useState("cotton");
  const [riskResult, setRiskResult] = useState(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      alertService.list({ limit: 50 }),
      alertService.getPreferences(),
      farmService.list({ limit: 50 }),
    ])
      .then(([alertsData, prefsData, farmsRes]) => {
        if (!active) return;
        setAlerts(alertsData.items || []);
        setUnreadCount(alertsData.unreadCount ?? 0);
        setPreferences(prefsData);
        const farmList = farmsRes.data || [];
        setFarms(farmList);
        if (farmList.length > 0) setSelectedFarmId(farmList[0].id);
      })
      .catch((err) => {
        if (active) setError(err?.message || "Unable to load alerts and preferences.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  async function refreshAlerts() {
    setLoading(true);
    setError("");
    try {
      const data = await alertService.list({ limit: 50 });
      setAlerts(data.items || []);
      setUnreadCount(data.unreadCount ?? 0);
    } catch (err) {
      setError(err?.message || "Failed refreshing alerts.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAcknowledge(id) {
    try {
      const updated = await alertService.acknowledge(id);
      setAlerts((prev) => prev.map((a) => (a.id === id ? updated : a)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch (err) {
      setError(err?.message || "Failed to acknowledge alert.");
    }
  }

  async function handleMarkRead(id) {
    try {
      const updated = await alertService.markRead(id);
      setAlerts((prev) => prev.map((a) => (a.id === id ? updated : a)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch (err) {
      setError(err?.message || "Failed to mark alert read.");
    }
  }

  async function handleTogglePreference(field) {
    if (!preferences) return;
    try {
      const next = await alertService.updatePreferences({ [field]: !preferences[field] });
      setPreferences(next);
    } catch (err) {
      setError(err?.message || "Failed to update notification preferences.");
    }
  }

  async function handleCheckEnvironmentalRisk() {
    if (!selectedFarmId) return;
    setRiskLoading(true);
    setError("");
    try {
      const res = await alertService.assessEnvironmentalRisk({
        farmId: selectedFarmId,
        crop: selectedCrop,
      });
      setRiskResult(res);
      await refreshAlerts();
    } catch (err) {
      setError(err?.message || "Environmental risk check unavailable.");
    } finally {
      setRiskLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("alerts.title")}</h1>
          <p className="page-subtitle">{t("alerts.subtitle")}</p>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <StatusBadge variant={unreadCount > 0 ? "warning" : "success"}>
            <Bell size={13} />
            <span>{unreadCount} Unread</span>
          </StatusBadge>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => void refreshAlerts()}>
            <RefreshCw size={14} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="alert" style={{ background: "var(--warning-soft)", borderColor: "#f59e0b", marginBottom: 16 }}>
        <ShieldAlert size={16} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
        {t("alerts.disclaimer")}
      </div>

      {error ? (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      ) : null}

      <div className="card" style={{ marginBottom: 18 }}>
        <h2 style={{ margin: "0 0 8px", fontSize: "1.02rem" }}>
          Environmental Conducive Conditions Check (Member 1 Intelligence)
        </h2>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <select
            className="form-control"
            style={{ maxWidth: 260 }}
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
          <select
            className="form-control"
            style={{ maxWidth: 160 }}
            value={selectedCrop}
            onChange={(e) => setSelectedCrop(e.target.value)}
          >
            <option value="cotton">Cotton</option>
            <option value="groundnut">Groundnut</option>
          </select>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={!selectedFarmId || riskLoading}
            onClick={() => void handleCheckEnvironmentalRisk()}
          >
            {riskLoading ? "Checking..." : "Evaluate Environmental Risk"}
          </button>
        </div>
        {riskResult ? (
          <div style={{ marginTop: 10, fontSize: "0.86rem", color: "var(--text-secondary)" }}>
            Status: <strong>{riskResult.status}</strong> · Diagnosis Confirmed:{" "}
            <strong>{String(riskResult.diagnosisConfirmed)}</strong>
            <div>{riskResult.advisoryDisclaimer}</div>
          </div>
        ) : null}
      </div>

      {preferences ? (
        <div className="card" style={{ marginBottom: 18 }}>
          <h2 style={{ margin: "0 0 10px", fontSize: "1.02rem" }}>Notification Preferences</h2>
          <div style={{ display: "flex", gap: 18, flexWrap: "wrap", fontSize: "0.88rem" }}>
            <label>
              <input
                type="checkbox"
                checked={preferences.offlineAlerts}
                onChange={() => void handleTogglePreference("offlineAlerts")}
              />{" "}
              Device Offline & Reconnection Alerts
            </label>
            <label>
              <input
                type="checkbox"
                checked={preferences.malfunctionAlerts}
                onChange={() => void handleTogglePreference("malfunctionAlerts")}
              />{" "}
              Sensor Malfunction Alerts
            </label>
            <label>
              <input
                type="checkbox"
                checked={preferences.environmentalRiskAlerts}
                onChange={() => void handleTogglePreference("environmentalRiskAlerts")}
              />{" "}
              Member 1 Environmental Risk Alerts
            </label>
            <span style={{ color: "var(--text-muted)" }}>
              Cooldown: {preferences.cooldownMinutes} min
            </span>
          </div>
        </div>
      ) : null}

      <div className="card">
        <h2 style={{ margin: "0 0 12px", fontSize: "1.02rem" }}>Alert History</h2>
        {loading ? (
          <p style={{ color: "var(--text-secondary)" }}>Loading notifications...</p>
        ) : alerts.length === 0 ? (
          <EmptyState
            title="No alerts recorded"
            description="Device offline events, sensor faults, and Member 1 risk alerts appear here."
          />
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {alerts.map((alert) => (
              <div
                key={alert.id}
                style={{
                  border: "1px solid var(--border-color)",
                  borderRadius: "var(--radius-md)",
                  padding: 12,
                  background: alert.isRead ? "transparent" : "var(--bg-subtle)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 12,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <AlertTriangle size={15} />
                    <strong>{alert.title}</strong>
                    <StatusBadge variant={alertVariant(alert.severity)}>{alert.severity}</StatusBadge>
                    {alert.isResolved ? <StatusBadge variant="success">Resolved</StatusBadge> : null}
                    {alert.isAcknowledged ? <StatusBadge variant="neutral">Acknowledged</StatusBadge> : null}
                  </div>
                  <p style={{ margin: "6px 0 4px", fontSize: "0.86rem", color: "var(--text-secondary)" }}>
                    {alert.message}
                  </p>
                  <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                    {new Date(alert.createdAt).toLocaleString()} · {alert.alertType}
                  </div>
                </div>

                <div style={{ display: "flex", gap: 8 }}>
                  {!alert.isRead ? (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => void handleMarkRead(alert.id)}
                    >
                      <Check size={14} />
                      <span>{t("actions.markRead")}</span>
                    </button>
                  ) : null}
                  {!alert.isAcknowledged ? (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => void handleAcknowledge(alert.id)}
                    >
                      <CheckCheck size={14} />
                      <span>{t("actions.acknowledge")}</span>
                    </button>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
