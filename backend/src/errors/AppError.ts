import { HTTP_STATUS } from "../constants/index.js";
import { ERROR_CODES, type ErrorCode } from "./error-codes.js";

export interface AppErrorOptions {
  statusCode?: number;
  code?: ErrorCode;
  details?: unknown;
  isOperational?: boolean;
  cause?: unknown;
}

/**
 * Operational application error with HTTP status code and machine-readable error code.
 * Non-operational errors are treated as unexpected bugs and sanitized before responding.
 */
export class AppError extends Error {
  public readonly statusCode: number;
  public readonly code: ErrorCode;
  public readonly details: unknown;
  public readonly isOperational: boolean;

  constructor(message: string, options: AppErrorOptions = {}) {
    super(message, options.cause !== undefined ? { cause: options.cause } : undefined);
    this.name = "AppError";
    this.statusCode = options.statusCode ?? HTTP_STATUS.INTERNAL_SERVER_ERROR;
    this.code = options.code ?? ERROR_CODES.INTERNAL_SERVER_ERROR;
    this.details = options.details;
    this.isOperational = options.isOperational ?? true;

    Object.setPrototypeOf(this, new.target.prototype);
    Error.captureStackTrace(this, this.constructor);
  }

  static badRequest(message: string, details?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.BAD_REQUEST,
      code: ERROR_CODES.BAD_REQUEST,
      details,
    });
  }

  static validation(message = "Validation failed", details?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.BAD_REQUEST,
      code: ERROR_CODES.VALIDATION_ERROR,
      details,
    });
  }

  static unprocessableEntity(message: string, details?: unknown): AppError {
    return new AppError(message, {
      statusCode: 422,
      code: ERROR_CODES.VALIDATION_ERROR,
      details,
    });
  }

  static unauthorized(message = "Authentication required"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.UNAUTHORIZED,
      code: ERROR_CODES.UNAUTHORIZED,
    });
  }

  static forbidden(message = "Insufficient permissions"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.FORBIDDEN,
      code: ERROR_CODES.FORBIDDEN,
    });
  }

  static notFound(message = "Resource not found"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.NOT_FOUND,
      code: ERROR_CODES.NOT_FOUND,
    });
  }

  static conflict(message = "Resource already exists", details?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.CONFLICT,
      code: ERROR_CODES.CONFLICT,
      details,
    });
  }

  static tooManyRequests(message = "Too many requests, please try again later"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.TOO_MANY_REQUESTS,
      code: ERROR_CODES.RATE_LIMIT_EXCEEDED,
    });
  }

  static database(message = "Database operation failed", cause?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.INTERNAL_SERVER_ERROR,
      code: ERROR_CODES.DATABASE_ERROR,
      cause,
    });
  }

  static serviceUnavailable(message = "Service is temporarily unavailable"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.SERVICE_UNAVAILABLE,
      code: ERROR_CODES.DATABASE_UNAVAILABLE,
    });
  }

  static aiServiceUnavailable(
    message = "AI inference service is currently unavailable",
    cause?: unknown,
  ): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.SERVICE_UNAVAILABLE,
      code: ERROR_CODES.SERVICE_UNAVAILABLE,
      cause,
    });
  }

  static gatewayTimeout(
    message = "AI inference service timed out",
    cause?: unknown,
  ): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.GATEWAY_TIMEOUT,
      code: ERROR_CODES.GATEWAY_TIMEOUT,
      cause,
    });
  }

  static unsupportedMediaType(message = "Unsupported image format", details?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.UNSUPPORTED_MEDIA_TYPE,
      code: ERROR_CODES.UNSUPPORTED_MEDIA_TYPE,
      details,
    });
  }

  static payloadTooLarge(message = "Uploaded image exceeds the maximum allowed size"): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.PAYLOAD_TOO_LARGE,
      code: ERROR_CODES.PAYLOAD_TOO_LARGE,
    });
  }

  static externalService(message = "External service request failed", cause?: unknown): AppError {
    return new AppError(message, {
      statusCode: HTTP_STATUS.BAD_GATEWAY,
      code: ERROR_CODES.EXTERNAL_SERVICE_ERROR,
      cause,
    });
  }
}
