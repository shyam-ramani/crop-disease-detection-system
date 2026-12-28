import type { IncomingMessage, ServerResponse } from "node:http";
import pino from "pino";
import { pinoHttp } from "pino-http";
import { SERVICE_NAME } from "../constants/index.js";
import { env } from "./env.js";

const REDACTED_FIELDS = [
  "req.headers.authorization",
  "req.headers.cookie",
  'req.headers["x-api-key"]',
  'req.headers["x-device-secret"]',
  'res.headers["set-cookie"]',
  "*.password",
  "*.passwordHash",
  "*.token",
  "*.accessToken",
  "*.refreshToken",
  "*.apiKey",
  "*.secret",
  "*.deviceSecret",
  "*.secretAccessKey",
  "*.credentialHash",
  "*.jwtSecret",
  "*.databaseUrl",
  "*.DATABASE_URL",
  "*.mqttPassword",
  "*.MQTT_PASSWORD",
];

function sanitizePath(url: string | undefined): string {
  if (!url) {
    return "/";
  }
  const queryIndex = url.indexOf("?");
  return queryIndex === -1 ? url : url.slice(0, queryIndex);
}

export const logger = pino({
  name: SERVICE_NAME,
  level: env.isTest && process.env.LOG_LEVEL === undefined ? "silent" : env.LOG_LEVEL,
  redact: {
    paths: REDACTED_FIELDS,
    censor: "[REDACTED]",
  },
  ...(env.isDevelopment
    ? {
        transport: {
          target: "pino-pretty",
          options: {
            colorize: true,
            translateTime: "SYS:standard",
            ignore: "pid,hostname",
          },
        },
      }
    : {}),
});

export const httpLogger = pinoHttp({
  logger,
  genReqId: (req: IncomingMessage & { requestId?: string }) => req.requestId ?? "unknown",
  customLogLevel: (
    _req: IncomingMessage,
    res: ServerResponse,
    error?: Error,
  ): pino.LevelWithSilent => {
    if (error || res.statusCode >= 500) {
      return "error";
    }
    if (res.statusCode >= 400) {
      return "warn";
    }
    return "info";
  },
  serializers: {
    req: (req: IncomingMessage & { id?: unknown; remoteAddress?: string }) => ({
      id: req.id,
      method: req.method,
      path: sanitizePath(req.url),
    }),
    res: (res: ServerResponse) => ({
      statusCode: res.statusCode,
    }),
    err: pino.stdSerializers.err,
  },
  customSuccessMessage: (req: IncomingMessage, res: ServerResponse) =>
    `${req.method ?? "UNKNOWN"} ${sanitizePath(req.url)} completed with ${res.statusCode}`,
  customErrorMessage: (req: IncomingMessage, res: ServerResponse) =>
    `${req.method ?? "UNKNOWN"} ${sanitizePath(req.url)} failed with ${res.statusCode}`,
});
