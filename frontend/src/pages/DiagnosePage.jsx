import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { ApiError } from "../services/api.js";
import { cropService } from "../services/crop.service.js";
import { farmService } from "../services/farm.service.js";
import { predictionService } from "../services/prediction.service.js";
import { uploadService } from "../services/upload.service.js";

const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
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

function formatPredictionError(err) {
  if (!(err instanceof ApiError)) {
    return "Failed to run crop diagnosis. Please try again.";
  }

  switch (err.status) {
    case 413:
      return "Image is too large. Please upload a smaller image (5 MB or less).";
    case 415:
      return "Unsupported image format. Please upload a JPEG, PNG, or WebP image.";
    case 503:
      return err.message || "AI inference service is currently unavailable. Please try again later.";
    case 504:
      return err.message || "AI inference request timed out. Please try again.";
    case 400:
      return err.message || "Invalid request. Ensure you selected a supported crop (cotton or groundnut) and a valid leaf image.";
    case 422:
      return err.message || "Image was rejected by the AI reliability gate. Please upload a clear leaf photo of the selected crop.";
    default:
      return err.message || "Failed to run crop diagnosis. Please try again.";
  }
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

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function DiagnosePage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [loadingContext, setLoadingContext] = useState(true);

  const [farmId, setFarmId] = useState("");
  const [cropId, setCropId] = useState("");
  const [cropName, setCropName] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const [stepStatus, setStepStatus] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [prediction, setPrediction] = useState(null);

  useEffect(() => {
    let active = true;

    async function loadOptions() {
      setLoadingContext(true);
      try {
        const [farmsRes, cropsRes] = await Promise.all([
          farmService.list({ limit: 100 }),
          cropService.list({ limit: 100 }),
        ]);

        if (!active) return;
        setFarms(farmsRes.data || []);
        setCrops(cropsRes.data || []);
      } catch (err) {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Could not load farms and crops.",
        );
      } finally {
        if (active) {
          setLoadingContext(false);
        }
      }
    }

    loadOptions();

    return () => {
      active = false;
    };
  }, []);

  const previewUrl = useMemo(() => {
    if (!selectedFile) return "";
    return URL.createObjectURL(selectedFile);
  }, [selectedFile]);

  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const filteredCrops = useMemo(() => {
    if (!farmId) return crops;
    return crops.filter((crop) => crop.farmId === farmId);
  }, [crops, farmId]);

  const handleFarmChange = (nextFarmId) => {
    setFarmId(nextFarmId);
    if (cropId) {
      const matchesFarm = crops.some(
        (crop) =>
          crop.id === cropId && (!nextFarmId || crop.farmId === nextFarmId),
      );
      if (!matchesFarm) {
        setCropId("");
      }
    }
  };

  const handleCropChange = (nextCropId) => {
    setCropId(nextCropId);
    const matched = crops.find((crop) => crop.id === nextCropId);
    if (matched) {
      if (!farmId && matched.farmId) {
        setFarmId(matched.farmId);
      }
      if (!cropName.trim()) {
        const rawCrop = (matched.cropName || matched.name || "").trim().toLowerCase();
        if (rawCrop === "cotton" || rawCrop === "groundnut") {
          setCropName(rawCrop);
        }
      }
    }
  };

  const acceptFile = (file) => {
    if (!file) return;
    setError("");
    setPrediction(null);

    if (!ALLOWED_TYPES.has(file.type)) {
      setError("Please select a JPEG, PNG, or WebP crop leaf image.");
      return;
    }

    if (file.size > MAX_UPLOAD_BYTES) {
      setError("Image size must be 5 MB or less.");
      return;
    }

    setSelectedFile(file);
  };

  const handleFileInput = (event) => {
    const file = event.target.files?.[0];
    acceptFile(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    const file = event.dataTransfer.files?.[0];
    acceptFile(file);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!selectedFile) {
      setError("Please select a leaf image to diagnose.");
      return;
    }

    setError("");
    setSubmitting(true);
    setPrediction(null);

    try {
      setStepStatus("Uploading crop image...");
      const uploadedImage = await uploadService.uploadImage({
        file: selectedFile,
        farmId: farmId || undefined,
        cropId: cropId || undefined,
      });

      setStepStatus("Running AI disease diagnosis...");
      const result = await predictionService.create({
        imageId: uploadedImage.id,
        farmId: farmId || undefined,
        cropId: cropId || undefined,
        cropName: cropName.trim() || undefined,
      });

      setPrediction(result);
      setStepStatus("");
    } catch (err) {
      setStepStatus("");
      setError(formatPredictionError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setPrediction(null);
    setError("");
    setStepStatus("");
  };

  const confidencePercent = prediction
    ? Math.round((prediction.confidence ?? 0) * 100)
    : 0;
  const rawResponse = prediction?.rawResponse || {};
  const isLowConfidence = Boolean(rawResponse.low_confidence);
  const topPredictions = Array.isArray(rawResponse.top_3) ? rawResponse.top_3 : [];

  return (
    <section>
      <div className="page-header">
        <div>
          <h2 className="page-title">Diagnose Crop Health</h2>
          <p className="page-subtitle">
            Upload a cotton or groundnut leaf photo to run real AI disease
            classification via the FastAPI inference service.
          </p>
        </div>
        <Link to="/history" className="btn btn-secondary">
          View History
        </Link>
      </div>

      {error ? (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      ) : null}

      <div className="two-col">
        <div className="card">
          <h3 style={{ marginTop: 0, marginBottom: 14 }}>1. Upload Leaf Photo</h3>
          <form onSubmit={handleSubmit} className="form-grid">
            <label
              className="upload-dropzone"
              style={{
                borderColor: isDragging ? "var(--color-primary)" : undefined,
                background: isDragging ? "#eef6f0" : undefined,
              }}
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
            >
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handleFileInput}
                style={{ display: "none" }}
                disabled={submitting}
              />
              {previewUrl ? (
                <div>
                  <img
                    src={previewUrl}
                    alt="Selected crop preview"
                    className="preview-img"
                  />
                  <p style={{ margin: "8px 0 0", fontSize: "0.9rem" }}>
                    <strong>{selectedFile?.name}</strong> (
                    {formatBytes(selectedFile?.size)})
                  </p>
                  <p
                    className="page-subtitle"
                    style={{ margin: "4px 0 0", fontSize: "0.82rem" }}
                  >
                    Click or drop another image to replace
                  </p>
                </div>
              ) : (
                <div>
                  <p style={{ margin: 0, fontWeight: 600 }}>
                    Click to choose an image or drag and drop here
                  </p>
                  <p
                    className="page-subtitle"
                    style={{ margin: "6px 0 0", fontSize: "0.85rem" }}
                  >
                    Supports JPEG, PNG, or WebP up to 5 MB
                  </p>
                </div>
              )}
            </label>

            <div className="form-group">
              <label className="form-label" htmlFor="diagnose-farm">
                Farm (Optional)
              </label>
              <select
                id="diagnose-farm"
                className="form-select"
                value={farmId}
                onChange={(e) => handleFarmChange(e.target.value)}
                disabled={loadingContext || submitting}
              >
                <option value="">-- No specific farm --</option>
                {farms.map((farm) => (
                  <option key={farm.id} value={farm.id}>
                    {farm.name}
                    {farm.locationName ? ` (${farm.locationName})` : ""}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="diagnose-crop">
                Crop Record (Optional)
              </label>
              <select
                id="diagnose-crop"
                className="form-select"
                value={cropId}
                onChange={(e) => handleCropChange(e.target.value)}
                disabled={loadingContext || submitting}
              >
                <option value="">-- No specific crop --</option>
                {filteredCrops.map((crop) => (
                  <option key={crop.id} value={crop.id}>
                    {crop.cropName || crop.name} ({crop.status})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="diagnose-crop-name">
                Crop Type (Supported: Cotton, Groundnut)
              </label>
              <select
                id="diagnose-crop-name"
                className="form-select"
                value={cropName}
                onChange={(e) => setCropName(e.target.value)}
                disabled={submitting}
              >
                <option value="">-- Select crop type --</option>
                <option value="cotton">Cotton (EfficientNet-B0)</option>
                <option value="groundnut">Groundnut (EfficientNet-B0)</option>
              </select>
            </div>

            {stepStatus ? (
              <div className="alert alert-success" role="status">
                {stepStatus}
              </div>
            ) : null}

            <div className="card-actions">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting || !selectedFile}
              >
                {submitting ? "Analyzing..." : "Run Diagnosis"}
              </button>
              {selectedFile || prediction ? (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleReset}
                  disabled={submitting}
                >
                  Clear
                </button>
              ) : null}
            </div>
          </form>
        </div>

        <div>
          {prediction ? (
            <div className="card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 12,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <span className="kpi-label">Diagnosis Result</span>
                  <h3 style={{ margin: "4px 0 6px" }}>
                    {prediction.predictedDisease}
                  </h3>
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <StatusBadge
                    variant={prediction.isHealthy ? "success" : "danger"}
                  >
                    {prediction.isHealthy ? "Healthy" : "Disease Detected"}
                  </StatusBadge>
                  <StatusBadge variant={getSeverityVariant(prediction.severity)}>
                    Severity: {prediction.severity ?? "Unavailable"}
                  </StatusBadge>
                </div>
              </div>

              <div style={{ marginTop: 14 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontSize: "0.88rem",
                    fontWeight: 600,
                  }}
                >
                  <span>Calibrated Model Confidence</span>
                  <span>{confidencePercent}%</span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${confidencePercent}%` }}
                  />
                </div>
              </div>

              {isLowConfidence ? (
                <div
                  className="alert alert-error"
                  role="alert"
                  style={{ marginTop: 14 }}
                >
                  <strong>Low Confidence Warning:</strong> The model is not
                  strongly confident about this prediction. Please retake a
                  clear, well-lit close-up leaf photo and consult an agronomist.
                </div>
              ) : null}

              {topPredictions.length > 0 ? (
                <div style={{ marginTop: 16 }}>
                  <h4 style={{ margin: "0 0 8px" }}>Top-3 Predictions</h4>
                  <div className="card-list">
                    {topPredictions.map((entry, idx) => {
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

              <div className="meta-row" style={{ marginTop: 14 }}>
                <span>
                  Source: <strong>{prediction.inferenceSource}</strong>
                </span>
                <span>
                  Model: <strong>{prediction.modelName}</strong> v
                  {prediction.modelVersion}
                </span>
                {prediction.processingTimeMs != null ? (
                  <span>Latency: {prediction.processingTimeMs} ms</span>
                ) : null}
              </div>

              <p
                className="page-subtitle"
                style={{ margin: "12px 0 0", fontSize: "0.82rem" }}
              >
                {AI_DISCLAIMER}
              </p>

              <h4 style={{ margin: "18px 0 10px" }}>
                Agricultural Recommendations (
                {prediction.recommendations?.length || 0})
              </h4>

              {prediction.recommendations &&
              prediction.recommendations.length > 0 ? (
                <div className="card-list">
                  {prediction.recommendations.map((rec) => (
                    <div key={rec.id} className="rec-item">
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: 8,
                          flexWrap: "wrap",
                        }}
                      >
                        <strong>{rec.title}</strong>
                        <StatusBadge
                          variant={rec.isVerified ? "success" : "info"}
                        >
                          {rec.category}
                        </StatusBadge>
                      </div>
                      <p style={{ margin: "6px 0 4px", fontSize: "0.9rem" }}>
                        {rec.description}
                      </p>
                      {rec.source ? (
                        <small style={{ color: "var(--color-muted)" }}>
                          Source: {rec.source}
                        </small>
                      ) : null}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="page-subtitle" style={{ margin: 0 }}>
                  No additional recommendations were attached to this prediction.
                </p>
              )}
            </div>
          ) : (
            <EmptyState
              title="Ready for diagnosis"
              description="Select a crop leaf image on the left and click Run Diagnosis to see disease classification, confidence, severity, and actionable recommendations."
            />
          )}
        </div>
      </div>
    </section>
  );
}
