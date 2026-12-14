import type { UserRole } from "@prisma/client";

export interface AuthenticatedUser {
  id: string;
  email: string;
  role: UserRole;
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
    }
  }
}

export {};
