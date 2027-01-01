import cookieParser from "cookie-parser";
import cors from "cors";
import express, { type Express } from "express";
import type { RateLimitRequestHandler } from "express-rate-limit";
import helmet from "helmet";
import swaggerUi from "swagger-ui-express";
import { createCorsOptions } from "./config/cors.js";
import { env } from "./config/env.js";
import { httpLogger } from "./config/logger.js";
import { REQUEST_BODY_LIMIT } from "./constants/index.js";
import { createOpenApiSpec } from "./docs/openapi.js";
import { errorMiddleware } from "./middlewares/error.middleware.js";
import { notFoundMiddleware } from "./middlewares/not-found.middleware.js";
import { apiRateLimiter } from "./middlewares/rate-limit.middleware.js";
import { requestIdMiddleware } from "./middlewares/request-id.middleware.js";
import { apiRouter } from "./routes/index.js";
import { recordHttpRequestMetric } from "./services/metrics.service.js";

export interface CreateAppOptions {
  rateLimiter?: RateLimitRequestHandler;
  corsOrigins?: string[];
  enableDocs?: boolean;
}

export function createApp(options: CreateAppOptions = {}): Express {
  const app = express();

  if (env.TRUST_PROXY) {
    app.set("trust proxy", 1);
  }

  app.use(requestIdMiddleware);
  app.use((_req, res, next) => {
    const startNs = process.hrtime.bigint();
    res.on("finish", () => {
      const durationMs = Number(process.hrtime.bigint() - startNs) / 1_000_000;
      recordHttpRequestMetric(durationMs, res.statusCode);
    });
    next();
  });
  app.use(helmet());
  app.use(cors(createCorsOptions(options.corsOrigins)));
  app.use(httpLogger);
  app.use(express.json({ limit: REQUEST_BODY_LIMIT }));
  app.use(express.urlencoded({ extended: true, limit: REQUEST_BODY_LIMIT }));
  app.use(cookieParser());

  const shouldExposeDocs = options.enableDocs ?? !env.isProduction;
  if (shouldExposeDocs) {
    const openApiSpec = createOpenApiSpec();
    app.get("/api-docs.json", (_req, res) => {
      res.json(openApiSpec);
    });
    app.use("/api-docs", swaggerUi.serve, swaggerUi.setup(openApiSpec));
  }

  const limiter = options.rateLimiter ?? apiRateLimiter;
  app.use(env.API_PREFIX, limiter, apiRouter);

  app.use(notFoundMiddleware);
  app.use(errorMiddleware);

  return app;
}

export const app: Express = createApp();
