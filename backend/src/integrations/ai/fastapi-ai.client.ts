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

const RETRYABLE_UPSTREAM_STATUSES = new Set([502, 503, 504]);
const REQUEST_ID_SAFE_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;

const RETRYABLE_UPSTREAM_STATUSES = new Set([502, 503, 504]);
const REQUEST_ID_SAFE_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;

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

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function sanitizeCorrelationId(requestId?: string | null): string | undefined {
  if (!requestId) {
    return undefined;
  }
  const trimmed = requestId.trim();
  return REQUEST_ID_SAFE_PATTERN.test(trimmed) ? trimmed : undefined;
}

export interface FastApiAiClientConfig {
  baseUrl: string;
  apiKey?: string;
  timeoutMs: number;
  maxRetries?: number;
  retryBaseDelayMs?: number;
  circuitBreakerThreshold?: number;
  circuitResetMs?: number;
}

export class FastApiAiClient implements AiInferenceClient {
  public readonly source = "FASTAPI" as const;
  private readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly timeoutMs: number;
  private readonly maxRetries: number;
  private readonly retryBaseDelayMs: number;
  private readonly circuitBreakerThreshold: number;
  private readonly circuitResetMs: number;
  private consecutiveFailures = 0;
  private circuitOpenUntilMs = 0;

  constructor(config: FastApiAiClientConfig) {
    this.baseUrl = config.baseUrl.replace(/\/+$/, "");
    this.apiKey = config.apiKey;
    this.timeoutMs = config.timeoutMs;
    this.maxRetries = Math.max(0, config.maxRetries ?? 0);
    this.retryBaseDelayMs = Math.max(10, config.retryBaseDelayMs ?? 200);
    this.circuitBreakerThreshold = config.circuitBreakerThreshold ?? 5;
    this.circuitResetMs = config.circuitResetMs ?? 30_000;
  }

  private assertCircuitClosed(): void {
    if (Date.now() < this.circuitOpenUntilMs) {
      throw AppError.aiServiceUnavailable(
        "AI service circuit breaker is temporarily open. Please try again shortly.",
      );
    }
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

  private buildHeaders(requestId?: string | null): Record<string, string> {
    const headers: Record<string, string> = {};
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }
    const safeRequestId = sanitizeCorrelationId(requestId);
    if (safeRequestId) {
      headers["X-Request-ID"] = safeRequestId;
    }
    return headers;
  }

  private buildFormData(input: AiInferenceInput): FormData {
    const formData = new FormData();
    const blob = new Blob([new Uint8Array(input.imageBuffer)], { type: input.mimeType });
    formData.append("file", blob, input.filename);
    return formData;
  }

  private validateInferenceInput(input: AiInferenceInput): string {
    const normalizedCrop = normalizeSupportedCrop(input.cropName);
    if (!normalizedCrop) {
      throw AppError.badRequest(
        "Unsupported crop type. Supported crops for AI prediction are: cotton, groundnut, tomato (experimental).",
      );
    }
    if (!input.imageBuffer || input.imageBuffer.length === 0) {
      throw AppError.badRequest("Invalid image provided for AI inference.");
    }
    return normalizedCrop;
  }

