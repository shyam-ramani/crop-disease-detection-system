import { env } from "../../config/env.js";
import { AppError } from "../../errors/AppError.js";
import type { AiInferenceClient } from "./ai.types.js";
import { FastApiAiClient } from "./fastapi-ai.client.js";
import { MockAiClient } from "./mock-ai.client.js";

export function createAiClient(): AiInferenceClient {
  if (env.AI_PROVIDER === "fastapi") {
    if (!env.AI_SERVICE_URL) {
      throw AppError.aiServiceUnavailable(
        "AI inference service is not configured. Please contact the administrator.",
      );
    }

    return new FastApiAiClient({
      baseUrl: env.AI_SERVICE_URL,
      apiKey: env.AI_SERVICE_API_KEY,
      timeoutMs: env.AI_SERVICE_TIMEOUT_MS,
    });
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
