import { rateLimit, type RateLimitRequestHandler } from "express-rate-limit";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";

export interface RateLimiterOptions {
  windowMs?: number;
  max?: number;
}

export function createRateLimiter(options: RateLimiterOptions = {}): RateLimitRequestHandler {
  return rateLimit({
    windowMs: options.windowMs ?? env.RATE_LIMIT_WINDOW_MS,
    limit: options.max ?? env.RATE_LIMIT_MAX,
    standardHeaders: true,
    legacyHeaders: false,
    handler: (_req, _res, next) => {
      next(AppError.tooManyRequests());
    },
  });
}

export const apiRateLimiter: RateLimitRequestHandler = createRateLimiter();

export const authRateLimiter: RateLimitRequestHandler = createRateLimiter({
  windowMs: env.RATE_LIMIT_WINDOW_MS,
  max: env.AUTH_RATE_LIMIT_MAX,
});
