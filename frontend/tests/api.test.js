import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import {
  ApiError,
  apiRequest,
  getAccessToken,
  getApiBaseUrl,
  setAccessToken,
} from "../src/services/api.js";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
  setAccessToken(null);
});

describe("frontend apiRequest client", () => {
  it("uses default /api/v1 base URL and attaches Bearer token on JSON requests", async () => {
    assert.equal(getApiBaseUrl(), "/api/v1");
    setAccessToken("test-access-token");

    let capturedUrl = "";
    let capturedInit = null;

    globalThis.fetch = async (url, init) => {
      capturedUrl = url;
      capturedInit = init;
      return new Response(
        JSON.stringify({ success: true, message: "OK", data: { id: "1" } }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    const res = await apiRequest("/farms");
    assert.equal(capturedUrl, "/api/v1/farms");
    assert.equal(capturedInit.credentials, "include");
    assert.equal(capturedInit.headers.get("Authorization"), "Bearer test-access-token");
    assert.equal(capturedInit.headers.get("Content-Type"), "application/json");
    assert.deepEqual(res.data, { id: "1" });
    assert.equal(getAccessToken(), "test-access-token");
  });

  it("omits Content-Type header when sending FormData uploads", async () => {
    let capturedHeaders = null;
    globalThis.fetch = async (_url, init) => {
      capturedHeaders = init.headers;
      return new Response(
        JSON.stringify({ success: true, message: "Uploaded", data: { id: "img-1" } }),
        { status: 201, headers: { "Content-Type": "application/json" } },
      );
    };

    const formData = new FormData();
    formData.append("image", new Blob(["abc"], { type: "image/png" }), "leaf.png");

    await apiRequest("/uploads", { method: "POST", body: formData });
    assert.equal(capturedHeaders.has("Content-Type"), false);
  });

  it("refreshes access token once on 401 and retries original request", async () => {
    setAccessToken("expired-token");
    const calls = [];

    globalThis.fetch = async (url, init) => {
      calls.push({ url, auth: init.headers?.get?.("Authorization") ?? null });

      if (url === "/api/v1/farms" && calls.length === 1) {
        return new Response(
          JSON.stringify({ success: false, message: "Expired", error: { code: "UNAUTHORIZED" } }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        );
      }

      if (url === "/api/v1/auth/refresh") {
        return new Response(
          JSON.stringify({ success: true, message: "Refreshed", data: { accessToken: "fresh-token" } }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }

      return new Response(
        JSON.stringify({ success: true, message: "OK", data: [] }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    const res = await apiRequest("/farms");
    assert.deepEqual(res.data, []);
    assert.equal(getAccessToken(), "fresh-token");
    assert.equal(calls.length, 3);
    assert.equal(calls[0].auth, "Bearer expired-token");
    assert.equal(calls[1].url, "/api/v1/auth/refresh");
    assert.equal(calls[2].auth, "Bearer fresh-token");
  });

  it("throws structured ApiError when API responds with error payload", async () => {
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          success: false,
          message: "Validation failed",
          error: { code: "VALIDATION_ERROR", details: [{ field: "name" }] },
          requestId: "req-123",
        }),
        { status: 400, headers: { "Content-Type": "application/json" } },
      );

    await assert.rejects(
      () => apiRequest("/farms", { method: "POST", body: JSON.stringify({}) }),
      (err) => {
        assert.ok(err instanceof ApiError);
        assert.equal(err.status, 400);
        assert.equal(err.code, "VALIDATION_ERROR");
        assert.equal(err.requestId, "req-123");
        return true;
      },
    );
  });
});