  /**
   * Executes a multipart POST against FastAPI within a shared timeout budget
   * using bounded exponential backoff + jitter for transient upstream errors.
   */
  private async postImageWithRetry(
    endpoint: string,
    normalizedCrop: string,
    input: AiInferenceInput,
  ): Promise<Response> {
    const deadlineMs = Date.now() + this.timeoutMs;
    const headers = this.buildHeaders(input.requestId);

    for (let attempt = 0; attempt <= this.maxRetries; attempt += 1) {
      const remainingMs = deadlineMs - Date.now();
      if (remainingMs <= 0) {
        this.recordFailure();
        throw AppError.gatewayTimeout("AI inference service timed out. Please try again later.");
      }

      let response: Response;
      try {
        response = await fetch(endpoint, {
          method: "POST",
          headers,
          body: this.buildFormData(input),
          signal: AbortSignal.timeout(remainingMs),
        });
      } catch (error) {
        const isTimeout =
          error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError");
        if (!isTimeout && attempt < this.maxRetries) {
          const jitterFactor = 0.75 + Math.random() * 0.5;
          const backoffMs = Math.min(
            Math.round(this.retryBaseDelayMs * 2 ** attempt * jitterFactor),
            Math.max(10, deadlineMs - Date.now() - 50),
          );
          if (backoffMs > 0 && deadlineMs - Date.now() > backoffMs + 50) {
            await sleep(backoffMs);
            continue;
          }
        }

        this.recordFailure();
        logger.error(
          {
            crop: normalizedCrop,
            endpoint,
            attempt,
            requestId: sanitizeCorrelationId(input.requestId) ?? null,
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

      if (
        RETRYABLE_UPSTREAM_STATUSES.has(response.status) &&
        response.status !== 504 &&
        attempt < this.maxRetries
      ) {
        const jitterFactor = 0.75 + Math.random() * 0.5;
        const backoffMs = Math.round(this.retryBaseDelayMs * 2 ** attempt * jitterFactor);
        if (deadlineMs - Date.now() > backoffMs + 50) {
          await sleep(backoffMs);
          continue;
        }
      }

      return response;
    }

    this.recordFailure();
    throw AppError.aiServiceUnavailable(
      "AI inference service is currently unavailable. Please try again later.",
    );
  }

  private mapErrorResponseStatus(status: number, endpoint: string, crop: string): never {
    if (status === 502 || status === 503 || status === 504) {
      this.recordFailure();
    }

    logger.warn(
      { crop, endpoint, upstreamStatus: status },
      "FastAPI AI inference returned non-OK status",
    );

    switch (status) {
      case 400:
        throw AppError.badRequest("Invalid image provided for AI inference.");
      case 401:
      case 403:
        throw AppError.externalService(
          "AI service authentication failed. Verify AI_SERVICE_API_KEY configuration.",
        );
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
          "AI inference service is currently unavailable. Please try again later.",
        );
      case 504:
        throw AppError.gatewayTimeout("AI inference service timed out. Please try again later.");
      default:
        throw AppError.externalService("AI inference service failed to process the image.");
    }
  }

  public async predictDiseaseV2(input: AiInferenceInput): Promise<AiInferenceResult> {
    this.assertCircuitClosed();
    const normalizedCrop = this.validateInferenceInput(input);
    if (normalizedCrop === "tomato") {
      throw AppError.badRequest(
        "Tomato experimental inference is not supported on the V2 reliability endpoint. Use /experimental/predict/tomato.",
      );
    }

    const start = Date.now();
    const endpoint = `${this.baseUrl}/v2/predict/${normalizedCrop}`;

    const response = await this.postImageWithRetry(endpoint, normalizedCrop, input);
    if (!response.ok) {
      this.mapErrorResponseStatus(response.status, endpoint, normalizedCrop);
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
    this.assertCircuitClosed();
    const normalizedCrop = this.validateInferenceInput(input);
    const start = Date.now();
    const endpoint =
      normalizedCrop === "tomato"
        ? `${this.baseUrl}/experimental/predict/tomato`
        : `${this.baseUrl}/predict/${normalizedCrop}`;

    const response = await this.postImageWithRetry(endpoint, normalizedCrop, input);
    if (!response.ok) {
      this.mapErrorResponseStatus(response.status, endpoint, normalizedCrop);
    }

    this.resetCircuit();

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
        headers: this.buildHeaders(),
        signal: AbortSignal.timeout(Math.min(this.timeoutMs, 3000)),
      });

      if (!response.ok) {
        return {
          available: false,
          provider: this.source,
          details: `FastAPI health returned status ${response.status}`,
        };
      }

      try {
        const body = (await response.json()) as {
          status?: string;
          available_crops?: unknown[];
        };
        if (body.status === "unhealthy") {
          return {
            available: false,
            provider: this.source,
            details: "FastAPI reported unhealthy model state (no crop models loaded)",
          };
        }
        if (body.status === "degraded") {
          return {
            available: true,
            provider: this.source,
            details: "FastAPI is reachable in degraded state (partial models loaded)",
          };
        }
      } catch {
        // Basic HTTP 200 without JSON body still confirms reachability.
      }

      return {
        available: true,
        provider: this.source,
        details: "FastAPI inference service is reachable",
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
