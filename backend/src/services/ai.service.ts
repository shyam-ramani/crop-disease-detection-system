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

export async function runDiseaseInference(
  input: AiInferenceInput,
  client: AiInferenceClient = createAiClient(),
): Promise<AiInferenceResult> {
  const result = await client.predictDisease(input);
  logger.info(
    {
      inferenceSource: result.inferenceSource,
      modelName: result.modelName,
      modelVersion: result.modelVersion,
      cropName: input.cropName ?? null,
      predictedDisease: result.predictedDisease,
      lowConfidence: Boolean(result.rawResponse.low_confidence),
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
