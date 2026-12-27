import type { CookieOptions, Request, Response } from "express";
import { env } from "../config/env.js";
import { HTTP_STATUS, REFRESH_TOKEN_COOKIE_NAME } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  getCurrentUser,
  loginUser,
  logoutUser,
  refreshUserSession,
  registerUser,
} from "../services/auth.service.js";
import { sendSuccess } from "../utils/api-response.js";
import type {
  LoginInput,
  LogoutInput,
  RefreshInput,
  RegisterInput,
} from "../validators/auth.validator.js";

function buildRefreshCookieOptions(maxAge?: number): CookieOptions {
  return {
    httpOnly: true,
    secure: env.AUTH_COOKIE_SECURE,
    sameSite: env.AUTH_COOKIE_SAME_SITE,
    path: `${env.API_PREFIX}/auth`,
    ...(maxAge !== undefined ? { maxAge } : {}),
  };
}

function getRequestMetadata(req: Request) {
  return {
    userAgent: req.header("user-agent"),
    ipAddress: req.ip,
    requestId: req.requestId,
  };
}

function extractRefreshToken(req: Request, body?: { refreshToken?: string }): string | undefined {
  const cookies = req.cookies as Record<string, unknown> | undefined;
  const cookieToken = cookies?.[REFRESH_TOKEN_COOKIE_NAME];
  if (typeof cookieToken === "string" && cookieToken.trim().length > 0) {
    return cookieToken.trim();
  }
  return body?.refreshToken;
}

export async function register(req: Request, res: Response): Promise<void> {
  const { body } = getValidated<RegisterInput>(req);
  if (!body) {
    throw AppError.badRequest("Registration payload is required");
  }

  const result = await registerUser(body, getRequestMetadata(req));
  res.cookie(
    REFRESH_TOKEN_COOKIE_NAME,
    result.refreshToken,
    buildRefreshCookieOptions(result.refreshMaxAgeMs),
  );

  sendSuccess(res, HTTP_STATUS.CREATED, "User registered successfully", {
    user: result.user,
    accessToken: result.accessToken,
  });
}

export async function login(req: Request, res: Response): Promise<void> {
  const { body } = getValidated<LoginInput>(req);
  if (!body) {
    throw AppError.badRequest("Login payload is required");
  }

  const result = await loginUser(body, getRequestMetadata(req));
  res.cookie(
    REFRESH_TOKEN_COOKIE_NAME,
    result.refreshToken,
    buildRefreshCookieOptions(result.refreshMaxAgeMs),
  );

  sendSuccess(res, HTTP_STATUS.OK, "Login successful", {
    user: result.user,
    accessToken: result.accessToken,
  });
}

export async function refresh(req: Request, res: Response): Promise<void> {
  const { body } = getValidated<RefreshInput>(req);
  const rawRefreshToken = extractRefreshToken(req, body);

  const result = await refreshUserSession(rawRefreshToken, getRequestMetadata(req));
  res.cookie(
    REFRESH_TOKEN_COOKIE_NAME,
    result.refreshToken,
    buildRefreshCookieOptions(result.refreshMaxAgeMs),
  );

  sendSuccess(res, HTTP_STATUS.OK, "Session refreshed successfully", {
    accessToken: result.accessToken,
  });
}

export async function logout(req: Request, res: Response): Promise<void> {
  const { body } = getValidated<LogoutInput>(req);
  const rawRefreshToken = extractRefreshToken(req, body);

  await logoutUser(rawRefreshToken);
  res.clearCookie(REFRESH_TOKEN_COOKIE_NAME, buildRefreshCookieOptions());

  sendSuccess(res, HTTP_STATUS.OK, "Logged out successfully", null);
}

export async function me(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const user = await getCurrentUser(req.user.id);
  sendSuccess(res, HTTP_STATUS.OK, "Current user fetched successfully", { user });
}
