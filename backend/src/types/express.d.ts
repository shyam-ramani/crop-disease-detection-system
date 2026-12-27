import type { DeviceKind, UserRole } from "@prisma/client";

export interface AuthenticatedUser {
  id: string;
  email: string;
  role: UserRole;
}

export interface AuthenticatedDevice {
  id: string;
  farmId: string;
  deviceKey: string;
  name: string;
  deviceType: DeviceKind;
  credentialId: string;
}

export interface ValidatedRequestData<TBody = unknown, TQuery = unknown, TParams = unknown> {
  body?: TBody;
  query?: TQuery;
  params?: TParams;
}

declare global {
  namespace Express {
    interface Request {
      requestId?: string;
      validated?: ValidatedRequestData;
      user?: AuthenticatedUser;
      device?: AuthenticatedDevice;
    }
  }
}

export {};
