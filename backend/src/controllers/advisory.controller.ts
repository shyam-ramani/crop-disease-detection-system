import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import { getAdvisoryForPrediction } from "../services/advisory.service.js";
import { sendSuccess } from "../utils/api-response.js";
import type { PredictionIdParams } from "../validators/prediction.validator.js";

/** Reads nothing but the ID from the browser. A body is ignored. */
export async function createAdvisory(req: Request, res: Response): Promise<void> {
  if (!req.user) {
    throw AppError.unauthorized("Authentication required");
  }
  const { params } = getValidated<unknown, unknown, PredictionIdParams>(req);
  if (!params) {
    throw AppError.badRequest("Prediction ID parameter is required");
  }
  const advisory = await getAdvisoryForPrediction(params.id, req.user, req.requestId ?? "unknown");
  sendSuccess(res, HTTP_STATUS.OK, "Advisory checked", { advisory });
}
