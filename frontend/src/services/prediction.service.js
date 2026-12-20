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

export const predictionService = {
  async getSummary() {
    const res = await apiRequest("/predictions/summary", { method: "GET" });
    return res.data.summary;
  },

  async getAiStatus() {
    const res = await apiRequest("/predictions/ai-status", { method: "GET" });
    return res.data;
  },

  async list(params = {}) {
    return apiRequest(`/predictions${toQueryString(params)}`, { method: "GET" });
  },

  async create(payload) {
    const res = await apiRequest("/predictions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data.prediction;
  },

  async getById(id) {
    const res = await apiRequest(`/predictions/${id}`, { method: "GET" });
    return res.data.prediction;
  },

  async remove(id) {
    await apiRequest(`/predictions/${id}`, { method: "DELETE" });
  },
};
