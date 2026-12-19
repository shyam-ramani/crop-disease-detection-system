import { createHash } from "node:crypto";
import type { DiseaseSeverity } from "@prisma/client";
import type {
  AiHealthStatus,
  AiInferenceClient,
  AiInferenceInput,
  AiInferenceResult,
  AiRecommendationPayload,
} from "./ai.types.js";

interface MockDiagnosisTemplate {
  predictedDisease: string;
  isHealthy: boolean;
  severity: DiseaseSeverity;
  confidence: number;
  recommendations: AiRecommendationPayload[];
}

const MOCK_CATALOG: Record<string, MockDiagnosisTemplate[]> = {
  tomato: [
    {
      predictedDisease: "Tomato Early Blight (Alternaria solani)",
      isHealthy: false,
      severity: "MEDIUM",
      confidence: 0.91,
      recommendations: [
        {
          title: "Remove infected lower leaves",
          category: "TREATMENT",
          description:
            "Prune spotted lower foliage and dispose of debris away from the field to slow spore spread.",
          priority: "HIGH",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
        {
          title: "Switch to morning base irrigation",
          category: "IRRIGATION",
          description:
            "Avoid overhead watering in the evening so leaf surfaces dry quickly during daylight.",
          priority: "MEDIUM",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
    {
      predictedDisease: "Tomato Late Blight (Phytophthora infestans)",
      isHealthy: false,
      severity: "HIGH",
      confidence: 0.88,
      recommendations: [
        {
          title: "Apply copper-based protectant spray",
          category: "TREATMENT",
          description:
            "Consult local agricultural extension dosage guidelines and apply protectant before wet weather.",
          priority: "URGENT",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
        {
          title: "Inspect neighboring tomato plants",
          category: "MONITORING",
          description: "Check adjacent rows every 24–48 hours for water-soaked dark lesions.",
          priority: "HIGH",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
    {
      predictedDisease: "Healthy Tomato Foliage",
      isHealthy: true,
      severity: "NONE",
      confidence: 0.95,
      recommendations: [
        {
          title: "Continue weekly canopy inspection",
          category: "MONITORING",
          description: "Maintain balanced watering and inspect leaf undersides weekly.",
          priority: "LOW",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
  ],
  potato: [
    {
      predictedDisease: "Potato Early Blight",
      isHealthy: false,
      severity: "MEDIUM",
      confidence: 0.89,
      recommendations: [
        {
          title: "Maintain balanced potassium & nitrogen",
          category: "NUTRITION",
          description: "Avoid nutrient stress that accelerates concentric leaf-spot progression.",
          priority: "MEDIUM",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
    {
      predictedDisease: "Healthy Potato Foliage",
      isHealthy: true,
      severity: "NONE",
      confidence: 0.94,
      recommendations: [
        {
          title: "Maintain ridge drainage",
          category: "PREVENTION",
          description: "Keep soil well-drained to reduce foliar humidity.",
          priority: "LOW",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
  ],
  rice: [
    {
      predictedDisease: "Rice Leaf Blast (Magnaporthe oryzae)",
      isHealthy: false,
      severity: "HIGH",
      confidence: 0.87,
      recommendations: [
        {
          title: "Avoid excessive nitrogen top-dressing",
          category: "NUTRITION",
          description: "Split nitrogen applications and monitor leaf lesion expansion.",
          priority: "HIGH",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
  ],
  default: [
    {
      predictedDisease: "Fungal Leaf Spot",
      isHealthy: false,
      severity: "MEDIUM",
      confidence: 0.84,
      recommendations: [
        {
          title: "Improve airflow and remove affected leaves",
          category: "PREVENTION",
          description:
            "Prune heavily affected leaves and reduce prolonged leaf wetness where possible.",
          priority: "MEDIUM",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
    {
      predictedDisease: "Healthy Crop Foliage",
      isHealthy: true,
      severity: "NONE",
      confidence: 0.93,
      recommendations: [
        {
          title: "Continue routine field scouting",
          category: "MONITORING",
          description: "No disease symptoms detected; continue scheduled crop monitoring.",
          priority: "LOW",
          isVerified: true,
          source: "Smart Crop Health Agronomy Guide",
        },
      ],
    },
  ],
};

function selectDeterministicTemplate(input: AiInferenceInput): MockDiagnosisTemplate {
  const normalizedCrop = input.cropName?.trim().toLowerCase() ?? "";
  const matchedKey = Object.keys(MOCK_CATALOG).find(
    (key) => key !== "default" && normalizedCrop.includes(key),
  );
  const candidates = (matchedKey ? MOCK_CATALOG[matchedKey] : MOCK_CATALOG.default) ?? [];

  const digest = input.checksum ?? createHash("sha256").update(input.imageBuffer).digest("hex");
  const index = parseInt(digest.slice(0, 8), 16) % candidates.length;
  const selected = candidates[index];
  if (!selected) {
    throw new Error("Mock AI catalog is misconfigured");
  }
  return selected;
}

/**
 * Deterministic mock AI predictor enabling end-to-end backend & frontend workflows
 * before Member 1's Python FastAPI inference service is deployed.
 */
export class MockAiClient implements AiInferenceClient {
  public readonly source = "MOCK" as const;

  public async predictDisease(input: AiInferenceInput): Promise<AiInferenceResult> {
    const start = Date.now();
    const template = selectDeterministicTemplate(input);
    const processingTimeMs = Math.max(1, Date.now() - start);

    const payload = {
      predictedDisease: template.predictedDisease,
      isHealthy: template.isHealthy,
      confidence: template.confidence,
      severity: template.severity,
      modelName: "smart-crop-mock-cnn",
      modelVersion: "1.0.0-mock",
      processingTimeMs,
      recommendations: template.recommendations,
      mode: "mock",
      cropContext: input.cropName ?? null,
    };

    return {
      predictedDisease: template.predictedDisease,
      isHealthy: template.isHealthy,
      confidence: template.confidence,
      severity: template.severity,
      modelName: "smart-crop-mock-cnn",
      modelVersion: "1.0.0-mock",
      inferenceSource: this.source,
      processingTimeMs,
      recommendations: template.recommendations,
      rawResponse: payload,
    };
  }

  public async checkHealth(): Promise<AiHealthStatus> {
    return {
      available: true,
      provider: this.source,
      details: "Mock AI predictor is active",
    };
  }
}
