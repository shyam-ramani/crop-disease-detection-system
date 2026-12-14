import type { NextFunction, Request, RequestHandler, Response } from "express";
import type { ZodType } from "zod";
import { AppError } from "../errors/AppError.js";
import type { ValidatedRequestData } from "../types/express.d.ts";

export interface ValidationSchemas<TBody = unknown, TQuery = unknown, TParams = unknown> {
  body?: ZodType<TBody>;
  query?: ZodType<TQuery>;
  params?: ZodType<TParams>;
}

export interface ValidationIssueDetail {
  location: "body" | "query" | "params";
  field: string;
  message: string;
  code: string;
}

/**
 * Validates request body, query, and/or route params using Zod schemas.
 * Stores parsed values on req.validated instead of mutating req.query (read-only in Express 5).
 */
export function validateRequest<TBody = unknown, TQuery = unknown, TParams = unknown>(
  schemas: ValidationSchemas<TBody, TQuery, TParams>,
): RequestHandler {
  return (req: Request, _res: Response, next: NextFunction): void => {
    const issues: ValidationIssueDetail[] = [];
    const validated: ValidatedRequestData<TBody, TQuery, TParams> = {};

    if (schemas.body) {
      const parsedBody = schemas.body.safeParse(req.body);
      if (!parsedBody.success) {
        for (const issue of parsedBody.error.issues) {
          issues.push({
            location: "body",
            field: issue.path.join(".") || "body",
            message: issue.message,
            code: issue.code,
          });
        }
      } else {
        validated.body = parsedBody.data;
      }
    }

    if (schemas.query) {
      const parsedQuery = schemas.query.safeParse(req.query);
      if (!parsedQuery.success) {
        for (const issue of parsedQuery.error.issues) {
          issues.push({
            location: "query",
            field: issue.path.join(".") || "query",
            message: issue.message,
            code: issue.code,
          });
        }
      } else {
        validated.query = parsedQuery.data;
      }
    }

    if (schemas.params) {
      const parsedParams = schemas.params.safeParse(req.params);
      if (!parsedParams.success) {
        for (const issue of parsedParams.error.issues) {
          issues.push({
            location: "params",
            field: issue.path.join(".") || "params",
            message: issue.message,
            code: issue.code,
          });
        }
      } else {
        validated.params = parsedParams.data;
      }
    }

    if (issues.length > 0) {
      next(AppError.validation("Validation failed", issues));
      return;
    }

    req.validated = validated;
    next();
  };
}

export function getValidated<TBody = unknown, TQuery = unknown, TParams = unknown>(
  req: Request,
): ValidatedRequestData<TBody, TQuery, TParams> {
  return (req.validated ?? {}) as ValidatedRequestData<TBody, TQuery, TParams>;
}
