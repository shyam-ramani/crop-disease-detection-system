import { z } from "zod";

/** What the backend needs of contract 2.0. Fields that are not named here are dropped, among them every step. */
export const advisoryResponseSchema = z.object({
  schema_version: z.literal("2.0"),
  advisory_id: z.string().min(1).max(100),
  prediction_id: z.string(),
  status: z.enum([
    "AVAILABLE",
    "DRAFT_FOR_EXPERT_REVIEW",
    "INSUFFICIENT_EVIDENCE",
    "EXPERT_REVIEW_REQUIRED",
    "NOT_ELIGIBLE",
  ]),
  message: z.string().min(1).max(2000),
  crop: z.enum(["cotton", "groundnut"]),
  model_version: z.string().nullable(),
  // Contract 2.0 knows only these values. An answer that claims more is refused, not shown.
  farmer_release_approved: z.literal(false),
  diagnosis_confirmed: z.literal(false),
  model_prediction_unchanged: z.literal(true),
});

export type AdvisoryAnswer = z.infer<typeof advisoryResponseSchema>;
export type AdvisoryStatus = AdvisoryAnswer["status"];

export interface AdvisoryPayload {
  prediction: {
    prediction_id: string;
    farmer_id: string;
    farm_id: string;
    predicted_at: string;
    crop: string;
    disease: string;
    confidence: number;
    status: "ACCEPTED";
    gate_status: string | null;
    low_confidence: false;
    requires_expert_review: boolean;
    invalidated: false;
    inference_source: "FASTAPI";
    model_version: string;
  };
  requester: { farmer_id: string };
  farm_context: { farm_id: string; farmer_id: string; soil_type?: string };
  preferences: { language: "en"; include_chemical_information: false };
  consent: { district_weather: false };
}
