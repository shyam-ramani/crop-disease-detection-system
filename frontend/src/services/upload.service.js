import { apiRequest, getAccessToken, getApiBaseUrl, refreshAccessToken } from "./api.js";

export const uploadService = {
  async uploadImage({ file, farmId, cropId }) {
    const formData = new FormData();
    formData.append("image", file);
    if (farmId) {
      formData.append("farmId", farmId);
    }
    if (cropId) {
      formData.append("cropId", cropId);
    }

    const res = await apiRequest("/uploads", {
      method: "POST",
      body: formData,
    });
    return res.data.image;
  },

  async fetchAuthenticatedImageUrl(imageId) {
    const baseUrl = getApiBaseUrl();
    const requestFile = async (token) =>
      fetch(`${baseUrl}/uploads/${imageId}/file`, {
        method: "GET",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });

    let response = await requestFile(getAccessToken());
    if (response.status === 401) {
      const nextToken = await refreshAccessToken();
      response = await requestFile(nextToken);
    }

    if (!response.ok) {
      throw new Error("Unable to load crop image");
    }

    const blob = await response.blob();
    return URL.createObjectURL(blob);
  },

  async remove(imageId) {
    await apiRequest(`/uploads/${imageId}`, { method: "DELETE" });
  },
};
