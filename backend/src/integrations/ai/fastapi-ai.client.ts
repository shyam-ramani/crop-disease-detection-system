import { AppError } from "../../errors/AppError.js";
import {
  type AiHealthStatus,
  type AiInferenceClient,
  type AiInferenceInput,
  aiInferenceResponseSchema,
  type AiInferenceResult,
} from "./ai.types.js";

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

    if (input.cropName) {
      formData.append("crop_name", input.cropName);
    }

    const headers: Record<string, string> = {};
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }

    let response: Response;
    try {
      response = await fetch(`${this.baseUrl}/predict`, {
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

    const parsed = aiInferenceResponseSchema.safeParse(jsonBody);
    if (!parsed.success) {
      throw AppError.externalService("AI inference service response failed contract validation");
    }

    const elapsedMs = Date.now() - start;
    const data = parsed.data;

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
      rawResponse:
        typeof jsonBody === "object" && jsonBody !== null
          ? (jsonBody as Record<string, unknown>)
          : {},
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
