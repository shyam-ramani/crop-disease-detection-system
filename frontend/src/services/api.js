const API_BASE_URL = (import.meta.env?.VITE_API_BASE_URL || "/api/v1").replace(/\/+$/, "");

let inMemoryAccessToken = null;
let refreshPromise = null;

export class ApiError extends Error {
  constructor(message, { status = 500, code = "UNKNOWN_ERROR", details = null, requestId = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

export function setAccessToken(token) {
  inMemoryAccessToken = token || null;
}

export function getAccessToken() {
  return inMemoryAccessToken;
}

export function getApiBaseUrl() {
  return API_BASE_URL;
}

async function parseJsonSafe(response) {
  const contentType = response.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) {
    return null;
  }
  try {
    return await response.json();
  } catch {
    return null;
  }
}

export async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
    })
      .then(async (res) => {
        const body = await parseJsonSafe(res);
        if (!res.ok || !body?.data?.accessToken) {
          setAccessToken(null);
          throw new ApiError(body?.message || "Session expired", {
            status: res.status,
            code: body?.error?.code || "UNAUTHORIZED",
            requestId: body?.requestId || null,
          });
        }
        setAccessToken(body.data.accessToken);
        return body.data.accessToken;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

export async function apiRequest(path, options = {}, { skipAuthRefresh = false } = {}) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const isFormData = options.body instanceof FormData;

  const headers = new Headers(options.headers || {});
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (inMemoryAccessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }

  const response = await fetch(`${API_BASE_URL}${normalizedPath}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (response.status === 401 && !skipAuthRefresh && !normalizedPath.startsWith("/auth/")) {
    try {
      const nextToken = await refreshAccessToken();
      headers.set("Authorization", `Bearer ${nextToken}`);
      const retryResponse = await fetch(`${API_BASE_URL}${normalizedPath}`, {
        ...options,
        headers,
        credentials: "include",
      });
      const retryBody = await parseJsonSafe(retryResponse);
      if (!retryResponse.ok) {
        throw new ApiError(retryBody?.message || "Request failed", {
          status: retryResponse.status,
          code: retryBody?.error?.code || "REQUEST_FAILED",
          details: retryBody?.error?.details || null,
          requestId: retryBody?.requestId || null,
        });
      }
      return retryBody;
    } catch (err) {
      setAccessToken(null);
      throw err;
    }
  }

  const body = await parseJsonSafe(response);
  if (!response.ok) {
    throw new ApiError(body?.message || "Request failed", {
      status: response.status,
      code: body?.error?.code || "REQUEST_FAILED",
      details: body?.error?.details || null,
      requestId: body?.requestId || null,
    });
  }

  return body;
}
