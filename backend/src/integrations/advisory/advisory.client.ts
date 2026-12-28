import { createHmac, randomUUID } from "node:crypto";
import { env } from "../../config/env.js";
import { logger } from "../../config/logger.js";
import { AppError } from "../../errors/AppError.js";
import {
  type AdvisoryAnswer,
  type AdvisoryPayload,
  advisoryResponseSchema,
} from "./advisory.types.js";

/** The advisory stops its own tools after 9 s. */
const TIMEOUT_MS = 12_000;

export function signAdvisory(key: string, timestamp: string, nonce: string, body: string): string {
  return createHmac("sha256", key).update(`${timestamp}.${nonce}.${body}`).digest("hex");
}

async function send(body: string, requestId: string, signal: AbortSignal): Promise<Response> {
  const timestamp = String(Math.floor(Date.now() / 1000));
  const nonce = randomUUID(); // a new one for each call, because the AI service accepts each value once
  return fetch(`${env.AI_SERVICE_URL?.replace(/\/+$/, "")}/v1/agricultural-advisories`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Request-ID": requestId,
      ...(env.AI_SERVICE_API_KEY ? { "X-API-Key": env.AI_SERVICE_API_KEY } : {}),
      "X-Advisory-Timestamp": timestamp,
      "X-Advisory-Nonce": nonce,
      "X-Advisory-Signature": signAdvisory(
        env.AGENTIC_ADVISORY_SHARED_KEY ?? "",
        timestamp,
        nonce,
        body,
      ),
    },
    body,
    redirect: "error", // a signed request never goes to another address
    signal,
  });
}

/** Asks for an advisory. Every failure is an error without details. There is no replacement advice. */
export async function requestAdvisory(
  payload: AdvisoryPayload,
  requestId: string,
): Promise<AdvisoryAnswer> {
  const predictionId = payload.prediction.prediction_id;
  const body = JSON.stringify(payload); // exactly this text is signed and sent
  const signal = AbortSignal.timeout(TIMEOUT_MS); // for both tries together
  let answer: unknown;
  try {
    let response = await send(body, requestId, signal);
    if (response.status === 409) {
      response = await send(body, requestId, signal);
    }
    if (!response.ok) {
      // Only the number: the answer can repeat values of the farm.
      logger.warn({ requestId, predictionId, upstreamStatus: response.status }, "Advisory refused");
      throw response.status === 429
        ? AppError.tooManyRequests()
        : AppError.aiServiceUnavailable("The advisory is not available.");
    }
    answer = await response.json();
  } catch (error) {
    if (error instanceof AppError) {
      throw error;
    }
    const errorName = error instanceof Error ? error.name : "UnknownError";
    logger.warn({ requestId, predictionId, errorName }, "Advisory failed");
    throw errorName === "TimeoutError"
      ? AppError.gatewayTimeout("The advisory did not answer in time.")
      : AppError.aiServiceUnavailable("The advisory is not available.");
  }

  const parsed = advisoryResponseSchema.safeParse(answer);
  const sent = payload.prediction;
  if (
    !parsed.success ||
    parsed.data.prediction_id !== sent.prediction_id ||
    parsed.data.crop !== sent.crop ||
    parsed.data.model_version !== sent.model_version
  ) {
    logger.error({ requestId, predictionId }, "Advisory answer does not follow contract 2.0");
    throw AppError.externalService("The advisory gave an unusable answer.");
  }
  return parsed.data;
}
