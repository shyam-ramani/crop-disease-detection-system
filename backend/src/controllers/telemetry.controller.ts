import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getMqttConnectionStatus } from "../integrations/mqtt/mqtt-worker.service.js";
import { subscribeToFarmTelemetry } from "../integrations/mqtt/telemetry-stream.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  assertFarmStreamAccess,
  getOwnedAggregatedTelemetry,
  getOwnedFarmLatestTelemetry,
  issueOwnedDeviceCommand,
  listOwnedDeviceCommands,
  queryOwnedTelemetryReadings,
} from "../services/telemetry.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type { DeviceIdParams } from "../validators/device.validator.js";
import type {
  FarmTelemetryParams,
  IssueDeviceCommandInput,
  QueryAggregatedReadingsInput,
  QuerySensorReadingsInput,
} from "../validators/telemetry.validator.js";

export async function getMqttStatus(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }
  sendSuccess(res, HTTP_STATUS.OK, "MQTT connectivity status fetched", {
    mqtt: getMqttConnectionStatus(),
  });
}

export async function getTelemetryReadings(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, QuerySensorReadingsInput>(req);
  const result = await queryOwnedTelemetryReadings(req.user, query ?? {});
  sendSuccess(res, HTTP_STATUS.OK, "Sensor readings fetched successfully", {
    items: result.items,
    summary: result.summary,
    nextCursor: result.nextCursor,
    meta: result.meta,
  });
}

export async function getAggregatedReadings(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, QueryAggregatedReadingsInput>(req);
  if (!query) {
    throw AppError.badRequest("Aggregation query parameters are required");
  }

  const result = await getOwnedAggregatedTelemetry(req.user, query);
  sendSuccess(res, HTTP_STATUS.OK, "Aggregated sensor telemetry fetched successfully", result);
}

export async function getFarmLatestTelemetry(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, FarmTelemetryParams>(req);
  if (!params) {
    throw AppError.badRequest("Farm ID parameter is required");
  }

  const snapshot = await getOwnedFarmLatestTelemetry(params.farmId, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Latest farm sensor telemetry fetched successfully", snapshot);
}

export async function streamFarmTelemetry(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, FarmTelemetryParams>(req);
  if (!params) {
    throw AppError.badRequest("Farm ID parameter is required");
  }

  await assertFarmStreamAccess(params.farmId, req.user);

  res.status(HTTP_STATUS.OK);
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache, no-transform");
  res.setHeader("Connection", "keep-alive");
  res.flushHeaders?.();

  res.write(
    `event: connected\ndata: ${JSON.stringify({
      farmId: params.farmId,
      serverTimestamp: new Date().toISOString(),
    })}\n\n`,
  );

  const unsubscribe = subscribeToFarmTelemetry(params.farmId, (event) => {
    res.write(`event: telemetry\ndata: ${JSON.stringify(event)}\n\n`);
  });

  const keepAliveTimer = setInterval(() => {
    res.write(": keepalive\n\n");
  }, 25_000);
  keepAliveTimer.unref();

  req.on("close", () => {
    clearInterval(keepAliveTimer);
    unsubscribe();
  });
}

export async function issueDeviceCommand(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<IssueDeviceCommandInput, unknown, DeviceIdParams>(req);
  if (!params || !body) {
    throw AppError.badRequest("Device ID and command payload are required");
  }

  const command = await issueOwnedDeviceCommand(params.id, req.user, body);
  sendSuccess(res, HTTP_STATUS.CREATED, "Device command issued successfully", { command });
}

export async function listDeviceCommands(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, DeviceIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Device ID parameter is required");
  }

  const result = await listOwnedDeviceCommands(params.id, req.user);
  sendPaginated(
    res,
    HTTP_STATUS.OK,
    "Device commands fetched successfully",
    result.items,
    result.meta,
  );
}
