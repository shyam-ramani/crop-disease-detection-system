import { useEffect, useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, Cpu, History, MapPin, Sprout } from "lucide-react";
import { Link } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { useAuth } from "../context/auth-context.js";
import { cropService } from "../services/crop.service.js";
import { farmService } from "../services/farm.service.js";
import { predictionService } from "../services/prediction.service.js";

function severityBadgeVariant(severity) {
  if (severity === "NONE") return "success";
  if (severity === "LOW") return "info";
  if (severity === "MEDIUM") return "warning";
  return "danger";
}

export function DashboardPage() {
  const { user } = useAuth();
  const displayName = user?.profile?.fullName || user?.email || "Farmer";

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [summary, setSummary] = useState({
    totalPredictions: 0,
    healthyCount: 0,
    diseasedCount: 0,
    highSeverityCount: 0,
  });
  const [farmCount, setFarmCount] = useState(0);
  const [activeCropCount, setActiveCropCount] = useState(0);
  const [aiStatus, setAiStatus] = useState(null);
  const [recentPredictions, setRecentPredictions] = useState([]);

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      setLoading(true);
      setError("");
      try {
        const [summaryRes, farmsRes, cropsRes, aiRes, historyRes] = await Promise.all([
          predictionService.getSummary(),
          farmService.list({ limit: 1 }),
          cropService.list({ limit: 1, status: "ACTIVE" }),
          predictionService.getAiStatus(),
          predictionService.list({ limit: 5 }),
        ]);

        if (!active) return;
        setSummary(summaryRes);
        setFarmCount(farmsRes.meta?.total ?? 0);
        setActiveCropCount(cropsRes.meta?.total ?? 0);
        setAiStatus(aiRes);
        setRecentPredictions(historyRes.data ?? []);
      } catch (err) {
        if (active) {
          setError(err?.message || "Unable to load dashboard summary.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDashboard();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome, {displayName}</h1>
          <p className="page-subtitle">
            Monitor your farms, active cultivation cycles, and recent crop disease scans.
          </p>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          {aiStatus ? (
            <StatusBadge variant={aiStatus.health?.available ? "success" : "warning"}>
              <Cpu size={13} />
              <span>
                AI: {aiStatus.configuredProvider.toUpperCase()} (
                {aiStatus.health?.available ? "Ready" : "Unavailable"})
              </span>
            </StatusBadge>
          ) : null}
          <Link to="/diagnose" className="btn btn-primary">
            <Camera size={16} />
            <span>New Leaf Diagnosis</span>
          </Link>
        </div>
      </div>

      {error ? (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      ) : null}

      <div className="grid-cards" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="stat-card-label">
            <MapPin size={14} style={{ verticalAlign: "text-bottom" }} /> Registered Farms
          </div>
          <div className="stat-card-value">{loading ? "..." : farmCount}</div>
          <Link to="/farms" style={{ fontSize: "0.84rem" }}>
            Manage farms →
          </Link>
        </div>

        <div className="card">
          <div className="stat-card-label">
            <Sprout size={14} style={{ verticalAlign: "text-bottom" }} /> Active Crops
          </div>
          <div className="stat-card-value">{loading ? "..." : activeCropCount}</div>
          <Link to="/crops" style={{ fontSize: "0.84rem" }}>
            View crops →
          </Link>
        </div>

        <div className="card">
          <div className="stat-card-label">
            <CheckCircle2 size={14} style={{ verticalAlign: "text-bottom" }} /> Healthy Scans
          </div>
          <div className="stat-card-value">{loading ? "..." : summary.healthyCount}</div>
          <div style={{ fontSize: "0.84rem", color: "var(--text-secondary)" }}>
            Out of {summary.totalPredictions} total scans
          </div>
        </div>

        <div className="card">
          <div className="stat-card-label">
            <AlertTriangle size={14} style={{ verticalAlign: "text-bottom" }} /> High / Critical Alerts
          </div>
          <div className="stat-card-value">{loading ? "..." : summary.highSeverityCount}</div>
          <Link to="/history" style={{ fontSize: "0.84rem" }}>
            Review history →
          </Link>
        </div>
      </div>

      <div className="card">
        <div className="page-header" style={{ marginBottom: 12 }}>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Recent Disease Predictions</h2>
            <p className="page-subtitle">Latest 5 leaf scans from your prediction history.</p>
          </div>
          <Link to="/history" className="btn btn-secondary btn-sm">
            <History size={15} />
            <span>View All</span>
          </Link>
        </div>

        {loading ? (
          <p style={{ color: "var(--text-secondary)" }}>Loading recent predictions...</p>
        ) : recentPredictions.length === 0 ? (
          <div className="empty-state" style={{ padding: "24px 12px" }}>
            <p style={{ margin: "0 0 12px" }}>
              No leaf diagnoses yet. Upload a crop image to get your first AI health report.
            </p>
            <Link to="/diagnose" className="btn btn-primary btn-sm">
              Run First Diagnosis
            </Link>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Diagnosis</th>
                  <th>Status</th>
                  <th>Severity</th>
                  <th>Confidence</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {recentPredictions.map((pred) => (
                  <tr key={pred.id}>
                    <td style={{ fontWeight: 600 }}>{pred.predictedDisease || "Pending"}</td>
                    <td>
                      <StatusBadge variant={pred.isHealthy ? "success" : "warning"}>
                        {pred.isHealthy ? "Healthy" : "Attention Needed"}
                      </StatusBadge>
                    </td>
                    <td>
                      <StatusBadge variant={severityBadgeVariant(pred.severity)}>
                        {pred.severity || "NONE"}
                      </StatusBadge>
                    </td>
                    <td>
                      {typeof pred.confidence === "number"
                        ? `${Math.round(pred.confidence * 100)}%`
                        : "—"}
                    </td>
                    <td>{new Date(pred.createdAt).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
