// Example for Member 2. Not part of the backend, not compiled there, and not reviewed by Member 2.
// The signature was tested with Node against a local AI service on 2026-12-27.
import { createHmac, randomUUID } from "node:crypto";

export async function requestAdvisory(baseUrl: string, sharedKey: string, payload: unknown, requestId: string): Promise<unknown> {
  // Sign exactly the text that is sent. Do not turn the object into text a second time.
  const body = JSON.stringify(payload);
  const timestamp = String(Math.floor(Date.now() / 1000));
  const nonce = randomUUID(); // new for each call, also when the same content is sent again
  const signature = createHmac("sha256", sharedKey).update(`${timestamp}.${nonce}.${body}`).digest("hex");
  const response = await fetch(`${baseUrl}/v1/agricultural-advisories`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Request-ID": requestId,
      "X-Advisory-Timestamp": timestamp,
      "X-Advisory-Nonce": nonce,
      "X-Advisory-Signature": signature,
    },
    body,
    signal: AbortSignal.timeout(12_000),
  });
  if (!response.ok) {
    throw new Error(`Advisory not available (${response.status})`); // the page of the prediction must go on without it
  }
  return response.json();
}
