import { useEffect, useMemo, useState } from "react";
import { Pencil, Plus, Sprout, Trash2, X } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { cropService } from "../services/crop.service.js";
import { farmService } from "../services/farm.service.js";

const INITIAL_FORM = {
  farmId: "",
  varietyId: "",
  cropName: "",
  varietyName: "",
  status: "ACTIVE",
  plantedAt: "",
  expectedHarvestAt: "",
  actualHarvestAt: "",
  areaHectares: "",
  notes: "",
};

function statusBadgeVariant(status) {
  if (status === "ACTIVE") return "success";
  if (status === "PLANNED") return "info";
  if (status === "FAILED") return "danger";
  return "neutral";
}

function toDateInputValue(iso) {
  if (!iso) return "";
  return String(iso).slice(0, 10);
}

export function CropsPage() {
  const [crops, setCrops] = useState([]);
  const [farms, setFarms] = useState([]);
  const [varieties, setVarieties] = useState([]);
  const [meta, setMeta] = useState({ page: 1, limit: 10, total: 0, totalPages: 0 });

  const [page, setPage] = useState(1);
  const [reloadKey, setReloadKey] = useState(0);
  const [farmFilter, setFarmFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);

  const farmMap = useMemo(() => {
    const map = new Map();
    farms.forEach((f) => map.set(f.id, f.name));
    return map;
  }, [farms]);

  useEffect(() => {
    Promise.all([farmService.list({ limit: 100 }), cropService.listVarieties()])
      .then(([farmsRes, varietiesList]) => {
        setFarms(farmsRes.data || []);
        setVarieties(varietiesList || []);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;

    async function fetchCrops() {
      setLoading(true);
      setError("");
      try {
        const res = await cropService.list({
          page,
          limit: 10,
          farmId: farmFilter || undefined,
          status: statusFilter || undefined,
          search: search.trim() || undefined,
        });
        if (!active) return;
        setCrops(res.data || []);
        setMeta(res.meta || { page: 1, limit: 10, total: 0, totalPages: 0 });
      } catch (err) {
        if (!active) return;
        setError(err?.message || "Failed to load crops.");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    fetchCrops();

    return () => {
      active = false;
    };
  }, [page, farmFilter, statusFilter, search, reloadKey]);

  function openCreateForm() {
    setEditingId(null);
    setForm({
      ...INITIAL_FORM,
      farmId: farmFilter || farms[0]?.id || "",
    });
    setShowForm(true);
    setError("");
    setSuccessMsg("");
  }

  function openEditForm(crop) {
    setEditingId(crop.id);
    setForm({
      farmId: crop.farmId,
      varietyId: crop.varietyId || "",
      cropName: crop.cropName || "",
      varietyName: crop.varietyName || "",
      status: crop.status || "ACTIVE",
      plantedAt: toDateInputValue(crop.plantedAt),
      expectedHarvestAt: toDateInputValue(crop.expectedHarvestAt),
      actualHarvestAt: toDateInputValue(crop.actualHarvestAt),
      areaHectares:
        crop.areaHectares !== null && crop.areaHectares !== undefined
          ? String(crop.areaHectares)
          : "",
      notes: crop.notes || "",
    });
    setShowForm(true);
    setError("");
    setSuccessMsg("");
  }

  function handleVarietySelect(varietyId) {
    const chosen = varieties.find((v) => v.id === varietyId);
    setForm((f) => ({
      ...f,
      varietyId,
      cropName: f.cropName || chosen?.name || "",
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccessMsg("");
    setSubmitting(true);

    try {
      const commonFields = {
        varietyId: form.varietyId ? form.varietyId : null,
        cropName: form.cropName.trim(),
        varietyName: form.varietyName.trim() ? form.varietyName.trim() : null,
        status: form.status,
        plantedAt: form.plantedAt ? form.plantedAt : null,
        expectedHarvestAt: form.expectedHarvestAt ? form.expectedHarvestAt : null,
        areaHectares: form.areaHectares === "" ? null : Number(form.areaHectares),
        notes: form.notes.trim() ? form.notes.trim() : null,
      };

      if (editingId) {
        await cropService.update(editingId, {
          ...commonFields,
          actualHarvestAt: form.actualHarvestAt ? form.actualHarvestAt : null,
        });
        setSuccessMsg("Crop updated successfully.");
      } else {
        await cropService.create({
          farmId: form.farmId,
          ...commonFields,
        });
        setSuccessMsg("Crop created successfully.");
      }

      setShowForm(false);
      setEditingId(null);
      setReloadKey((k) => k + 1);
    } catch (err) {
      const detailMsg = err?.details?.[0]?.message;
      setError(detailMsg || err?.message || "Failed to save crop.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(crop) {
    setError("");
    setSuccessMsg("");
    try {
      await cropService.remove(crop.id);
      setSuccessMsg(`Deleted crop "${crop.cropName}".`);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setError(err?.message || "Failed to delete crop.");
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Crops & Cultivation Cycles</h1>
          <p className="page-subtitle">Monitor active plantings, varieties, and harvests.</p>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={openCreateForm}
          disabled={farms.length === 0}
        >
          <Plus size={16} />
          <span>Add Crop</span>
        </button>
      </div>

      {farms.length === 0 ? (
        <div className="alert alert-error">
          Create a farm plot first on the Farms page before adding crops.
        </div>
      ) : null}

      {error ? <div className="alert alert-error">{error}</div> : null}
      {successMsg ? <div className="alert alert-success">{successMsg}</div> : null}

      {showForm ? (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="page-header" style={{ marginBottom: 12 }}>
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
              {editingId ? "Edit Crop Cycle" : "Create New Crop Cycle"}
            </h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setShowForm(false)}
            >
              <X size={15} />
              <span>Close</span>
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="form-grid">
              {!editingId ? (
                <div className="form-group">
                  <label className="form-label" htmlFor="crop-farm">
                    Farm *
                  </label>
                  <select
                    id="crop-farm"
                    className="form-select"
                    value={form.farmId}
                    onChange={(e) => setForm((f) => ({ ...f, farmId: e.target.value }))}
                    required
                  >
                    <option value="">Select a farm...</option>
                    {farms.map((farm) => (
                      <option key={farm.id} value={farm.id}>
                        {farm.name}
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}

              <div className="form-group">
                <label className="form-label" htmlFor="crop-variety-ref">
                  Catalog Variety (optional)
                </label>
                <select
                  id="crop-variety-ref"
                  className="form-select"
                  value={form.varietyId}
                  onChange={(e) => handleVarietySelect(e.target.value)}
                >
                  <option value="">Custom / Unlinked</option>
                  {varieties.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.name} ({v.category || "Crop"})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="crop-name">
                  Crop Name *
                </label>
                <input
                  id="crop-name"
                  className="form-input"
                  value={form.cropName}
                  onChange={(e) => setForm((f) => ({ ...f, cropName: e.target.value }))}
                  placeholder="Tomato"
                  minLength={2}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="crop-variety-name">
                  Cultivar / Variety Name
                </label>
                <input
                  id="crop-variety-name"
                  className="form-input"
                  value={form.varietyName}
                  onChange={(e) => setForm((f) => ({ ...f, varietyName: e.target.value }))}
                  placeholder="Roma"
                />
              </div>
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="crop-status">
                  Status
                </label>
                <select
                  id="crop-status"
                  className="form-select"
                  value={form.status}
                  onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
                >
                  <option value="PLANNED">PLANNED</option>
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="HARVESTED">HARVESTED</option>
                  <option value="FAILED">FAILED</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="crop-planted">
                  Planted Date
                </label>
                <input
                  id="crop-planted"
                  type="date"
                  className="form-input"
                  value={form.plantedAt}
                  onChange={(e) => setForm((f) => ({ ...f, plantedAt: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="crop-expected">
                  Expected Harvest
                </label>
                <input
                  id="crop-expected"
                  type="date"
                  className="form-input"
                  value={form.expectedHarvestAt}
                  onChange={(e) => setForm((f) => ({ ...f, expectedHarvestAt: e.target.value }))}
                />
              </div>

              {editingId ? (
                <div className="form-group">
                  <label className="form-label" htmlFor="crop-actual">
                    Actual Harvest
                  </label>
                  <input
                    id="crop-actual"
                    type="date"
                    className="form-input"
                    value={form.actualHarvestAt}
                    onChange={(e) => setForm((f) => ({ ...f, actualHarvestAt: e.target.value }))}
                  />
                </div>
              ) : null}

              <div className="form-group">
                <label className="form-label" htmlFor="crop-area">
                  Area (Hectares)
                </label>
                <input
                  id="crop-area"
                  type="number"
                  step="0.01"
                  min="0.01"
                  className="form-input"
                  value={form.areaHectares}
                  onChange={(e) => setForm((f) => ({ ...f, areaHectares: e.target.value }))}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="crop-notes">
                Notes
              </label>
              <textarea
                id="crop-notes"
                rows={2}
                className="form-textarea"
                value={form.notes}
                onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : editingId ? "Save Changes" : "Create Crop"}
            </button>
          </form>
        </div>
      ) : null}

      <div className="toolbar">
        <input
          className="form-input"
          placeholder="Search crop or variety..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
        <select
          className="form-select"
          value={farmFilter}
          onChange={(e) => {
            setFarmFilter(e.target.value);
            setPage(1);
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
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All Statuses</option>
          <option value="PLANNED">PLANNED</option>
          <option value="ACTIVE">ACTIVE</option>
          <option value="HARVESTED">HARVESTED</option>
          <option value="FAILED">FAILED</option>
        </select>
      </div>

      {loading ? (
        <div className="card">Loading crops...</div>
      ) : crops.length === 0 ? (
        <EmptyState
          icon={<Sprout size={36} color="var(--brand-primary)" />}
          title="No crops found"
          description="Register a crop cultivation cycle on one of your farms."
        />
      ) : (
        <>
          <div className="card table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Crop</th>
                  <th>Farm</th>
                  <th>Status</th>
                  <th>Area</th>
                  <th>Planted</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {crops.map((crop) => (
                  <tr key={crop.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{crop.cropName}</div>
                      {crop.varietyName ? (
                        <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                          {crop.varietyName}
                        </div>
                      ) : null}
                    </td>
                    <td>{farmMap.get(crop.farmId) || "Farm"}</td>
                    <td>
                      <StatusBadge variant={statusBadgeVariant(crop.status)}>
                        {crop.status}
                      </StatusBadge>
                    </td>
                    <td>{crop.areaHectares ? `${crop.areaHectares} ha` : "—"}</td>
                    <td>
                      {crop.plantedAt ? new Date(crop.plantedAt).toLocaleDateString() : "—"}
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: 6 }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEditForm(crop)}
                        >
                          <Pencil size={13} />
                          <span>Edit</span>
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(crop)}
                        >
                          <Trash2 size={13} />
                          <span>Delete</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {meta.totalPages > 1 ? (
            <div className="pagination-bar">
              <span>
                Page {meta.page} of {meta.totalPages} ({meta.total} crops)
              </span>
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={page >= meta.totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
