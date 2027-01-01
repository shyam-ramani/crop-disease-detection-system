import { type NextFunction, type Request, type Response, Router } from "express";
import { rateLimit } from "express-rate-limit";
import { env } from "../config/env.js";
import { createAdvisory } from "../controllers/advisory.controller.js";
import {
  createPrediction,
  deletePrediction,
  getAiStatus,
  getPredictionById,
  getSummary,
  listPredictions,
} from "../controllers/prediction.controller.js";
import { AppError } from "../errors/AppError.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  createPredictionBodySchema,
  listPredictionsQuerySchema,
  predictionIdParamsSchema,
} from "../validators/prediction.validator.js";

const predictionRouter = Router();

predictionRouter.use(authenticate);

predictionRouter.get("/ai-status", getAiStatus);
predictionRouter.get("/summary", getSummary);
predictionRouter.get("/", validateRequest({ query: listPredictionsQuerySchema }), listPredictions);
predictionRouter.post("/", validateRequest({ body: createPredictionBodySchema }), createPrediction);
predictionRouter.get(
  "/:id",
  validateRequest({ params: predictionIdParamsSchema }),
  getPredictionById,
);
predictionRouter.post(
  "/:id/advisory",
  // Switched off: the address does not exist, and nothing is counted or read.
  (_req: Request, _res: Response, next: NextFunction) =>
    next(env.AGENTIC_ADVISORY_ENABLED ? undefined : AppError.notFound("Resource not found")),
  rateLimit({
    windowMs: 60_000,
    limit: 6, // for each farmer, the same as in the AI service
    legacyHeaders: false,
    keyGenerator: (req) => req.user?.id ?? "",
    handler: (_req, _res, next) => next(AppError.tooManyRequests()),
  }),
  validateRequest({ params: predictionIdParamsSchema }),
  createAdvisory,
);
predictionRouter.delete(
  "/:id",
  validateRequest({ params: predictionIdParamsSchema }),
  deletePrediction,
);

export { predictionRouter };
