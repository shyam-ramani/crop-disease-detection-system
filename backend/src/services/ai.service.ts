import { env } from "../config/env.js";
import { logger } from "../config/logger.js";
import {
  type AiHealthStatus,
  type AiInferenceClient,
  type AiInferenceInput,
  type AiInferenceResult,
  createAiClient,
} from "../integrations/ai/index.js";

export interface AiServiceStatus {
  configuredProvider: "mock" | "fastapi";
  fallbackEnabled: boolean;
  health: AiHealthStatus;
}

export function extractLowConfidenceFlag(
  rawResponse: Record<string, unknown> | undefined,
): boolean {
  if (!rawResponse || typeof rawResponse !== "object") {
    return false;
  }
  const nested = rawResponse.disease_prediction;
  if (nested && typeof nested === "object" && "low_confidence" in nested) {
    return Boolean((nested as Record<string, unknown>).low_confidence);
  }
  return Boolean(rawResponse.low_confidence);
}

export async function runDiseaseInference(
  input: AiInferenceInput,
  client: AiInferenceClient = createAiClient(),
): Promise<AiInferenceResult> {
  const result =
    env.ENABLE_AI_RELIABILITY_V2 && typeof client.predictDiseaseV2 === "function"
      ? await client.predictDiseaseV2(input)
      : await client.predictDisease(input);
  logger.info(
    {
      requestId: input.requestId ?? null,
      inferenceSource: result.inferenceSource,
      modelName: result.modelName,
      modelVersion: result.modelVersion,
      cropName: input.cropName ?? null,
      predictedDisease: result.predictedDisease,
      lowConfidence: extractLowConfidenceFlag(result.rawResponse),
      processingTimeMs: result.processingTimeMs,
      isHealthy: result.isHealthy,
    },
    "AI disease inference completed",
  );
  return result;
}

export async function getAiServiceStatus(
  client: AiInferenceClient = createAiClient(),
): Promise<AiServiceStatus> {
  const health = await client.checkHealth();
  return {
    configuredProvider: env.AI_PROVIDER,
    fallbackEnabled: false,
    health,
  };
}
