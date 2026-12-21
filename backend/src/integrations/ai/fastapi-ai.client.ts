import type { DiseaseSeverity } from "@prisma/client";
import { AppError } from "../../errors/AppError.js";
import {
  type AiHealthStatus,
  type AiInferenceClient,
  type AiInferenceInput,
  aiInferenceResponseSchema,
  type AiInferenceResult,
  type AiRecommendationPayload,
  fastApiCropResponseSchema,
} from "./ai.types.js";

const CROP_SPECIFIC_ROUTES = new Set(["cotton", "groundnut"]);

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
}

export class FastApiAiClient implements AiInferenceClient {
  public readonly source = "FASTAPI" as const;
  private readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly timeoutMs: number;

  constructor(config: FastApiAiClientConfig) {
    this.baseUrl = config.baseUrl.replace(/\/+$/, "");
    this.apiKey = config.apiKey;
    this.timeoutMs = config.timeoutMs;
  }

  public async predictDisease(input: AiInferenceInput): Promise<AiInferenceResult> {
    const start = Date.now();
    const formData = new FormData();
    const blob = new Blob([new Uint8Array(input.imageBuffer)], { type: input.mimeType });
    formData.append("file", blob, input.filename);

    const normalizedCrop = input.cropName?.trim().toLowerCase() ?? "";
    const usesCropRoute = CROP_SPECIFIC_ROUTES.has(normalizedCrop);
    const endpoint = usesCropRoute
      ? `${this.baseUrl}/predict/${normalizedCrop}`
      : `${this.baseUrl}/predict`;

    if (input.cropName && !usesCropRoute) {
      formData.append("crop_name", input.cropName);
    }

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
      throw AppError.externalService("AI inference service is unreachable or timed out", error);
    }

    if (!response.ok) {
      throw AppError.externalService(
        `AI inference service responded with status ${response.status}`,
      );
    }

    let jsonBody: unknown;
    try {
      jsonBody = await response.json();
    } catch (error) {
      throw AppError.externalService("AI inference service returned invalid JSON", error);
    }

    const rawResponse =
      typeof jsonBody === "object" && jsonBody !== null
        ? (jsonBody as Record<string, unknown>)
        : {};
    const elapsedMs = Date.now() - start;

    const unifiedParsed = aiInferenceResponseSchema.safeParse(jsonBody);
    if (unifiedParsed.success) {
      const data = unifiedParsed.data;
      return {
        predictedDisease: data.predictedDisease,
        isHealthy: data.isHealthy,
        confidence: data.confidence,
        severity: data.severity,
        modelName: data.modelName,
        modelVersion: data.modelVersion,
        inferenceSource: this.source,
        processingTimeMs: data.processingTimeMs > 0 ? data.processingTimeMs : elapsedMs,
        recommendations: data.recommendations,
        rawResponse,
      };
    }

    const cropServiceParsed = fastApiCropResponseSchema.safeParse(jsonBody);
    if (cropServiceParsed.success) {
      const data = cropServiceParsed.data;
      const cropLabel = formatLabel(data.crop);
      const classLabel = formatLabel(data.predicted_class);
      const isHealthy = data.predicted_class.toLowerCase().includes("healthy");
      const predictedDisease = `${cropLabel} - ${classLabel}`;

      return {
        predictedDisease,
        isHealthy,
        confidence: data.confidence,
        severity: inferSeverity(isHealthy, data.confidence),
        modelName: data.model_name,
        modelVersion: "1.0.0",
        inferenceSource: this.source,
        processingTimeMs:
          data.inference_time_ms > 0 ? Math.round(data.inference_time_ms) : elapsedMs,
        recommendations: buildCropServiceRecommendations(
          cropLabel,
          classLabel,
          isHealthy,
          data.low_confidence,
        ),
        rawResponse,
      };
    }

    throw AppError.externalService("AI inference service response failed contract validation");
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
