import type { NextFunction, Request, Response } from "express";
import { AppError } from "../errors/AppError.js";
import { verifyDeviceIdentity } from "../services/device.service.js";

/**
 * Authenticates IoT devices using per-device X-Device-Key and X-Device-Secret
 * headers, independent from farmer JWT sessions.
 */
export async function authenticateDevice(
  req: Request,
  _res: Response,
  next: NextFunction,
): Promise<void> {
  const deviceKey = req.header("x-device-key")?.trim();
  const deviceSecret = req.header("x-device-secret")?.trim();

  if (!deviceKey || !deviceSecret) {
    next(
      AppError.unauthorized("Device credentials (X-Device-Key and X-Device-Secret) are required"),
    );
    return;
  }

  const verified = await verifyDeviceIdentity(deviceKey, deviceSecret);
  req.device = verified.device;
  next();
}
