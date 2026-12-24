import { apiRequest } from "./api.js";

function toQueryString(params = {}) {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      searchParams.set(key, String(value));
    }
  });
  const query = searchParams.toString();
  return query ? `?${query}` : "";
}

export function buildFieldEvidencePayload(form = {}) {
  const payload = {};

  if (
    form.estimatedAffectedLeafPercent !== undefined &&
    form.estimatedAffectedLeafPercent !== ""
  ) {
    const parsed = Number(form.estimatedAffectedLeafPercent);
    if (!Number.isNaN(parsed) && parsed >= 0 && parsed <= 100) {
      payload.estimatedAffectedLeafPercent = parsed;
    }
  }

  if (form.fieldSpread) {
    payload.fieldSpread = form.fieldSpread;
  }

  if (form.symptomProgression) {
    payload.symptomProgression = form.symptomProgression;
  }

  if (form.systemicSymptomsObserved === true) {
    payload.systemicSymptomsObserved = true;
  }

  return Object.keys(payload).length > 0 ? payload : undefined;
}

export const intelligenceService = {
  async listDiseases(params = {}) {
    return apiRequest(`/intelligence/diseases${toQueryString(params)}`);
  },

  async getDisease(crop, diseaseKey, region) {
    const query = region ? toQueryString({ region }) : "";
    const res = await apiRequest(
      `/intelligence/diseases/${encodeURIComponent(crop)}/${encodeURIComponent(diseaseKey)}${query}`,
    );
    return res.data;
  },

  async assess(payload) {
    const res = await apiRequest("/intelligence/assess", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data;
  },
};
