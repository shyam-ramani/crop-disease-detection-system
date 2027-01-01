import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { ERROR_CODES } from "../errors/error-codes.js";
import { getLivenessStatus, getReadinessStatus } from "../services/health.service.js";
import { getOperationalMetricsSnapshot } from "../services/metrics.service.js";
import { sendError, sendSuccess } from "../utils/api-response.js";

export function getHealthLiveness(_req: Request, res: Response): void {
  const status = getLivenessStatus();
  sendSuccess(res, HTTP_STATUS.OK, "Service is healthy", status);
}

export async function getHealthReadiness(req: Request, res: Response): Promise<void> {
  const readiness = await getReadinessStatus();
  const payload = {
    status: readiness.status,
    timestamp: readiness.timestamp,
    uptime: readiness.uptime,
    checks: readiness.checks,
  };

  if (!readiness.isReady) {
    sendError(
      res,
      HTTP_STATUS.SERVICE_UNAVAILABLE,
      "Service is not ready",
      ERROR_CODES.DATABASE_UNAVAILABLE,
      {
        details: payload,
        requestId: req.requestId,
      },
    );
    return;
  }

  sendSuccess(res, HTTP_STATUS.OK, "Service is ready", payload);
}

export async function getHealthMetrics(_req: Request, res: Response): Promise<void> {
  const snapshot = await getOperationalMetricsSnapshot();
  sendSuccess(res, HTTP_STATUS.OK, "Operational metrics snapshot fetched", snapshot);
}
