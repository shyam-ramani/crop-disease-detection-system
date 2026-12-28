import { Router } from "express";
import {
  getAggregatedReadings,
  getFarmLatestTelemetry,
  getMqttStatus,
  getTelemetryReadings,
  streamFarmTelemetry,
} from "../controllers/telemetry.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  farmTelemetryParamsSchema,
  queryAggregatedReadingsSchema,
  querySensorReadingsSchema,
} from "../validators/telemetry.validator.js";

const sensorRouter = Router();

sensorRouter.use(authenticate);

sensorRouter.get("/mqtt-status", getMqttStatus);
sensorRouter.get(
  "/readings/aggregated",
  validateRequest({ query: queryAggregatedReadingsSchema }),
  getAggregatedReadings,
);
sensorRouter.get(
  "/readings",
  validateRequest({ query: querySensorReadingsSchema }),
  getTelemetryReadings,
);
sensorRouter.get(
  "/farms/:farmId/latest",
  validateRequest({ params: farmTelemetryParamsSchema }),
  getFarmLatestTelemetry,
);
sensorRouter.get(
  "/farms/:farmId/stream",
  validateRequest({ params: farmTelemetryParamsSchema }),
  streamFarmTelemetry,
);

export { sensorRouter };
