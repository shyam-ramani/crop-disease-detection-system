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

export const farmService = {
  async list(params = {}) {
    return apiRequest(`/farms${toQueryString(params)}`, { method: "GET" });
  },

  async create(payload) {
    const res = await apiRequest("/farms", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data.farm;
  },

  async update(id, payload) {
    const res = await apiRequest(`/farms/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return res.data.farm;
  },

  async remove(id) {
    await apiRequest(`/farms/${id}`, { method: "DELETE" });
  },
};
