import type { Farm } from "@prisma/client";
import { env } from "../config/env.js";
import { AppError } from "../errors/AppError.js";
import { requestAdvisory } from "../integrations/advisory/advisory.client.js";
import type { AdvisoryPayload, AdvisoryStatus } from "../integrations/advisory/advisory.types.js";
import { HELD_BACK_MESSAGE, isAcceptedResult } from "../integrations/ai/prediction-decision.js";
import { findCropWithFarmById } from "../repositories/crop.repository.js";
import { findFarmById } from "../repositories/farm.repository.js";
import {
  findPredictionById,
  type PredictionWithRelations,
} from "../repositories/prediction.repository.js";
import type { AuthenticatedUser } from "../types/express.d.js";

export interface AdvisoryView {
  status: AdvisoryStatus;
  message: string;
  /** Always false in contract 2.0. As long as it is false, the answer holds no step. */
  farmerReleaseApproved: false;
}

const NO_STEPS_YET =
  "There is no approved advice for this result yet. Please ask a local agriculture expert.";
const UNCERTAIN_STATUSES = ["LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED"];
// Limits of contract 2.0. A free text that does not fit is left out, because it is shown only.
const SOIL_TYPE = /^\p{L}[\p{L}\p{M}\p{N} .'()/&-]{0,63}$/u;
const MODEL_VERSION = /^[A-Za-z0-9._@+-]{1,64}$/;

type Json = Record<string, unknown>;

function record(value: unknown): Json {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Json) : {};
}

function without(status: AdvisoryStatus, message: string): AdvisoryView {
  return { status, message, farmerReleaseApproved: false };
}

/** Values of the stored rows only. Null if the stored answer of the model is incomplete. */
export function buildAdvisoryPayload(
  userId: string,
  prediction: PredictionWithRelations,
  farm: Farm,
): AdvisoryPayload | null {
  const raw = record(prediction.rawResponse);
  const nested = record(raw.disease_prediction); // V2 keeps class and confidence one level deeper
  const disease = raw.predicted_class ?? nested.predicted_class;
  const confidence = raw.confidence ?? nested.confidence;
  // Not prediction.modelVersion: older V2 rows hold a fixed text there.
  const modelVersion = raw.model_version ?? record(raw.model_versions).disease;
  const soilType = farm.soilType?.trim();
  if (
    typeof raw.crop !== "string" ||
    typeof disease !== "string" ||
    typeof confidence !== "number" ||
    typeof modelVersion !== "string" ||
    !MODEL_VERSION.test(modelVersion)
  ) {
    return null;
  }
  return {
    prediction: {
      prediction_id: prediction.id,
      farmer_id: prediction.farmerId,
      farm_id: farm.id,
      predicted_at: (prediction.predictedAt ?? prediction.createdAt).toISOString(),
      crop: raw.crop,
      disease,
      confidence,
      status: "ACCEPTED",
      gate_status: typeof raw.gate_status === "string" ? raw.gate_status : null,
      low_confidence: false,
      requires_expert_review: raw.requires_expert_review !== false,
      invalidated: false,
      inference_source: "FASTAPI",
      model_version: modelVersion,
    },
    requester: { farmer_id: userId },
    // State, district, crop stage and soil test are not stored today. They are left out, never guessed.
    farm_context: {
      farm_id: farm.id,
      farmer_id: farm.ownerId,
      ...(soilType && SOIL_TYPE.test(soilType) ? { soil_type: soilType } : {}),
    },
    preferences: { language: "en", include_chemical_information: false },
    consent: { district_weather: false },
  };
}

/**
 * The browser sends only the ID of a prediction. Who owns it, what the model said and which farm it belongs to
 * come from the database, and all of it is checked before anything is signed.
 */
export async function getAdvisoryForPrediction(
  predictionId: string,
  requester: AuthenticatedUser,
  requestId: string,
): Promise<AdvisoryView> {
  if (!env.AGENTIC_ADVISORY_ENABLED) {
    throw AppError.notFound("Resource not found");
  }
  const prediction = await findPredictionById(predictionId);
  if (!prediction) {
    throw AppError.notFound("Prediction not found");
  }
  // Only the farmer. Agronomists and administrators may read a prediction, but not sign in the name of its owner.
  if (prediction.farmerId !== requester.id) {
    throw AppError.forbidden("You do not have permission to access this prediction");
  }

  if (prediction.status !== "COMPLETED" || prediction.inferenceSource !== "FASTAPI") {
    return without("NOT_ELIGIBLE", NO_STEPS_YET);
  }
  if (!isAcceptedResult(prediction.rawResponse)) {
    const raw = record(prediction.rawResponse);
    return without(
      UNCERTAIN_STATUSES.includes(raw.prediction_status as string)
        ? "EXPERT_REVIEW_REQUIRED"
        : "NOT_ELIGIBLE",
      typeof raw.advisory_message === "string" ? raw.advisory_message : HELD_BACK_MESSAGE,
    );
  }

  const farm = prediction.farmId ? await findFarmById(prediction.farmId) : null;
  if (!farm) {
    return without(
      "NOT_ELIGIBLE",
      "This photo is not linked to a farm, so there is no advice for it.",
    );
  }
  if (farm.ownerId !== requester.id) {
    throw AppError.forbidden("You do not have permission to access this farm");
  }
  const payload = buildAdvisoryPayload(requester.id, prediction, farm);
  if (!payload) {
    return without("NOT_ELIGIBLE", NO_STEPS_YET);
  }
  if (prediction.cropId) {
    const crop = await findCropWithFarmById(prediction.cropId);
    // The photo was checked with the model of another crop than the one on the field.
    if (
      crop?.farmId !== farm.id ||
      crop.cropName.trim().toLowerCase() !== payload.prediction.crop
    ) {
      return without(
        "NOT_ELIGIBLE",
        "The crop of this photo could not be matched with the crop of the field.",
      );
    }
  }

  const answer = await requestAdvisory(payload, requestId);
  // The text of a draft is written for the expert. The steps were already dropped with the schema.
  const forExpert = answer.status === "AVAILABLE" || answer.status === "DRAFT_FOR_EXPERT_REVIEW";
  return without(answer.status, forExpert ? NO_STEPS_YET : answer.message);
}
