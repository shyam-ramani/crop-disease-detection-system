import type { NextFunction, Request, Response } from "express";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";

function extractOriginFromReferer(referer: string): string | null {
  try {
    return new URL(referer).origin;
  } catch {
    return null;
  }
}

/**
 * Defense-in-depth origin verification for cookie-authenticated state-changing endpoints.
 * Rejects requests carrying a mismatched browser Origin/Referer header.
 */
export function verifyCookieOrigin(req: Request, _res: Response, next: NextFunction): void {
  const originHeader = req.header("origin");
  const refererHeader = req.header("referer");
  const allowlist = new Set(env.corsOrigins);

  if (originHeader && !allowlist.has(originHeader)) {
    next(AppError.forbidden("Request origin is not permitted"));
    return;
  }

  if (!originHeader && refererHeader) {
    const refererOrigin = extractOriginFromReferer(refererHeader);
    if (!refererOrigin || !allowlist.has(refererOrigin)) {
      next(AppError.forbidden("Request referer origin is not permitted"));
      return;
    }
  }

  next();
}
