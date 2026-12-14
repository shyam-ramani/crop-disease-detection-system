import type { Response } from "express";
import type { ErrorCode } from "../errors/error-codes.js";

export interface ApiSuccessResponse<T> {
  success: true;
  message: string;
  data: T;
}

export interface PaginationMeta {
  page: number;
  limit: number;
  total: number;
  totalPages: number;
}

export interface ApiPaginatedResponse<T> {
  success: true;
  message: string;
  data: T[];
  meta: PaginationMeta;
}

export interface ApiErrorBody {
  code: ErrorCode;
  details?: unknown;
}

export interface ApiErrorResponse {
  success: false;
  message: string;
  error: ApiErrorBody;
  requestId?: string;
}

export function sendSuccess<T>(
  res: Response,
  statusCode: number,
  message: string,
  data: T,
): Response<ApiSuccessResponse<T>> {
  return res.status(statusCode).json({
    success: true,
    message,
    data,
  });
}

export function sendPaginated<T>(
  res: Response,
  statusCode: number,
  message: string,
  data: T[],
  meta: PaginationMeta,
): Response<ApiPaginatedResponse<T>> {
  return res.status(statusCode).json({
    success: true,
    message,
    data,
    meta,
  });
}

export function sendError(
  res: Response,
  statusCode: number,
  message: string,
  code: ErrorCode,
  options: { details?: unknown; requestId?: string } = {},
): Response<ApiErrorResponse> {
  const errorBody: ApiErrorBody = { code };
  if (options.details !== undefined) {
    errorBody.details = options.details;
  }

  const payload: ApiErrorResponse = {
    success: false,
    message,
    error: errorBody,
  };

  if (options.requestId !== undefined) {
    payload.requestId = options.requestId;
  }

  return res.status(statusCode).json(payload);
}
