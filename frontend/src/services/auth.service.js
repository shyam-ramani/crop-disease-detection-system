import { apiRequest, refreshAccessToken, setAccessToken } from "./api.js";

export const authService = {
  async register(payload) {
    const res = await apiRequest(
      "/auth/register",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      { skipAuthRefresh: true },
    );
    setAccessToken(res?.data?.accessToken || null);
    return res.data;
  },

  async login(payload) {
    const res = await apiRequest(
      "/auth/login",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      { skipAuthRefresh: true },
    );
    setAccessToken(res?.data?.accessToken || null);
    return res.data;
  },

  async logout() {
    try {
      await apiRequest(
        "/auth/logout",
        {
          method: "POST",
        },
        { skipAuthRefresh: true },
      );
    } finally {
      setAccessToken(null);
    }
  },

  async restoreSession() {
    await refreshAccessToken();
    const res = await apiRequest("/auth/me", { method: "GET" }, { skipAuthRefresh: true });
    return res.data.user;
  },

  async getHealth() {
    return apiRequest("/health", { method: "GET" }, { skipAuthRefresh: true });
  },
};
