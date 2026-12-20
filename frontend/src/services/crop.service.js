import { apiRequest } from "./api.js";

function toQueryString(params = {}) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export const cropService = {
  async listVarieties() {
    const res = await apiRequest("/crops/varieties", { method: "GET" });
    return res.data.varieties || [];
  },

  async list(params = {}) {
    return apiRequest(`/crops${toQueryString(params)}`, { method: "GET" });
  },

  async create(payload) {
    const res = await apiRequest("/crops", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data.crop;
  },

  async update(id, payload) {
    const res = await apiRequest(`/crops/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return res.data.crop;
  },

  async remove(id) {
    await apiRequest(`/crops/${id}`, { method: "DELETE" });
  },
};
