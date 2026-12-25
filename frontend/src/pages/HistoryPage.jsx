import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AuthImage } from "../components/AuthImage.jsx";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { ApiError } from "../services/api.js";
import { farmService } from "../services/farm.service.js";
import { predictionService } from "../services/prediction.service.js";

const AI_DISCLAIMER =
  "AI-generated result. This prediction is an estimate and should be verified with field observations or expert advice.";

function formatClassLabel(raw) {
  if (!raw || typeof raw !== "string") return "Unknown";
  return raw
    .split(/[_\s-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
}

function getSeverityVariant(severity) {
  switch (severity) {
    case "CRITICAL":
    case "HIGH":
      return "danger";
    case "MEDIUM":
      return "warning";
    case "LOW":
      return "info";
    case "NONE":
      return "success";
    default:
      return "neutral";
  }
}

export function HistoryPage() {
  const [farms, setFarms] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [meta, setMeta] = useState({
    page: 1,
    limit: 10,
    total: 0,
    totalPages: 1,
  });

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [farmFilter, setFarmFilter] = useState("");
  const [healthFilter, setHealthFilter] = useState("");
  const [page, setPage] = useState(1);
  const [reloadKey, setReloadKey] = useState(0);

  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    farmService
      .list({ limit: 100 })
      .then((res) => {
        if (active) setFarms(res.data || []);
      })
      .catch(() => {
        // Non-fatal: history works even if farm lookup fails
      });
    return () => {
      active = false;
    };
  }, []);

  const farmNameById = useMemo(() => {
    const map = new Map();
    farms.forEach((farm) => map.set(farm.id, farm.name));
    return map;
  }, [farms]);

  useEffect(() => {
    let active = true;

    async function fetchPredictions() {
      setLoading(true);
      setError("");
      try {
        const res = await predictionService.list({
          page,
          limit: 10,
          farmId: farmFilter || undefined,
          isHealthy: healthFilter || undefined,
          search: search || undefined,
        });

        if (!active) return;
        const items = res.data || [];
        setPredictions(items);
        setMeta(
          res.meta || {
            page,
            limit: 10,
            total: items.length,
            totalPages: 1,
          },
        );

        setSelectedId((prev) => {
          if (prev && items.some((item) => item.id === prev)) {
            return prev;
          }
          return items[0]?.id || "";
        });
      } catch (err) {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Failed to load prediction history.",
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    fetchPredictions();

    return () => {
      active = false;
    };
  }, [page, farmFilter, healthFilter, search, reloadKey]);

  const selectedPrediction = useMemo(
    () => predictions.find((item) => item.id === selectedId) || null,
    [predictions, selectedId],
  );

  const handleSearchSubmit = (event) => {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput.trim());
  };

  const handleDelete = async (id) => {
    setDeletingId(id);
    setError("");
    try {
      await predictionService.remove(id);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to delete prediction.",
      );
    } finally {
      setDeletingId("");
    }
  };

  const confidencePercent = selectedPrediction
    ? Math.round((selectedPrediction.confidence ?? 0) * 100)
    : 0;

  return (
    <section>
      <div className="page-header">
        <div>
          <h2 className="page-title">Prediction History</h2>
          <p className="page-subtitle">
            Browse past AI leaf diagnoses, inspect uploaded images, and review
            recommendations.
          </p>
        </div>
        <Link to="/diagnose" className="btn btn-primary">
          New Diagnosis
        </Link>
      </div>

      {error ? (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      ) : null}

      <div className="card" style={{ marginBottom: 16 }}>
        <form className="toolbar" onSubmit={handleSearchSubmit}>
          <input
            type="search"
            className="form-input"
            style={{ maxWidth: 260 }}
            placeholder="Search disease..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
          <select
            className="form-select"
            style={{ maxWidth: 220 }}
            value={farmFilter}
            onChange={(e) => {
              setPage(1);
              setFarmFilter(e.target.value);
            }}
          >
            <option value="">All Farms</option>
            {farms.map((farm) => (
              <option key={farm.id} value={farm.id}>
                {farm.name}
              </option>
            ))}
          </select>
          <select
            className="form-select"
            style={{ maxWidth: 180 }}
            value={healthFilter}
            onChange={(e) => {
              setPage(1);
              setHealthFilter(e.target.value);
            }}
          >
            <option value="">All Health States</option>
            <option value="true">Healthy Only</option>
            <option value="false">Diseased Only</option>
          </select>
          <button type="submit" className="btn btn-secondary">
            Apply
          </button>
          {(search || farmFilter || healthFilter) && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setSearchInput("");
                setSearch("");
                setFarmFilter("");
                setHealthFilter("");
                setPage(1);
              }}
            >
              Reset
            </button>
          )}
        </form>
      </div>

      {loading ? (
        <div className="card">Loading prediction history...</div>
      ) : predictions.length === 0 ? (
        <EmptyState
          title="No predictions found"
          description="Run your first crop leaf diagnosis or adjust your search filters to see results."
          action={
            <Link to="/diagnose" className="btn btn-primary">
              Run Diagnosis
            </Link>
          }
        />
      ) : (
        <div className="two-col">
          <div className="card">
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Disease</th>
                    <th>Status</th>
                    <th>Confidence</th>
                    <th>Date</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {predictions.map((item) => {
                    const isSelected = item.id === selectedId;
                    return (
                      <tr
                        key={item.id}
                        style={{
                          background: isSelected ? "#eef6f0" : undefined,
                          cursor: "pointer",
                        }}
                        onClick={() => setSelectedId(item.id)}
                      >
                        <td>
                          <strong>{item.predictedDisease}</strong>
                          {item.farmId && farmNameById.has(item.farmId) ? (
                            <div
                              style={{
                                fontSize: "0.78rem",
                                color: "var(--color-muted)",
                              }}
                            >
                              {farmNameById.get(item.farmId)}
                            </div>
                          ) : null}
                        </td>
                        <td>
                          <StatusBadge
                            variant={item.isHealthy ? "success" : "danger"}
                          >
                            {item.isHealthy ? "Healthy" : (item.severity ?? "Unavailable")}
                          </StatusBadge>
                        </td>
                        <td>{Math.round((item.confidence ?? 0) * 100)}%</td>
                        <td>
                          {new Date(
                            item.predictedAt || item.createdAt,
                          ).toLocaleDateString()}
                        </td>
                        <td
                          onClick={(e) => e.stopPropagation()}
                          style={{ textAlign: "right" }}
                        >
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            disabled={deletingId === item.id}
                            onClick={() => handleDelete(item.id)}
                          >
                            {deletingId === item.id ? "..." : "Delete"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="pagination-bar" style={{ marginTop: 14 }}>
              <span className="page-subtitle" style={{ fontSize: "0.85rem" }}>
                Page {meta.page} of {meta.totalPages} ({meta.total} total)
              </span>
              <div className="card-actions">
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={meta.page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={meta.page >= meta.totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </div>

          {selectedPrediction ? (
            <div className="card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 10,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <span className="kpi-label">Selected Prediction</span>
                  <h3 style={{ margin: "4px 0" }}>
                    {selectedPrediction.predictedDisease}
                  </h3>
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <StatusBadge
                    variant={
                      selectedPrediction.isHealthy ? "success" : "danger"
                    }
                  >
                    {selectedPrediction.isHealthy ? "Healthy" : "Diseased"}
                  </StatusBadge>
                  <StatusBadge
                    variant={getSeverityVariant(selectedPrediction.severity)}
                  >
                    {selectedPrediction.severity ?? "Unavailable"}
                  </StatusBadge>
                </div>
              </div>

              {selectedPrediction.images?.[0]?.id ? (
                <div style={{ marginTop: 12 }}>
                  <AuthImage
                    imageId={selectedPrediction.images[0].id}
                    alt={selectedPrediction.predictedDisease}
                    className="preview-img"
                  />
                </div>
              ) : null}

              <div style={{ marginTop: 14 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontSize: "0.88rem",
                    fontWeight: 600,
                  }}
                >
                  <span>Calibrated Confidence</span>
                  <span>{confidencePercent}%</span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${confidencePercent}%` }}
                  />
                </div>
              </div>

              {selectedPrediction.rawResponse?.low_confidence ? (
                <div
                  className="alert alert-error"
                  role="alert"
                  style={{ marginTop: 12 }}
                >
                  <strong>Low Confidence Warning:</strong> Verify this result
                  with field observations or an agronomist.
                </div>
              ) : null}

              {Array.isArray(selectedPrediction.rawResponse?.top_3) &&
              selectedPrediction.rawResponse.top_3.length > 0 ? (
                <div style={{ marginTop: 14 }}>
                  <h4 style={{ margin: "0 0 8px" }}>Top-3 Predictions</h4>
                  <div className="card-list">
                    {selectedPrediction.rawResponse.top_3.map((entry, idx) => {
                      const pct = Math.round((entry.confidence ?? 0) * 1000) / 10;
                      return (
                        <div key={`${entry.class}-${idx}`} className="rec-item">
                          <div
                            style={{
                              display: "flex",
                              justifyContent: "space-between",
                              fontSize: "0.88rem",
                              marginBottom: 4,
                            }}
                          >
                            <strong>
                              {idx + 1}. {formatClassLabel(entry.class)}
                            </strong>
                            <span>{pct}%</span>
                          </div>
                          <div className="progress-track">
                            <div
                              className="progress-fill"
                              style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}

              <div className="meta-row" style={{ marginTop: 12 }}>
                <span>
                  Date:{" "}
                  {new Date(
                    selectedPrediction.predictedAt ||
                      selectedPrediction.createdAt,
                  ).toLocaleString()}
                </span>
                <span>Source: {selectedPrediction.inferenceSource}</span>
                <span>
                  Model: {selectedPrediction.modelName} v
                  {selectedPrediction.modelVersion}
                </span>
                {selectedPrediction.processingTimeMs != null ? (
                  <span>Latency: {selectedPrediction.processingTimeMs} ms</span>
                ) : null}
              </div>

              <p
                className="page-subtitle"
                style={{ margin: "10px 0 0", fontSize: "0.82rem" }}
              >
                {AI_DISCLAIMER}
              </p>

              <h4 style={{ margin: "16px 0 10px" }}>Recommendations</h4>
              {selectedPrediction.recommendations &&
              selectedPrediction.recommendations.length > 0 ? (
                <div className="card-list">
                  {selectedPrediction.recommendations.map((rec) => (
                    <div key={rec.id} className="rec-item">
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: 8,
                        }}
                      >
                        <strong>{rec.title}</strong>
                        <StatusBadge
                          variant={rec.isVerified ? "success" : "info"}
                        >
                          {rec.category}
                        </StatusBadge>
                      </div>
                      <p style={{ margin: "6px 0 0", fontSize: "0.9rem" }}>
                        {rec.description}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="page-subtitle" style={{ margin: 0 }}>
                  No recommendations recorded for this diagnosis.
                </p>
              )}
            </div>
          ) : null}
        </div>
      )}
    </section>
  );
}
