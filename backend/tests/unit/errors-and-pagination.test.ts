import { describe, expect, it } from "vitest";
import { HTTP_STATUS } from "../../src/constants/index.js";
import { AppError } from "../../src/errors/AppError.js";
import { ERROR_CODES } from "../../src/errors/error-codes.js";
import { buildPaginationMeta, parsePaginationParams } from "../../src/utils/pagination.js";

describe("AppError", () => {
  it("creates standardized operational errors via static helpers", () => {
    const validationErr = AppError.validation("Invalid payload", [{ field: "name" }]);
    expect(validationErr.statusCode).toBe(HTTP_STATUS.BAD_REQUEST);
    expect(validationErr.code).toBe(ERROR_CODES.VALIDATION_ERROR);
    expect(validationErr.isOperational).toBe(true);
    expect(validationErr.details).toEqual([{ field: "name" }]);

    const notFoundErr = AppError.notFound("Farm not found");
    expect(notFoundErr.statusCode).toBe(HTTP_STATUS.NOT_FOUND);
    expect(notFoundErr.code).toBe(ERROR_CODES.NOT_FOUND);

    const rateLimitErr = AppError.tooManyRequests();
    expect(rateLimitErr.statusCode).toBe(HTTP_STATUS.TOO_MANY_REQUESTS);
    expect(rateLimitErr.code).toBe(ERROR_CODES.RATE_LIMIT_EXCEEDED);
  });
});

describe("Pagination utilities", () => {
  it("uses defaults when page or limit are invalid", () => {
    expect(parsePaginationParams({})).toEqual({ page: 1, limit: 10, skip: 0, take: 10 });
    expect(parsePaginationParams({ page: -2, limit: 0 })).toEqual({
      page: 1,
      limit: 10,
      skip: 0,
      take: 10,
    });
  });

  it("caps limit to MAX_PAGE_SIZE and computes skip/take", () => {
    expect(parsePaginationParams({ page: 3, limit: 500 })).toEqual({
      page: 3,
      limit: 100,
      skip: 200,
      take: 100,
    });
  });

  it("builds accurate pagination metadata", () => {
    expect(buildPaginationMeta(95, 2, 10)).toEqual({
      page: 2,
      limit: 10,
      total: 95,
      totalPages: 10,
    });
    expect(buildPaginationMeta(0, 1, 10)).toEqual({
      page: 1,
      limit: 10,
      total: 0,
      totalPages: 0,
    });
  });
});
