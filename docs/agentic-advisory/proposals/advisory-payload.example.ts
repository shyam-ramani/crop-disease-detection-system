// Example for Member 2. Not part of the backend, not compiled there, and not reviewed by Member 2.
// Turns database rows into the request of the advisory. Tested with Node against the schema of the AI service on 2026-12-27.
// The rows must already be loaded with an owner check: see docs/agentic-advisory/16_MEMBER2_FINAL_INTEGRATION_CHECKLIST.md.

type Json = Record<string, unknown>;
const record = (value: unknown): Json => (value && typeof value === "object" && !Array.isArray(value) ? (value as Json) : {});

export interface PredictionRow {
  id: string; farmerId: string; farmId: string | null; status: string; inferenceSource: string;
  predictedAt: Date | null; createdAt: Date; rawResponse: unknown;
}
export interface FarmRow { id: string; ownerId: string; soilType: string | null }

export function advisoryPayload(userId: string, prediction: PredictionRow, farm: FarmRow, language: "en" | "gu", weatherConsent: boolean): Json {
  const raw = record(prediction.rawResponse);
  const nested = record(raw.disease_prediction); // V2 keeps the class and the confidence one level deeper
  return {
    prediction: {
      prediction_id: prediction.id,
      farmer_id: prediction.farmerId,
      farm_id: prediction.farmId,
      predicted_at: (prediction.predictedAt ?? prediction.createdAt).toISOString(),
      crop: raw.crop, // the crop that the model was asked about
      disease: raw.predicted_class ?? nested.predicted_class ?? null, // never prediction.predictedDisease, a display name
      confidence: raw.confidence ?? nested.confidence ?? null,
      status: raw.prediction_status ?? null,
      gate_status: raw.gate_status ?? null,
      low_confidence: (raw.low_confidence ?? nested.low_confidence) !== false, // missing counts as uncertain
      requires_expert_review: raw.requires_expert_review !== false,
      invalidated: prediction.status !== "COMPLETED",
      inference_source: prediction.inferenceSource,
      // Not prediction.modelVersion: the backend writes a fixed text there today.
      model_version: raw.model_version ?? record(raw.model_versions).disease ?? null,
    },
    requester: { farmer_id: userId }, // from the login, never from the request
    farm_context: {
      farm_id: farm.id,
      farmer_id: farm.ownerId,
      ...(farm.soilType ? { soil_type: farm.soilType } : {}),
      // state, district, crop_stage, soil_measurements: not stored today. Never work them out from the coordinates.
    },
    preferences: { language },
    consent: { district_weather: weatherConsent },
  };
}
