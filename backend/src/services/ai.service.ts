import { env } from "../config/env.js";
import { logger } from "../config/logger.js";
import {
  type AiHealthStatus,
  type AiInferenceClient,
  type AiInferenceInput,
  type AiInferenceResult,
  createAiClient,
  MockAiClient,
} from "../integrations/ai/index.js";

export interface AiServiceStatus {
  configuredProvider: "mock" | "fastapi";
  fallbackEnabled: boolean;
  health: AiHealthStatus;
}

export async function runDiseaseInference(
  input: AiInferenceInput,
  client: AiInferenceClient = createAiClient(),
  allowFallback: boolean = env.AI_FALLBACK_TO_MOCK,
): Promise<AiInferenceResult> {
  try {
    const result = await client.predictDisease(input);
    logger.info(
      {
        inferenceSource: result.inferenceSource,
        modelName: result.modelName,
        modelVersion: result.modelVersion,
        processingTimeMs: result.processingTimeMs,
        isHealthy: result.isHealthy,
      },
      "AI disease inference completed",
    );
    return result;
  } catch (error) {
    if (allowFallback && client.source === "FASTAPI") {
      logger.warn(
        { err: error instanceof Error ? { name: error.name, message: error.message } : undefined },
        "FastAPI AI inference failed; falling back to MockAiClient",
      );
      const mockClient = new MockAiClient();
      return mockClient.predictDisease(input);
    }
    throw error;
  }
}

export async function getAiServiceStatus(
  client: AiInferenceClient = createAiClient(),
): Promise<AiServiceStatus> {
  const health = await client.checkHealth();
  return {
    configuredProvider: env.AI_PROVIDER,
    fallbackEnabled: env.AI_FALLBACK_TO_MOCK,
    health,
  };
}
