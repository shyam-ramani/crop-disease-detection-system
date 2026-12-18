import type { NextFunction, Request, Response } from "express";
import { MulterError } from "multer";
import { ZodError } from "zod";
import { env } from "../config/env.js";
import { logger } from "../config/logger.js";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { ERROR_CODES, type ErrorCode } from "../errors/error-codes.js";
import { sendError } from "../utils/api-response.js";

interface NormalizedError {
  statusCode: number;
  code: ErrorCode;
  message: string;
  details?: unknown;
  isOperational: boolean;
}

function isBodyParserSyntaxError(error: unknown): error is SyntaxError & { status: number } {
  return (
    error instanceof SyntaxError &&
    "status" in error &&
    typeof (error as { status?: unknown }).status === "number" &&
    (error as { status: number }).status === HTTP_STATUS.BAD_REQUEST &&
    "body" in error
  );
}

function isPayloadTooLargeError(error: unknown): boolean {
  return (
    error instanceof Error &&
    "type" in error &&
    (error as { type?: unknown }).type === "entity.too.large"
  );
}

function isPrismaError(error: unknown): error is Error & { code?: string } {
  return error instanceof Error && error.name.startsWith("PrismaClient");
}

function normalizePrismaError(error: Error & { code?: string }): NormalizedError {
  if (error.name === "PrismaClientInitializationError") {
    return {
      statusCode: HTTP_STATUS.SERVICE_UNAVAILABLE,
      code: ERROR_CODES.DATABASE_UNAVAILABLE,
      message: "Database service is temporarily unavailable",
      isOperational: true,
    };
  }

  if (error.name === "PrismaClientKnownRequestError") {
    if (error.code === "P2002") {
      return {
        statusCode: HTTP_STATUS.CONFLICT,
        code: ERROR_CODES.CONFLICT,
        message: "A record with this unique value already exists",
        isOperational: true,
      };
    }

    if (error.code === "P2025") {
      return {
        statusCode: HTTP_STATUS.NOT_FOUND,
        code: ERROR_CODES.NOT_FOUND,
        message: "Requested resource was not found",
        isOperational: true,
      };
    }
  }

  return {
    statusCode: HTTP_STATUS.INTERNAL_SERVER_ERROR,
    code: ERROR_CODES.DATABASE_ERROR,
    message: "Database operation failed",
    isOperational: false,
  };
}

function normalizeError(error: unknown): NormalizedError {
  if (error instanceof AppError) {
    return {
      statusCode: error.statusCode,
      code: error.code,
      message: error.message,
      details: error.isOperational ? error.details : undefined,
      isOperational: error.isOperational,
    };
  }

  if (isBodyParserSyntaxError(error)) {
    return {
      statusCode: HTTP_STATUS.BAD_REQUEST,
      code: ERROR_CODES.INVALID_JSON,
      message: "Malformed JSON request payload",
      isOperational: true,
    };
  }

  if (isPayloadTooLargeError(error)) {
    return {
      statusCode: HTTP_STATUS.PAYLOAD_TOO_LARGE,
      code: ERROR_CODES.PAYLOAD_TOO_LARGE,
      message: "Request payload exceeds the allowed size limit",
      isOperational: true,
    };
  }

  if (error instanceof MulterError) {
    if (error.code === "LIMIT_FILE_SIZE") {
      return {
        statusCode: HTTP_STATUS.PAYLOAD_TOO_LARGE,
        code: ERROR_CODES.PAYLOAD_TOO_LARGE,
        message: "Uploaded image exceeds the maximum allowed file size",
        isOperational: true,
      };
    }
    return {
      statusCode: HTTP_STATUS.BAD_REQUEST,
      code: ERROR_CODES.BAD_REQUEST,
      message: error.message || "Invalid file upload request",
      isOperational: true,
    };
  }

  if (error instanceof ZodError) {
    return {
      statusCode: HTTP_STATUS.BAD_REQUEST,
      code: ERROR_CODES.VALIDATION_ERROR,
      message: "Validation failed",
      details: error.issues.map((issue) => ({
        field: issue.path.join(".") || "input",
        message: issue.message,
        code: issue.code,
      })),
      isOperational: true,
    };
  }

  if (isPrismaError(error)) {
    return normalizePrismaError(error);
  }

  return {
    statusCode: HTTP_STATUS.INTERNAL_SERVER_ERROR,
    code: ERROR_CODES.INTERNAL_SERVER_ERROR,
    message: "An unexpected internal server error occurred",
    isOperational: false,
  };
}

export function errorMiddleware(
  error: unknown,
  req: Request,
  res: Response,
  _next: NextFunction,
): void {
  const normalized = normalizeError(error);

  const logContext = {
    requestId: req.requestId,
    method: req.method,
    path: req.path,
    statusCode: normalized.statusCode,
    code: normalized.code,
    err: error instanceof Error ? error : undefined,
  };

  if (normalized.statusCode >= HTTP_STATUS.INTERNAL_SERVER_ERROR) {
    logger.error(logContext, normalized.message);
  } else {
    logger.warn(logContext, normalized.message);
  }

  const safeMessage =
    normalized.statusCode >= HTTP_STATUS.INTERNAL_SERVER_ERROR && !normalized.isOperational
      ? "An unexpected internal server error occurred"
      : normalized.message;

  const safeDetails =
    env.isProduction && normalized.statusCode >= HTTP_STATUS.INTERNAL_SERVER_ERROR
      ? undefined
      : normalized.details;

  sendError(res, normalized.statusCode, safeMessage, normalized.code, {
    details: safeDetails,
    requestId: req.requestId,
  });
}
