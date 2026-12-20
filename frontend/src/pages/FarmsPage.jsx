import { useEffect, useState } from "react";
import { MapPin, Pencil, Plus, Trash2, X } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { farmService } from "../services/farm.service.js";

const INITIAL_FORM = {
  name: "",
  locationName: "",
  areaHectares: "",
  soilType: "",
  irrigationType: "",
  latitude: "",
  longitude: "",
  notes: "",
};

export function FarmsPage() {
  const [farms, setFarms] = useState([]);
  const [meta, setMeta] = useState({ page: 1, limit: 9, total: 0, totalPages: 0 });
  const [page, setPage] = useState(1);
  const [reloadKey, setReloadKey] = useState(0);
  const [search, setSearch] = useState("");
  const [soilFilter, setSoilFilter] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;

    async function fetchFarms() {
      setLoading(true);
      setError("");
      try {
        const res = await farmService.list({
          page,
          limit: 9,
          search: search.trim() || undefined,
          soilType: soilFilter.trim() || undefined,
        });
        if (!active) return;
        setFarms(res.data || []);
        setMeta(res.meta || { page: 1, limit: 9, total: 0, totalPages: 0 });
      } catch (err) {
        if (!active) return;
        setError(err?.message || "Failed to load farms.");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    fetchFarms();

    return () => {
      active = false;
    };
  }, [page, search, soilFilter, reloadKey]);

  function openCreateForm() {
    setEditingId(null);
    setForm(INITIAL_FORM);
    setShowForm(true);
    setError("");
    setSuccessMsg("");
  }

  function openEditForm(farm) {
    setEditingId(farm.id);
    setForm({
      name: farm.name || "",
      locationName: farm.locationName || "",
      areaHectares: farm.areaHectares !== null && farm.areaHectares !== undefined ? String(farm.areaHectares) : "",
      soilType: farm.soilType || "",
      irrigationType: farm.irrigationType || "",
      latitude: farm.latitude !== null && farm.latitude !== undefined ? String(farm.latitude) : "",
      longitude: farm.longitude !== null && farm.longitude !== undefined ? String(farm.longitude) : "",
      notes: farm.notes || "",
    });
    setShowForm(true);
    setError("");
    setSuccessMsg("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccessMsg("");
    setSubmitting(true);

    try {
      const payload = {
        name: form.name.trim(),
        locationName: form.locationName.trim() ? form.locationName.trim() : null,
        areaHectares: form.areaHectares === "" ? null : Number(form.areaHectares),
        soilType: form.soilType.trim() ? form.soilType.trim() : null,
        irrigationType: form.irrigationType.trim() ? form.irrigationType.trim() : null,
        latitude: form.latitude === "" ? null : Number(form.latitude),
        longitude: form.longitude === "" ? null : Number(form.longitude),
        notes: form.notes.trim() ? form.notes.trim() : null,
      };

      if (editingId) {
        await farmService.update(editingId, payload);
        setSuccessMsg("Farm updated successfully.");
      } else {
        await farmService.create(payload);
        setSuccessMsg("Farm created successfully.");
      }

      setShowForm(false);
      setEditingId(null);
      setForm(INITIAL_FORM);
      setReloadKey((k) => k + 1);
    } catch (err) {
      const firstDetail = err?.details?.[0]?.message;
      setError(firstDetail || err?.message || "Failed to save farm.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(farm) {
    setError("");
    setSuccessMsg("");
    try {
      await farmService.remove(farm.id);
      setSuccessMsg(`Deleted farm "${farm.name}".`);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setError(err?.message || "Failed to delete farm.");
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Farms</h1>
          <p className="page-subtitle">Manage your farm plots, soil types, and irrigation setups.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreateForm}>
          <Plus size={16} />
          <span>Add Farm</span>
        </button>
      </div>

      {error ? <div className="alert alert-error">{error}</div> : null}
      {successMsg ? <div className="alert alert-success">{successMsg}</div> : null}

      {showForm ? (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="page-header" style={{ marginBottom: 12 }}>
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
              {editingId ? "Edit Farm" : "Create New Farm"}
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
              <div className="form-group">
                <label className="form-label" htmlFor="farm-name">
                  Farm Name *
                </label>
                <input
                  id="farm-name"
                  className="form-input"
                  value={form.name}
                  onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                  placeholder="North Valley Plot"
                  minLength={2}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="farm-loc">
                  Location Name
                </label>
                <input
                  id="farm-loc"
                  className="form-input"
                  value={form.locationName}
                  onChange={(e) => setForm((f) => ({ ...f, locationName: e.target.value }))}
                  placeholder="Pune North"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="farm-area">
                  Area (Hectares)
                </label>
                <input
                  id="farm-area"
                  type="number"
                  step="0.01"
                  min="0.01"
                  className="form-input"
                  value={form.areaHectares}
                  onChange={(e) => setForm((f) => ({ ...f, areaHectares: e.target.value }))}
                  placeholder="4.5"
                />
              </div>
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="farm-soil">
                  Soil Type
                </label>
                <input
                  id="farm-soil"
                  className="form-input"
                  value={form.soilType}
                  onChange={(e) => setForm((f) => ({ ...f, soilType: e.target.value }))}
                  placeholder="Loamy, Clay, Sandy"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="farm-irr">
                  Irrigation Type
                </label>
                <input
                  id="farm-irr"
                  className="form-input"
                  value={form.irrigationType}
                  onChange={(e) => setForm((f) => ({ ...f, irrigationType: e.target.value }))}
                  placeholder="Drip, Sprinkler, Rainfed"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="farm-lat">
                  Latitude (pair with Longitude)
                </label>
                <input
                  id="farm-lat"
                  type="number"
                  step="any"
                  min="-90"
                  max="90"
                  className="form-input"
                  value={form.latitude}
                  onChange={(e) => setForm((f) => ({ ...f, latitude: e.target.value }))}
                  placeholder="18.5204"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="farm-lon">
                  Longitude
                </label>
                <input
                  id="farm-lon"
                  type="number"
                  step="any"
                  min="-180"
                  max="180"
                  className="form-input"
                  value={form.longitude}
                  onChange={(e) => setForm((f) => ({ ...f, longitude: e.target.value }))}
                  placeholder="73.8567"
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="farm-notes">
                Notes
              </label>
              <textarea
                id="farm-notes"
                rows={2}
                className="form-textarea"
                value={form.notes}
                onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
                placeholder="Optional field notes..."
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : editingId ? "Save Changes" : "Create Farm"}
            </button>
          </form>
        </div>
      ) : null}

      <div className="toolbar">
        <input
          className="form-input"
          placeholder="Search farm name or location..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
        <input
          className="form-input"
          placeholder="Filter by soil type (e.g. Loamy)"
          value={soilFilter}
          onChange={(e) => {
            setSoilFilter(e.target.value);
            setPage(1);
          }}
        />
      </div>

      {loading ? (
        <div className="card">Loading farms...</div>
      ) : farms.length === 0 ? (
        <EmptyState
          icon={<MapPin size={36} color="var(--brand-primary)" />}
          title="No farms found"
          description="Create your first farm plot to start tracking crops and leaf health."
          action={
            <button type="button" className="btn btn-primary" onClick={openCreateForm}>
              <Plus size={16} />
              <span>Add Farm</span>
            </button>
          }
        />
      ) : (
        <>
          <div className="card-list">
            {farms.map((farm) => (
              <div key={farm.id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                  <h2 style={{ margin: 0, fontSize: "1.1rem" }}>{farm.name}</h2>
                  {farm.areaHectares ? (
                    <StatusBadge variant="info">{farm.areaHectares} ha</StatusBadge>
                  ) : null}
                </div>
                <div className="meta-row">
                  <span>Location: {farm.locationName || "—"}</span>
                  <span>Soil: {farm.soilType || "—"}</span>
                  <span>Irrigation: {farm.irrigationType || "—"}</span>
                </div>
                {farm.notes ? (
                  <p style={{ margin: "10px 0 0", fontSize: "0.88rem", color: "var(--text-secondary)" }}>
                    {farm.notes}
                  </p>
                ) : null}
                <div className="card-actions">
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => openEditForm(farm)}
                  >
                    <Pencil size={14} />
                    <span>Edit</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => handleDelete(farm)}
                  >
                    <Trash2 size={14} />
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            ))}
          </div>

          {meta.totalPages > 1 ? (
            <div className="pagination-bar">
              <span>
                Page {meta.page} of {meta.totalPages} ({meta.total} farms)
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
