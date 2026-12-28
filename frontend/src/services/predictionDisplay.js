const HELD_BACK_MESSAGE =
  "The photo does not give a reliable result. Take another sharp, well-lit photo of one leaf, or ask a local agriculture expert.";
// The words for the values of the AI service (prediction_status) and of the backend (status). No value is invented here.
const HELD_BACK_BADGES = {
  LOW_CONFIDENCE: "Uncertain",
  AMBIGUOUS: "Uncertain",
  REVIEW_REQUIRED: "Needs expert review",
  UNKNOWN: "Not recognised",
  PREDICTED_PROVISIONAL: "Provisional (Experimental)",
  REQUIRES_EXPERT_REVIEW: "Needs expert review",
  UNCERTAIN: "Uncertain",
  UNSUPPORTED_OR_UNKNOWN: "Unsupported / Unknown",
};
const UNFINISHED = {
  FAILED: { title: "Check failed", badge: "Failed", message: "The photo could not be checked. Please try again." },
  PENDING: { title: "Not finished", badge: "In progress", message: "The photo has not been checked yet." },
};
const CROP_NOTE = "We did not check that the photo shows the selected crop.";

/**
 * The only place that decides whether a disease name may be shown. Everything except
 * a clear "ACCEPTED" of the AI service is held back, also a missing or unknown status.
 */
export function describePrediction(prediction) {
  const raw = prediction?.rawResponse ?? {};
  const name = prediction?.predictedDisease;
  const isMock = prediction?.inferenceSource === "MOCK";
  const unfinished = UNFINISHED[prediction?.status];

  // Experimental Tomato path: NEVER display a green success badge or confirmed diagnosis.
  if (!unfinished && raw.crop === "tomato" && raw.experimental === true) {
    const status = raw.prediction_status;
    const isUnsupported = status === "UNSUPPORTED_OR_UNKNOWN";
    const isUncertain = status === "UNCERTAIN";
    const canShowName =
      !isUnsupported &&
      !isUncertain &&
      typeof raw.displayable_class === "string" &&
      Boolean(name);
    const pct =
      !isUnsupported && typeof (raw.confidence ?? prediction?.confidence) === "number"
        ? Math.round((raw.confidence ?? prediction.confidence) * 100)
        : null;
    return {
      held: true,
      experimental: true,
      title: canShowName
        ? `Tomato (Experimental): ${name}`
        : isUnsupported
          ? "Unsupported or unknown input"
          : "Tomato — Uncertain Result",
      badge: HELD_BACK_BADGES[status] ?? "Needs expert review",
      variant: isUnsupported || isUncertain ? "neutral" : "warning",
      message:
        raw.advisory_message ||
        "AI prediction is uncertain. Please request expert verification.",
      disclaimer: raw.disclaimer || null,
      confidencePercent: pct,
      alternatives: isUnsupported ? [] : Array.isArray(raw.top_3) ? raw.top_3 : [],
      cropNote: CROP_NOTE,
      severity: "Unavailable",
    };
  }

  const accepted =
    Boolean(name) &&
    !unfinished &&
    (isMock || (raw.prediction_status === "ACCEPTED" && raw.low_confidence === false));

  if (!accepted) {
    return {
      held: true,
      title: unfinished?.title ?? "No reliable result",
      badge: unfinished?.badge ?? HELD_BACK_BADGES[raw.prediction_status] ?? "Result held back",
      variant: "neutral",
      message: unfinished?.message ?? (raw.advisory_message || HELD_BACK_MESSAGE),
      confidencePercent: null,
      alternatives: [],
      cropNote: null,
      severity: "Unavailable",
    };
  }

  return {
    held: false,
    title: `${isMock ? "TEST DATA" : "Possible"}: ${name}`,
    badge: prediction.isHealthy ? "Healthy" : "Possible Disease",
    variant: prediction.isHealthy ? "success" : "danger",
    message: null,
    confidencePercent: Math.round((prediction.confidence ?? 0) * 100),
    alternatives: Array.isArray(raw.top_3) ? raw.top_3 : [],
    cropNote: raw.crop_identity_checked === true ? null : CROP_NOTE,
    severity: prediction.severity ?? "Unavailable",
  };
}
