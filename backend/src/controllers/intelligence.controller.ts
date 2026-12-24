import type { Request, Response } from "express";
import { HTTP_STATUS } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { getValidated } from "../middlewares/validate.middleware.js";
import {
  assessDiagnosisIntelligence,
  getDiseaseKnowledgeCatalog,
  getDiseaseKnowledgeDetail,
} from "../services/agricultural-intelligence.service.js";
import { sendPaginated, sendSuccess } from "../utils/api-response.js";
import type {
  AssessIntelligenceInput,
  DiseaseLookupParams,
  DiseaseLookupQuery,
  ListDiseaseKnowledgeQuery,
} from "../validators/intelligence.validator.js";

export async function listDiseases(req: Request, res: Response): Promise<void> {
  const { query } = getValidated<unknown, ListDiseaseKnowledgeQuery>(req);
  const result = await getDiseaseKnowledgeCatalog(query ?? {});
  sendPaginated(
    res,
    HTTP_STATUS.OK,
    "Disease knowledge catalog fetched successfully",
    result.items,
    result.meta,
  );
}

export async function getDiseaseByKey(req: Request, res: Response): Promise<void> {
  const { params, query } = getValidated<unknown, DiseaseLookupQuery, DiseaseLookupParams>(req);
  if (!params) {
    throw AppError.badRequest("Crop and disease key parameters are required");
  }

  const result = await getDiseaseKnowledgeDetail(params.crop, params.diseaseKey, query?.region);
  sendSuccess(res, HTTP_STATUS.OK, "Disease knowledge entry fetched successfully", result);
}

export async function assessIntelligence(req: Request, res: Response): Promise<void> {
  const { body } = getValidated<AssessIntelligenceInput>(req);
  if (!body) {
    throw AppError.badRequest("Intelligence assessment payload is required");
  }

  const result = await assessDiagnosisIntelligence({
    crop: body.crop,
    predictedDisease: body.predictedDisease,
    isHealthy: body.isHealthy,
    confidence: body.confidence,
    lowConfidence: body.lowConfidence,
    region: body.region,
    fieldEvidence: body.fieldEvidence,
  });

  sendSuccess(res, HTTP_STATUS.OK, "Agricultural intelligence assessment completed", result);
}
