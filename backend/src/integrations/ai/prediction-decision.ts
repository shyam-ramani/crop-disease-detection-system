import type { PredictionWithRelations } from "../../repositories/prediction.repository.js";

export const HELD_BACK_MESSAGE =
  "The photo does not give a reliable result. Take another sharp, well-lit photo of one leaf, or ask a local agriculture expert.";

/** The values of the AI service that explain why a result is held back. Any other value is not passed on. */
const HELD_BACK_STATUSES = [
  "LOW_CONFIDENCE",
  "AMBIGUOUS",
  "REVIEW_REQUIRED",
  "UNKNOWN",
];

/** Allowed statuses for the isolated experimental Tomato model. */
const TOMATO_STATUSES = [
  "PREDICTED_PROVISIONAL",
  "REQUIRES_EXPERT_REVIEW",
  "UNCERTAIN",
  "UNSUPPORTED_OR_UNKNOWN",
];

/** The only fields of a held-back AI answer that leave the backend. A new field stays inside until it is added here. */
const SAFE_FIELDS = [
  "success",
  "prediction_id",
  "crop",
  "model_name",
  "model_version",
  "inference_time_ms",
  "low_confidence",
  "decision_reasons",
  "quality_warnings",
  "crop_identity_checked",
  "requires_expert_review",
  "gate_status",
];

/** Extra fields allowed ONLY on isolated experimental Tomato responses. */
const TOMATO_SAFE_FIELDS = [
  ...SAFE_FIELDS,
  "experimental",
  "class_tier",
  "displayable_class",
  "confidence",
  "top_3",
  "disclaimer",
  "ood_detection_validated",
  "treatment_recommendation_allowed",
];

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

/**
 * The AI service decides whether a label may be shown. Only a clear "ACCEPTED" counts:
 * a missing, unknown or contradicting status holds the result back.
 */
export function isAcceptedResult(rawResponse: unknown): boolean {
  const raw = asRecord(rawResponse);
  // The optional V2 answer holds both values one level deeper.
  const nested = asRecord(raw.disease_prediction);
  const label = raw.predicted_class ?? nested.predicted_class;
  return (
    raw.prediction_status === "ACCEPTED" &&
    typeof label === "string" &&
    raw.displayable_class === label &&
    (raw.low_confidence ?? nested.low_confidence) === false
  );
}

/**
 * What the app may see. It also covers rows that were stored before this rule existed.
 * The database keeps the complete AI answer.
 */
export function toPublicPrediction(
  prediction: PredictionWithRelations,
  diseaseAdviceEnabled: boolean,
): PredictionWithRelations {
  // PENDING and FAILED rows hold no result, whatever else is stored in them.
  const rawEarly = asRecord(prediction.rawResponse);
  const isTomatoExperimental =
    rawEarly.crop === "tomato" &&
    rawEarly.experimental === true &&
    prediction.status === "COMPLETED";

  if (isTomatoExperimental) {
    const status = TOMATO_STATUSES.includes(rawEarly.prediction_status as string)
      ? (rawEarly.prediction_status as string)
      : "UNCERTAIN";
    const showDisease =
      (status === "PREDICTED_PROVISIONAL" || status === "REQUIRES_EXPERT_REVIEW") &&
      typeof rawEarly.displayable_class === "string";
    return {
      ...prediction,
      predictedDisease: showDisease ? prediction.predictedDisease : null,
      isHealthy: showDisease ? prediction.isHealthy : null,
      confidence: typeof rawEarly.confidence === "number" ? rawEarly.confidence : prediction.confidence,
      severity: null,
      severityAssessment: null,
      farmerExplanation: null,
      // Never auto-emit treatment recommendations for experimental Tomato.
      recommendations: [],
      rawResponse: {
        ...Object.fromEntries(
          Object.entries(rawEarly).filter(([key]) => TOMATO_SAFE_FIELDS.includes(key)),
        ),
        prediction_status: status,
        do_not_rely_on_prediction: true,
        advisory_message:
          typeof rawEarly.advisory_message === "string"
            ? rawEarly.advisory_message
            : "AI prediction is uncertain. Please request expert verification.",
      } as PredictionWithRelations["rawResponse"],
    };
  }

  if (
    prediction.status !== "COMPLETED" ||
    (prediction.inferenceSource === "FASTAPI" && !isAcceptedResult(prediction.rawResponse))
  ) {
    const raw = asRecord(prediction.rawResponse);
    return {
      ...prediction,
      predictedDisease: null,
      isHealthy: null,
      confidence: null,
      severity: null,
      severityAssessment: null,
      farmerExplanation: null,
      recommendations: [],
      rawResponse: {
        ...Object.fromEntries(Object.entries(raw).filter(([key]) => SAFE_FIELDS.includes(key))),
        // null: the answer has no usable status. "UNKNOWN" would claim that the model did not recognise the photo.
        prediction_status: HELD_BACK_STATUSES.includes(raw.prediction_status as string)
          ? raw.prediction_status
          : null,
        do_not_rely_on_prediction: true,
        advisory_message:
          typeof raw.advisory_message === "string" ? raw.advisory_message : HELD_BACK_MESSAGE,
      } as PredictionWithRelations["rawResponse"],
    };
  }

  if (diseaseAdviceEnabled) {
    return prediction;
  }
  // Texts from the disease table carry a source. No agriculture expert has approved them.
  const explanation = asRecord(prediction.farmerExplanation);
  return {
    ...prediction,
    recommendations: prediction.recommendations.filter((rec) => !rec.isVerified && !rec.source),
    farmerExplanation:
      explanation.verificationStatus === "UNAVAILABLE" ? prediction.farmerExplanation : null,
  };
}
