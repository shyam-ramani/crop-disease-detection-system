import { Router } from "express";
import {
  configureDeviceSensors,
  createDevice,
  deactivateDevice,
  getDeviceById,
  listDevices,
  postDeviceHeartbeat,
  revokeDeviceCredential,
  rotateDeviceCredential,
  updateDevice,
} from "../controllers/device.controller.js";
import { issueDeviceCommand, listDeviceCommands } from "../controllers/telemetry.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { authenticateDevice } from "../middlewares/auth-device.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  configureSensorsBodySchema,
  credentialIdParamsSchema,
  deviceIdParamsSchema,
  heartbeatBodySchema,
  listDevicesQuerySchema,
  registerDeviceBodySchema,
  rotateCredentialBodySchema,
  updateDeviceBodySchema,
} from "../validators/device.validator.js";
import { issueDeviceCommandBodySchema } from "../validators/telemetry.validator.js";

const deviceRouter = Router();

// Machine-to-machine device heartbeat endpoint authenticated via device credentials
deviceRouter.post(
  "/heartbeat",
  authenticateDevice,
  validateRequest({ body: heartbeatBodySchema }),
  postDeviceHeartbeat,
);

// Farmer/Admin management endpoints authenticated via user JWT
deviceRouter.use(authenticate);

deviceRouter.get("/", validateRequest({ query: listDevicesQuerySchema }), listDevices);
deviceRouter.post("/", validateRequest({ body: registerDeviceBodySchema }), createDevice);
deviceRouter.get("/:id", validateRequest({ params: deviceIdParamsSchema }), getDeviceById);
deviceRouter.patch(
  "/:id",
  validateRequest({ params: deviceIdParamsSchema, body: updateDeviceBodySchema }),
  updateDevice,
);
deviceRouter.post(
  "/:id/deactivate",
  validateRequest({ params: deviceIdParamsSchema }),
  deactivateDevice,
);
deviceRouter.put(
  "/:id/sensors",
  validateRequest({ params: deviceIdParamsSchema, body: configureSensorsBodySchema }),
  configureDeviceSensors,
);
deviceRouter.post(
  "/:id/credentials/rotate",
  validateRequest({ params: deviceIdParamsSchema, body: rotateCredentialBodySchema }),
  rotateDeviceCredential,
);
deviceRouter.delete(
  "/:id/credentials/:credentialId",
  validateRequest({ params: credentialIdParamsSchema }),
  revokeDeviceCredential,
);
deviceRouter.get(
  "/:id/commands",
  validateRequest({ params: deviceIdParamsSchema }),
  listDeviceCommands,
);
deviceRouter.post(
  "/:id/commands",
  validateRequest({ params: deviceIdParamsSchema, body: issueDeviceCommandBodySchema }),
  issueDeviceCommand,
);

export { deviceRouter };
