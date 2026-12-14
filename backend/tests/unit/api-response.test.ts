import type { Response } from "express";
import { describe, expect, it, vi } from "vitest";
import { ERROR_CODES } from "../../src/errors/error-codes.js";
import { sendError, sendPaginated, sendSuccess } from "../../src/utils/api-response.js";

function createMockResponse() {
  const json = vi.fn();
  const status = vi.fn().mockReturnValue({ json });
  const res = { status } as unknown as Response;
  return { res, status, json };
}

describe("API response helpers", () => {
  it("formats success responses", () => {
    const { res, status, json } = createMockResponse();
    sendSuccess(res, 200, "Operation successful", { id: 1 });

    expect(status).toHaveBeenCalledWith(200);
    expect(json).toHaveBeenCalledWith({
      success: true,
      message: "Operation successful",
      data: { id: 1 },
    });
  });

  it("formats paginated responses", () => {
    const { res, status, json } = createMockResponse();
    sendPaginated(res, 200, "Records fetched", [{ id: 1 }], {
      page: 1,
      limit: 10,
      total: 1,
      totalPages: 1,
    });

    expect(status).toHaveBeenCalledWith(200);
    expect(json).toHaveBeenCalledWith({
      success: true,
      message: "Records fetched",
      data: [{ id: 1 }],
      meta: {
        page: 1,
        limit: 10,
        total: 1,
        totalPages: 1,
      },
    });
  });

  it("formats error responses with optional details and requestId", () => {
    const { res, status, json } = createMockResponse();
    sendError(res, 400, "Validation failed", ERROR_CODES.VALIDATION_ERROR, {
      details: [{ field: "email" }],
      requestId: "req-123",
    });

    expect(status).toHaveBeenCalledWith(400);
    expect(json).toHaveBeenCalledWith({
      success: false,
      message: "Validation failed",
      error: {
        code: ERROR_CODES.VALIDATION_ERROR,
        details: [{ field: "email" }],
      },
      requestId: "req-123",
    });
  });
});
