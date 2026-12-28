import type { DiseaseSeverity } from "@prisma/client";
import { logger } from "../../config/logger.js";
import { AppError } from "../../errors/AppError.js";
import {
  type AiHealthStatus,
  type AiInferenceClient,
  type AiInferenceInput,
  type AiInferenceResult,
  type AiRecommendationPayload,
  fastApiCropResponseSchema,
  fastApiV2ResponseSchema,
} from "./ai.types.js";
import { isAcceptedResult } from "./prediction-decision.js";

export const SUPPORTED_AI_CROPS = new Set(["cotton", "groundnut", "tomato"]);

export function normalizeSupportedCrop(cropName?: string | null): string | null {
  const normalized = cropName?.trim().toLowerCase() ?? "";
  if (!normalized) {
    return null;
  }
  return SUPPORTED_AI_CROPS.has(normalized) ? normalized : null;
}

function formatLabel(raw: string): string {
  return raw
    .split(/[_\s-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
}

function inferSeverity(isHealthy: boolean, confidence: number): DiseaseSeverity {
  if (isHealthy) return "NONE";
  if (confidence >= 0.9) return "HIGH";
  if (confidence >= 0.7) return "MEDIUM";
  return "LOW";
}

function buildCropServiceRecommendations(
  cropLabel: string,
  diseaseLabel: string,
  isHealthy: boolean,
  lowConfidence: boolean,
): AiRecommendationPayload[] {
  if (lowConfidence) {
    return [
      {
        title: "Retake clear close-up leaf photo",
        category: "MONITORING",
        description: `Model confidence is low for ${cropLabel}. Capture another well-lit, focused image of the affected leaf before applying treatment.`,
        priority: "MEDIUM",
        isVerified: true,
        source: "FastAPI Inference Guidance",
      },
    ];
  }

  if (isHealthy) {
    return [
      {
        title: `Continue routine ${cropLabel.toLowerCase()} monitoring`,
        category: "MONITORING",
        description:
          "No visible disease symptoms were detected. Maintain balanced irrigation and inspect foliage weekly.",
        priority: "LOW",
        isVerified: true,
        source: "FastAPI Inference Guidance",
      },
    ];
  }

  return [
    {
      title: `Inspect field for ${diseaseLabel}`,
      category: "TREATMENT",
      description: `Isolate heavily affected ${cropLabel.toLowerCase()} plants if localized and consult a local agronomy extension officer for targeted treatment.`,
      priority: "HIGH",
      isVerified: true,
      source: "FastAPI Inference Guidance",
    },
    {
      title: "Reduce prolonged leaf wetness",
      category: "IRRIGATION",
      description:
        "Avoid overhead watering late in the day and ensure adequate spacing for canopy airflow.",
      priority: "MEDIUM",
      isVerified: true,
      source: "FastAPI Inference Guidance",
    },
  ];
}

export interface FastApiAiClientConfig {
  baseUrl: string;
  apiKey?: string;
  timeoutMs: number;
  circuitBreakerThreshold?: number;
  circuitResetMs?: number;
}

export class FastApiAiClient implements AiInferenceClient {
  public readonly source = "FASTAPI" as const;
  private readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly timeoutMs: number;
  private readonly circuitBreakerThreshold: number;
  private readonly circuitResetMs: number;
  private consecutiveFailures = 0;
  private circuitOpenUntilMs = 0;

  constructor(config: FastApiAiClientConfig) {
    this.baseUrl = config.baseUrl.replace(/\/+$/, "");
    this.apiKey = config.apiKey;
    this.timeoutMs = config.timeoutMs;
    this.circuitBreakerThreshold = config.circuitBreakerThreshold ?? 5;
    this.circuitResetMs = config.circuitResetMs ?? 30_000;
  }

  private recordFailure(): void {
    this.consecutiveFailures += 1;
    if (this.consecutiveFailures >= this.circuitBreakerThreshold) {
      this.circuitOpenUntilMs = Date.now() + this.circuitResetMs;
    }
  }

  private resetCircuit(): void {
    this.consecutiveFailures = 0;
    this.circuitOpenUntilMs = 0;
  }

  public async predictDiseaseV2(input: AiInferenceInput): Promise<AiInferenceResult> {
    if (Date.now() < this.circuitOpenUntilMs) {
      throw AppError.aiServiceUnavailable(
        "AI reliability service circuit breaker is open. Please try again shortly.",
      );
    }

    const normalizedCrop = normalizeSupportedCrop(input.cropName);
    if (!normalizedCrop) {
      throw AppError.badRequest(
        "Unsupported crop type. Supported crops for AI prediction are: cotton, groundnut.",
      );
    }

    if (!input.imageBuffer || input.imageBuffer.length === 0) {
      throw AppError.badRequest("Invalid image provided for AI inference.");
    }

    const start = Date.now();
    const formData = new FormData();
    const blob = new Blob([new Uint8Array(input.imageBuffer)], { type: input.mimeType });
    formData.append("file", blob, input.filename);

    const endpoint = `${this.baseUrl}/v2/predict/${normalizedCrop}`;
    const headers: Record<string, string> = {};
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }

    let response: Response;
    try {
      response = await fetch(endpoint, {
        method: "POST",
        headers,
        body: formData,
        signal: AbortSignal.timeout(this.timeoutMs),
      });
    } catch (error) {
      this.recordFailure();
      const isTimeout =
        error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError");
      if (isTimeout) {
        throw AppError.gatewayTimeout(
          "AI inference service timed out. Please try again later.",
          error,
        );
      }
      throw AppError.aiServiceUnavailable(
        "AI inference service is currently unavailable. Please try again later.",
        error,
      );
    }

    if (!response.ok) {
      if (response.status === 503 || response.status === 504) {
        this.recordFailure();
      }
      switch (response.status) {
        case 400:
          throw AppError.badRequest("Invalid image provided for AI inference.");
        case 413:
          throw AppError.payloadTooLarge(
            "Image exceeds the maximum file size accepted by the AI service.",
          );
        case 415:
          throw AppError.unsupportedMediaType(
            "Unsupported image format. Please upload a JPEG, PNG, or WebP image.",
          );
        case 503:
          throw AppError.aiServiceUnavailable(
            "AI reliability service is currently unavailable. Please try again later.",
          );
        case 504:
          throw AppError.gatewayTimeout("AI inference service timed out. Please try again later.");
        default:
          throw AppError.externalService("AI reliability service failed to process the image.");
      }
    }

    this.resetCircuit();

    let jsonBody: unknown;
    try {
      jsonBody = await response.json();
    } catch (error) {
      throw AppError.externalService("AI inference service returned an invalid response.", error);
    }

    const parsed = fastApiV2ResponseSchema.safeParse(jsonBody);
    if (!parsed.success) {
      throw AppError.externalService("AI inference service returned a malformed v2 response.");
    }

    const data = parsed.data;
    if (data.crop !== normalizedCrop) {
      throw AppError.externalService("AI inference service answered for another crop.");
    }
    if (data.gate_status === "INTERNAL_ERROR") {
      throw AppError.externalService(
        data.rejection_reason ?? "AI reliability pipeline encountered an internal error.",
      );
    }

    if (data.gate_status !== "ACCEPTED" || data.disease_prediction === null) {
      throw AppError.unprocessableEntity(
        data.rejection_reason ?? "Uploaded image was rejected by the AI reliability gate.",
        {
          gateStatus: data.gate_status,
          detectedCrop: data.detected_crop ?? null,
          requiresExpertReview: data.requires_expert_review,
        },
      );
    }

    const elapsedMs = Date.now() - start;
    const pred = data.disease_prediction;
    const cropLabel = formatLabel(data.crop);
    const classLabel = formatLabel(pred.predicted_class);
    const isHealthy = pred.predicted_class.toLowerCase().includes("healthy");
    const predictedDisease = `${cropLabel} - ${classLabel}`;
    const accepted = isAcceptedResult(jsonBody);

    return {
      predictedDisease: accepted ? predictedDisease : null,
      isHealthy: accepted ? isHealthy : null,
      confidence: pred.confidence,
      severity: null,
      modelName: data.model_versions.disease ?? `${data.crop}_efficientnet_b0`,
      // The AI service says which disease model answered. A fixed text here would hide a changed model.
      modelVersion: data.model_versions.disease ?? "unknown",
      inferenceSource: this.source,
      processingTimeMs: data.inference_time_ms > 0 ? Math.round(data.inference_time_ms) : elapsedMs,
      recommendations: buildCropServiceRecommendations(
        cropLabel,
        classLabel,
        isHealthy,
        pred.low_confidence,
      ),
      rawResponse: jsonBody as Record<string, unknown>,
      gateStatus: data.gate_status,
      detectedCrop: data.detected_crop ?? null,
      requiresExpertReview: data.requires_expert_review,
    };
  }

  public async predictDisease(input: AiInferenceInput): Promise<AiInferenceResult> {
    const normalizedCrop = normalizeSupportedCrop(input.cropName);
    if (!normalizedCrop) {
      throw AppError.badRequest(
        "Unsupported crop type. Supported crops for AI prediction are: cotton, groundnut, tomato (experimental).",
      );
    }

    if (!input.imageBuffer || input.imageBuffer.length === 0) {
      throw AppError.badRequest("Invalid image provided for AI inference.");
    }

    const start = Date.now();
    const formData = new FormData();
    const blob = new Blob([new Uint8Array(input.imageBuffer)], { type: input.mimeType });
    formData.append("file", blob, input.filename);

    const endpoint =
      normalizedCrop === "tomato"
        ? `${this.baseUrl}/experimental/predict/tomato`
        : `${this.baseUrl}/predict/${normalizedCrop}`;

    const headers: Record<string, string> = {};
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }

    let response: Response;
    try {
      response = await fetch(endpoint, {
        method: "POST",
        headers,
        body: formData,
        signal: AbortSignal.timeout(this.timeoutMs),
      });
    } catch (error) {
      const isTimeout =
        error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError");
      logger.error(
        {
          crop: normalizedCrop,
          endpoint,
          timeoutMs: this.timeoutMs,
          errorName: error instanceof Error ? error.name : "UnknownError",
        },
        isTimeout ? "FastAPI AI inference timed out" : "FastAPI AI inference service unavailable",
      );

      if (isTimeout) {
        throw AppError.gatewayTimeout(
          "AI inference service timed out. Please try again later.",
          error,
        );
      }
      throw AppError.aiServiceUnavailable(
        "AI inference service is currently unavailable. Please try again later.",
        error,
      );
    }

    if (!response.ok) {
      logger.warn(
        {
          crop: normalizedCrop,
          endpoint,
          upstreamStatus: response.status,
        },
        "FastAPI AI inference returned non-OK status",
      );

      switch (response.status) {
        case 400:
          throw AppError.badRequest("Invalid image provided for AI inference.");
        case 413:
          throw AppError.payloadTooLarge(
            "Image exceeds the maximum file size accepted by the AI service.",
          );
        case 415:
          throw AppError.unsupportedMediaType(
            "Unsupported image format. Please upload a JPEG, PNG, or WebP image.",
          );
        case 503:
          throw AppError.aiServiceUnavailable(
            "AI inference model is currently unavailable. Please try again later.",
          );
        case 504:
          throw AppError.gatewayTimeout("AI inference service timed out. Please try again later.");
        default:
          throw AppError.externalService(
            "AI inference service failed to process the image. Please try again.",
          );
      }
    }

    let jsonBody: unknown;
    try {
      jsonBody = await response.json();
    } catch (error) {
      logger.error({ crop: normalizedCrop, endpoint }, "FastAPI AI service returned invalid JSON");
      throw AppError.externalService("AI inference service returned an invalid response.", error);
    }

    const cropServiceParsed = fastApiCropResponseSchema.safeParse(jsonBody);
    if (!cropServiceParsed.success) {
      logger.error(
        {
          crop: normalizedCrop,
          endpoint,
          issues: cropServiceParsed.error.issues.map((i) => ({
            path: i.path.join("."),
            code: i.code,
          })),
        },
        "FastAPI AI service response failed schema validation",
      );
      throw AppError.externalService("AI inference service returned a malformed response.");
    }

    const data = cropServiceParsed.data;
    if (data.crop !== normalizedCrop) {
      logger.error(
        { crop: normalizedCrop, endpoint },
        "FastAPI AI service answered for another crop",
      );
      throw AppError.externalService("AI inference service answered for another crop.");
    }
    const elapsedMs = Date.now() - start;
    const cropLabel = formatLabel(data.crop);
    const classLabel = formatLabel(data.predicted_class);
    const isHealthy = data.predicted_class.toLowerCase().includes("healthy");
    const predictedDisease = `${cropLabel} - ${classLabel}`;
    const rawResponse = jsonBody as Record<string, unknown>;
    const isTomatoExperimental = normalizedCrop === "tomato";
    const accepted = isTomatoExperimental
      ? (rawResponse.prediction_status === "PREDICTED_PROVISIONAL" ||
          rawResponse.prediction_status === "REQUIRES_EXPERT_REVIEW") &&
        rawResponse.displayable_class === data.predicted_class
      : isAcceptedResult(rawResponse);

    return {
      predictedDisease: accepted ? predictedDisease : null,
      isHealthy: accepted ? isHealthy : null,
      confidence: data.confidence,
      severity: !isTomatoExperimental && accepted ? inferSeverity(isHealthy, data.confidence) : null,
      modelName: data.model_name,
      modelVersion: data.model_version ?? "unknown",
      inferenceSource: this.source,
      processingTimeMs: data.inference_time_ms > 0 ? Math.round(data.inference_time_ms) : elapsedMs,
      // Keep disease prediction strictly separated from treatment recommendations:
      // Tomato experimental predictions never auto-trigger pesticide/treatment advice.
      recommendations: isTomatoExperimental
        ? []
        : buildCropServiceRecommendations(
            cropLabel,
            classLabel,
            isHealthy,
            data.low_confidence,
          ),
      rawResponse,
      requiresExpertReview: isTomatoExperimental ? true : undefined,
    };
  }

  public async checkHealth(): Promise<AiHealthStatus> {
    try {
      const response = await fetch(`${this.baseUrl}/health`, {
        method: "GET",
        signal: AbortSignal.timeout(Math.min(this.timeoutMs, 3000)),
      });
      return {
        available: response.ok,
        provider: this.source,
        details: response.ok
          ? "FastAPI inference service is reachable"
          : `FastAPI health returned status ${response.status}`,
      };
    } catch {
      return {
        available: false,
        provider: this.source,
        details: "FastAPI inference service is unreachable",
      };
    }
  }
}
