import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  acknowledgeUserAlert,
  evaluateFarmEnvironmentalRiskWithMember1,
  getUserNotificationPreferences,
  listUserAlerts,
  markUserAlertRead,
  updateUserNotificationPreferences,
} from "../services/alert.service.js";
import { sendSuccess } from "../utils/api-response.js";
import type {
  AlertIdParams,
  AssessFarmEnvironmentInput,
  ListAlertsQuery,
  UpdateNotificationPreferencesInput,
} from "../validators/alert.validator.js";

export async function listAlerts(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListAlertsQuery>(req);
  const result = await listUserAlerts(req.user, query ?? {});
  sendSuccess(res, HTTP_STATUS.OK, "Alerts fetched successfully", {
    items: result.items,
    unreadCount: result.unreadCount,
    nextCursor: result.nextCursor,
    meta: result.meta,
  });
}

export async function markAlertRead(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, AlertIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Alert ID parameter is required");
  }

  const alert = await markUserAlertRead(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Alert marked as read", { alert });
}

export async function acknowledgeAlert(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, AlertIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Alert ID parameter is required");
  }

  const alert = await acknowledgeUserAlert(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Alert acknowledged successfully", { alert });
}

export async function getPreferences(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const preferences = await getUserNotificationPreferences(req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Notification preferences fetched successfully", {
    preferences,
  });
}

export async function updatePreferences(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<UpdateNotificationPreferencesInput>(req);
  if (!body) {
    throw AppError.badRequest("Notification preferences payload is required");
  }

  const preferences = await updateUserNotificationPreferences(req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "Notification preferences updated successfully", {
    preferences,
  });
}

export async function checkEnvironmentalRisk(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<AssessFarmEnvironmentInput>(req);
  if (!body) {
    throw AppError.badRequest("Assessment payload is required");
  }

  const result = await evaluateFarmEnvironmentalRiskWithMember1(req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "Environmental risk status evaluated", result);
}
