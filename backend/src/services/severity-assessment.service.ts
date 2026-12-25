import type { CausalAgentType, DiseaseSeverity } from "@prisma/client";

export const INSUFFICIENT_SEVERITY_MESSAGE =
  "Severity cannot be reliably determined from the available information.";

export type FieldSpread = "SINGLE_LEAF" | "ISOLATED_PLANTS" | "PATCHY_AREA" | "WIDESPREAD";
export type SymptomProgression = "EARLY" | "MODERATE" | "ADVANCED";

export interface SeverityFieldEvidence {
  estimatedAffectedLeafPercent?: number;
  fieldSpread?: FieldSpread;
  symptomProgression?: SymptomProgression;
  systemicSymptomsObserved?: boolean;
}

export interface SeverityAssessmentInput {
  isHealthy: boolean;
  lowConfidence?: boolean;
  causalAgentType?: CausalAgentType | null;
  fieldEvidence?: SeverityFieldEvidence | null;
}

export type SeverityAssessmentStatus = "NOT_APPLICABLE_HEALTHY" | "ASSESSED" | "UNDETERMINED";

export interface SeverityAssessmentResult {
  status: SeverityAssessmentStatus;
  severity: DiseaseSeverity | null;
  canDetermineFieldSeverity: boolean;
  basis:
    | "AI_LOW_CONFIDENCE"
    | "CONFLICTING_FIELD_EVIDENCE"
    | "HEALTHY_LEAF_NO_SYMPTOMS"
    | "INSUFFICIENT_FIELD_EVIDENCE"
    | "FIELD_EVIDENCE_AND_SYMPTOMS";
  message: string;
  confidenceNote: string;
  evidenceSummary: {
    hasFieldEvidence: boolean;
    estimatedAffectedLeafPercent: number | null;
    fieldSpread: FieldSpread | null;
    symptomProgression: SymptomProgression | null;
    systemicSymptomsObserved: boolean;
  };
}

const CONFIDENCE_INDEPENDENCE_NOTE =
  "Model confidence reflects classification certainty only and is never used to compute disease severity.";

function hasSubstantiveFieldEvidence(evidence?: SeverityFieldEvidence | null): boolean {
  if (!evidence) {
    return false;
  }
  return (
    evidence.estimatedAffectedLeafPercent !== undefined ||
    evidence.fieldSpread !== undefined ||
    evidence.symptomProgression !== undefined ||
    evidence.systemicSymptomsObserved === true
  );
}

function buildEvidenceSummary(
  evidence?: SeverityFieldEvidence | null,
): SeverityAssessmentResult["evidenceSummary"] {
  return {
    hasFieldEvidence: hasSubstantiveFieldEvidence(evidence),
    estimatedAffectedLeafPercent: evidence?.estimatedAffectedLeafPercent ?? null,
    fieldSpread: evidence?.fieldSpread ?? null,
    symptomProgression: evidence?.symptomProgression ?? null,
    systemicSymptomsObserved: evidence?.systemicSymptomsObserved ?? false,
  };
}

function undeterminedResult(
  basis: SeverityAssessmentResult["basis"],
  evidence?: SeverityFieldEvidence | null,
): SeverityAssessmentResult {
  return {
    status: "UNDETERMINED",
    severity: null,
    canDetermineFieldSeverity: false,
    basis,
    message: INSUFFICIENT_SEVERITY_MESSAGE,
    confidenceNote: CONFIDENCE_INDEPENDENCE_NOTE,
    evidenceSummary: buildEvidenceSummary(evidence),
  };
}

function scoreFieldEvidence(
  evidence: SeverityFieldEvidence,
  causalAgentType?: CausalAgentType | null,
): DiseaseSeverity {
  let score = 0;

  if (evidence.estimatedAffectedLeafPercent !== undefined) {
    if (evidence.estimatedAffectedLeafPercent >= 60) {
      score += 3;
    } else if (evidence.estimatedAffectedLeafPercent >= 25) {
      score += 2;
    } else if (evidence.estimatedAffectedLeafPercent > 0) {
      score += 1;
    }
  }

  if (evidence.fieldSpread === "WIDESPREAD") {
    score += 3;
  } else if (evidence.fieldSpread === "PATCHY_AREA") {
    score += 2;
  } else if (evidence.fieldSpread === "ISOLATED_PLANTS" || evidence.fieldSpread === "SINGLE_LEAF") {
    score += 1;
  }

  if (evidence.symptomProgression === "ADVANCED") {
    score += 2;
  } else if (evidence.symptomProgression === "MODERATE") {
    score += 1;
  }

  if (evidence.systemicSymptomsObserved) {
    score += 2;
  }

  if (causalAgentType === "VIRAL" && evidence.fieldSpread === "WIDESPREAD") {
    score += 1;
  }

  if (score >= 7) return "CRITICAL";
  if (score >= 5) return "HIGH";
  if (score >= 3) return "MEDIUM";
  return "LOW";
}

/**
 * Assesses disease severity exclusively from disease pathology context and
 * reported field/symptom observations — never from AI softmax confidence.
 */
export function assessDiseaseSeverity(input: SeverityAssessmentInput): SeverityAssessmentResult {
  if (input.lowConfidence) {
    return undeterminedResult("AI_LOW_CONFIDENCE", input.fieldEvidence);
  }

  const evidence = input.fieldEvidence ?? null;
  const hasEvidence = hasSubstantiveFieldEvidence(evidence);

  if (input.isHealthy) {
    const conflictsWithHealthy =
      Boolean(evidence?.systemicSymptomsObserved) ||
      (evidence?.estimatedAffectedLeafPercent !== undefined &&
        evidence.estimatedAffectedLeafPercent > 5);

    if (conflictsWithHealthy) {
      return undeterminedResult("CONFLICTING_FIELD_EVIDENCE", evidence);
    }

    return {
      status: "NOT_APPLICABLE_HEALTHY",
      severity: "NONE",
      canDetermineFieldSeverity: false,
      basis: "HEALTHY_LEAF_NO_SYMPTOMS",
      message:
        "No visible disease symptoms were detected on the submitted leaf image; continue periodic multi-plant field scouting.",
      confidenceNote: CONFIDENCE_INDEPENDENCE_NOTE,
      evidenceSummary: buildEvidenceSummary(evidence),
    };
  }

  if (!hasEvidence || !evidence) {
    return undeterminedResult("INSUFFICIENT_FIELD_EVIDENCE", evidence);
  }

  const assessedSeverity = scoreFieldEvidence(evidence, input.causalAgentType);
  const canDetermineFieldSeverity =
    evidence.fieldSpread !== undefined && evidence.fieldSpread !== "SINGLE_LEAF";

  return {
    status: "ASSESSED",
    severity: assessedSeverity,
    canDetermineFieldSeverity,
    basis: "FIELD_EVIDENCE_AND_SYMPTOMS",
    message: canDetermineFieldSeverity
      ? `Severity (${assessedSeverity}) assessed from farmer-reported field spread and lesion evidence; verify across additional rows.`
      : `Leaf-level severity (${assessedSeverity}) assessed from reported symptom evidence; field-wide severity requires inspecting multiple plants across the plot.`,
    confidenceNote: CONFIDENCE_INDEPENDENCE_NOTE,
    evidenceSummary: buildEvidenceSummary(evidence),
  };
}
