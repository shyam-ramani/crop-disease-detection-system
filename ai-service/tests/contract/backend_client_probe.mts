// Runs the backend's own, unmodified AI client against the servers named on stdin and prints what it did.
// Read-only towards backend/: used by test_backend_contract.py, never by the backend itself.
import { readFileSync } from "node:fs";
import { FastApiAiClient } from "../../../backend/src/integrations/ai/fastapi-ai.client.js";
import { assessDiagnosisIntelligence } from "../../../backend/src/services/agricultural-intelligence.service.js";

const cases = JSON.parse(readFileSync(0, "utf8"));
const out: unknown[] = [];

for (const c of cases) {
  const client = new FastApiAiClient({
    baseUrl: c.baseUrl,
    timeoutMs: c.timeoutMs ?? 10_000,
    circuitBreakerThreshold: c.circuitBreakerThreshold,
  });
  const input = {
    imageBuffer: readFileSync(c.image),
    filename: "leaf.jpg",
    mimeType: "image/jpeg",
    cropName: c.crop,
  };
  for (let call = 0; call < (c.repeat ?? 1); call += 1) {
    try {
      const r =
        c.version === "v2" ? await client.predictDiseaseV2(input) : await client.predictDisease(input);
      // The same arguments as createDiseasePrediction in backend/src/services/prediction.service.ts.
      const intelligence = await assessDiagnosisIntelligence(
        {
          crop: c.crop,
          predictedDisease: r.predictedDisease,
          isHealthy: r.isHealthy,
          confidence: r.confidence,
          lowConfidence: r.rawResponse?.low_confidence === true,
          region: null,
          fieldEvidence: null,
          rawResponse: r.rawResponse,
        },
        { findByCropAndKey: async () => null },
      );
      out.push({
        name: c.name,
        ok: true,
        predictedDisease: r.predictedDisease,
        isHealthy: r.isHealthy,
        confidence: r.confidence,
        modelVersion: r.modelVersion,
        predictionId: r.rawResponse?.prediction_id ?? null,
        severityBasis: intelligence.severityAssessment.basis,
      });
    } catch (error) {
      const e = error as { statusCode?: number; code?: string; message: string; details?: unknown };
      out.push({
        name: c.name,
        ok: false,
        statusCode: e.statusCode ?? null,
        code: e.code ?? null,
        message: e.message,
        details: e.details ?? null,
      });
    }
  }
}
process.stdout.write(`\nRESULT ${JSON.stringify(out)}\n`);
process.exit(0);
