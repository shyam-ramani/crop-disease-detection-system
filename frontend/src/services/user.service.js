import { apiRequest } from "./api.js";

export const userService = {
  async getProfile() {
    const res = await apiRequest("/users/profile", { method: "GET" });
    return res.data.user;
  },

  async updateProfile(payload) {
    const res = await apiRequest("/users/profile", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return res.data.user;
  },

  async changePassword(payload) {
    await apiRequest("/users/password", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
