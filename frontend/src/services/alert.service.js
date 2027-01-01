import { apiRequest } from "./api.js";

function toQueryString(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      qs.set(k, String(v));
    }
  });
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

export const alertService = {
  async list(params = {}) {
    const res = await apiRequest(`/alerts${toQueryString(params)}`);
    return res.data;
  },

  async markRead(alertId) {
    const res = await apiRequest(`/alerts/${alertId}/read`, { method: "PATCH" });
    return res.data.alert;
  },

  async acknowledge(alertId) {
    const res = await apiRequest(`/alerts/${alertId}/acknowledge`, { method: "PATCH" });
    return res.data.alert;
  },

  async getPreferences() {
    const res = await apiRequest("/alerts/preferences");
    return res.data.preferences;
  },

  async updatePreferences(payload) {
    const res = await apiRequest("/alerts/preferences", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return res.data.preferences;
  },

  async assessEnvironmentalRisk(payload) {
    const res = await apiRequest("/alerts/environmental-risk", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data;
  },
};
