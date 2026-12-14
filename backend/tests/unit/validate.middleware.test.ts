import type { NextFunction, Request, Response } from "express";
import { describe, expect, it, vi } from "vitest";
import { z } from "zod";
import { AppError } from "../../src/errors/AppError.js";
import { ERROR_CODES } from "../../src/errors/error-codes.js";
import { getValidated, validateRequest } from "../../src/middlewares/validate.middleware.js";

describe("validateRequest middleware", () => {
  const middleware = validateRequest({
    body: z.object({
      name: z.string().min(2),
    }),
    query: z.object({
      page: z.coerce.number().int().positive().default(1),
    }),
    params: z.object({
      id: z.string().uuid(),
    }),
  });

  it("stores parsed values in req.validated without mutating req.query", () => {
    const req = {
      body: { name: "North Field", extra: "ignored" },
      query: { page: "3" },
      params: { id: "550e8400-e29b-41d4-a716-446655440000" },
    } as unknown as Request;

    const next = vi.fn() as unknown as NextFunction;

    middleware(req, {} as Response, next);

    expect(next).toHaveBeenCalledTimes(1);
    expect(next).toHaveBeenCalledWith();

    const validated = getValidated<{ name: string }, { page: number }, { id: string }>(req);
    expect(validated.body).toEqual({ name: "North Field" });
    expect(validated.query).toEqual({ page: 3 });
    expect(validated.params).toEqual({ id: "550e8400-e29b-41d4-a716-446655440000" });
    // Original req.query remains untouched
    expect(req.query).toEqual({ page: "3" });
  });

  it("forwards standardized AppError when validation fails", () => {
    const req = {
      body: { name: "A" },
      query: { page: "0" },
      params: { id: "invalid-uuid" },
    } as unknown as Request;

    const next = vi.fn() as unknown as NextFunction;

    middleware(req, {} as Response, next);

    expect(next).toHaveBeenCalledTimes(1);
    const forwardedError = (next as unknown as ReturnType<typeof vi.fn>).mock.calls[0]?.[0];
    expect(forwardedError).toBeInstanceOf(AppError);
    expect((forwardedError as AppError).code).toBe(ERROR_CODES.VALIDATION_ERROR);
    expect((forwardedError as AppError).statusCode).toBe(400);
    expect(Array.isArray((forwardedError as AppError).details)).toBe(true);
    expect(((forwardedError as AppError).details as unknown[]).length).toBe(3);
  });
});
