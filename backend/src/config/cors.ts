import type { CorsOptions } from "cors";
import { AppError } from "../errors/AppError.js";
import { ERROR_CODES } from "../errors/error-codes.js";
import { HTTP_STATUS } from "../constants/index.js";
import { env } from "./env.js";

export function createCorsOptions(allowedOrigins: string[] = env.corsOrigins): CorsOptions {
  const allowlist = new Set(allowedOrigins);

  return {
    origin: (origin, callback) => {
      // Allow requests with no Origin header (health probes, curl, server-to-server calls)
      if (!origin) {
        callback(null, true);
        return;
      }

      if (allowlist.has(origin)) {
        callback(null, true);
        return;
      }

      callback(
        new AppError("Origin is not allowed by CORS policy", {
          statusCode: HTTP_STATUS.FORBIDDEN,
          code: ERROR_CODES.FORBIDDEN,
        }),
      );
    },
    credentials: true,
    methods: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allowedHeaders: ["Content-Type", "Authorization", "X-Request-Id"],
    exposedHeaders: ["X-Request-Id"],
    optionsSuccessStatus: HTTP_STATUS.NO_CONTENT,
  };
}

export const corsOptions: CorsOptions = createCorsOptions();
