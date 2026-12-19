import { Router } from "express";
import {
  createPrediction,
  deletePrediction,
  getAiStatus,
  getPredictionById,
  getSummary,
  listPredictions,
} from "../controllers/prediction.controller.js";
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
predictionRouter.delete(
  "/:id",
  validateRequest({ params: predictionIdParamsSchema }),
  deletePrediction,
);

export { predictionRouter };
