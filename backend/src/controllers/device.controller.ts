import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  configureOwnedDeviceSensors,
  deactivateOwnedDevice,
  getOwnedDeviceById,
  listOwnedDevices,
  recordDeviceHeartbeat,
  registerDevice,
  revokeOwnedDeviceCredential,
  rotateOwnedDeviceCredential,
  updateOwnedDevice,
} from "../services/device.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  ConfigureSensorsInput,
  CredentialIdParams,
  DeviceIdParams,
  HeartbeatInput,
  ListDevicesQuery,
  RegisterDeviceInput,
  RotateCredentialInput,
  UpdateDeviceInput,
} from "../validators/device.validator.js";

export async function createDevice(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<RegisterDeviceInput>(req);
  if (!body) {
    throw AppError.badRequest("Device registration payload is required");
  }

  const result = await registerDevice(req.user, body);
  sendSuccess(res, HTTP_STATUS.CREATED, "IoT device registered successfully", result);
}

export async function listDevices(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListDevicesQuery>(req);
  const result = await listOwnedDevices(req.user, query ?? {});
  sendPaginated(res, HTTP_STATUS.OK, "IoT devices fetched successfully", result.items, result.meta);
}

export async function getDeviceById(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, DeviceIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Device ID parameter is required");
  }

  const device = await getOwnedDeviceById(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "IoT device fetched successfully", { device });
}

export async function updateDevice(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<UpdateDeviceInput, unknown, DeviceIdParams>(req);
  if (!params || !body) {
    throw AppError.badRequest("Device ID and update payload are required");
  }

  const device = await updateOwnedDevice(params.id, req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "IoT device updated successfully", { device });
}

export async function deactivateDevice(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, DeviceIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Device ID parameter is required");
  }

  const device = await deactivateOwnedDevice(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "IoT device deactivated successfully", { device });
}

export async function configureDeviceSensors(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<ConfigureSensorsInput, unknown, DeviceIdParams>(req);
  if (!params || !body) {
    throw AppError.badRequest("Device ID and sensor configurations are required");
  }

  const sensors = await configureOwnedDeviceSensors(params.id, req.user, body);
  sendSuccess(res, HTTP_STATUS.OK, "Device sensors configured successfully", { sensors });
}

export async function rotateDeviceCredential(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params, body } = getValidated<RotateCredentialInput, unknown, DeviceIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Device ID parameter is required");
  }

  const credential = await rotateOwnedDeviceCredential(params.id, req.user, body ?? {});
  sendSuccess(res, HTTP_STATUS.CREATED, "Device credential rotated successfully", { credential });
}

export async function revokeDeviceCredential(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, CredentialIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Device ID and credential ID are required");
  }

  const credential = await revokeOwnedDeviceCredential(params.id, params.credentialId, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Device credential revoked successfully", { credential });
}

export async function postDeviceHeartbeat(req: Request, res: Response): Promise<void> {
  if (!req.device) {
    throw AppError.unauthorized("Device authentication required");
  }

  const { body } = getValidated<HeartbeatInput>(req);
  const heartbeat = await recordDeviceHeartbeat(req.device, body ?? {});
  sendSuccess(res, HTTP_STATUS.OK, "Device heartbeat recorded successfully", { heartbeat });
}
