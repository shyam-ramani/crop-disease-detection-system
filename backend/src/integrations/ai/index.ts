import { env } from "../../config/env.js";
import { AppError } from "../../errors/AppError.js";
import type { AiInferenceClient } from "./ai.types.js";
import { FastApiAiClient } from "./fastapi-ai.client.js";
import { MockAiClient } from "./mock-ai.client.js";

let cachedFastApiClient: FastApiAiClient | null = null;
let cachedFastApiKey = "";

export function resetAiClientCache(): void {
  cachedFastApiClient = null;
  cachedFastApiKey = "";
}

export function createAiClient(): AiInferenceClient {
  if (env.AI_PROVIDER === "fastapi") {
    if (!env.AI_SERVICE_URL) {
      throw AppError.aiServiceUnavailable(
        "AI inference service is not configured. Please contact the administrator.",
      );
    }

    const cacheKey = `${env.AI_SERVICE_URL}|${env.AI_SERVICE_API_KEY ?? ""}|${env.AI_SERVICE_TIMEOUT_MS}|${env.AI_SERVICE_MAX_RETRIES}|${env.AI_RETRY_BASE_DELAY_MS}|${env.AI_CIRCUIT_BREAKER_THRESHOLD}`;
    if (!cachedFastApiClient || cachedFastApiKey !== cacheKey) {
      cachedFastApiClient = new FastApiAiClient({
        baseUrl: env.AI_SERVICE_URL,
        apiKey: env.AI_SERVICE_API_KEY,
        timeoutMs: env.AI_SERVICE_TIMEOUT_MS,
        maxRetries: env.AI_SERVICE_MAX_RETRIES,
        retryBaseDelayMs: env.AI_RETRY_BASE_DELAY_MS,
        circuitBreakerThreshold: env.AI_CIRCUIT_BREAKER_THRESHOLD,
      });
      cachedFastApiKey = cacheKey;
    }
    return cachedFastApiClient;
  }

  return new MockAiClient();
}

export * from "./ai.types.js";
export {
  FastApiAiClient,
  normalizeSupportedCrop,
  SUPPORTED_AI_CROPS,
} from "./fastapi-ai.client.js";
export { MockAiClient } from "./mock-ai.client.js";
