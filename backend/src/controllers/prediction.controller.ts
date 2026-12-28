import type { Request, Response } from "express";
import { env } from "../config/env.js";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { toPublicPrediction } from "../integrations/ai/prediction-decision.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  createDiseasePrediction,
  deletePredictionForUser,
  getInferenceStatus,
  getPredictionByIdForUser,
  getPredictionSummary,
  listPredictionHistory,
} from "../services/prediction.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  CreatePredictionInput,
  ListPredictionsQuery,
  PredictionIdParams,
} from "../validators/prediction.validator.js";

export async function getAiStatus(_req: Request, res: Response): Promise<void> {
  const status = await getInferenceStatus();
  sendSuccess(res, HTTP_STATUS.OK, "AI inference status fetched successfully", status);
}

export async function getSummary(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const summary = await getPredictionSummary(req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Prediction summary fetched successfully", { summary });
}

export async function createPrediction(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { body } = getValidated<CreatePredictionInput>(req);
  if (!body) {
    throw AppError.badRequest("Prediction payload is required");
  }

  const headerIdempotencyKey = req.header("idempotency-key")?.trim();
  const prediction = await createDiseasePrediction(req.user, body, undefined, {
    requestId: req.requestId,
    idempotencyKey: headerIdempotencyKey,
  });
  sendSuccess(res, HTTP_STATUS.CREATED, "Disease prediction completed successfully", {
    prediction: toPublicPrediction(prediction, env.ENABLE_BACKEND_DISEASE_ADVICE),
  });
}

export async function listPredictions(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { query } = getValidated<unknown, ListPredictionsQuery>(req);
  const result = await listPredictionHistory(req.user, query ?? {});
  sendPaginated(
    res,
    HTTP_STATUS.OK,
    "Prediction history fetched successfully",
    result.items.map((item) => toPublicPrediction(item, env.ENABLE_BACKEND_DISEASE_ADVICE)),
    result.meta,
  );
}

export async function getPredictionById(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, PredictionIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Prediction ID parameter is required");
  }

  const prediction = await getPredictionByIdForUser(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Prediction fetched successfully", {
    prediction: toPublicPrediction(prediction, env.ENABLE_BACKEND_DISEASE_ADVICE),
  });
}

export async function deletePrediction(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }

  const { params } = getValidated<unknown, unknown, PredictionIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Prediction ID parameter is required");
  }

  await deletePredictionForUser(params.id, req.user);
  sendSuccess(res, HTTP_STATUS.OK, "Prediction deleted successfully", null);
}
