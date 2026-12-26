# E5-B7.1 Backend V2 API & Zod Contract

**Date:** 2026-12-25  
**Scope:** Exact TypeScript/Zod schemas matching FastAPI `/v2/predict/{crop}` and backend response mapping.

---

## 1. FastAPI V2 Upstream Zod Schema (`ai.types.ts`)

```ts
export const gateStatusSchema = z.enum([
  "ACCEPTED",
  "REJECTED_QUALITY",
  "REJECTED_LOW_GATE_MARGIN",
  "REJECTED_NON_PLANT",
  "REJECTED_UNSUPPORTED_CROP",
  "REJECTED_OOD",
  "INTERNAL_ERROR",
]);

export const fastApiV2ResponseSchema = z.object({
  success: z.boolean(),
  crop: z.enum(["cotton", "groundnut"]),
  gate_status: gateStatusSchema,
  detected_crop: z.string().nullable().optional(),
  gate_confidence: z.number().min(0).max(1).nullable().optional(),
  gate_margin: z.number().min(0).max(1).nullable().optional(),
  rejection_reason: z.string().nullable().optional(),
  quality_flags: z
    .object({
      laplacian_var: z.number(),
      mean_luma: z.number(),
      blur_min: z.number(),
      luma_min: z.number(),
      luma_max: z.number(),
      passed: z.boolean(),
    })
    .nullable()
    .optional(),
  disease_prediction: z
    .object({
      predicted_class: z.string().min(1),
      confidence: z.number().min(0).max(1),
      low_confidence: z.boolean(),
      top_3: z.array(z.object({ class: z.string(), confidence: z.number() })),
      confidence_note: z.string().optional(),
    })
    .nullable(),
  ood_metrics: z
    .object({
      energy_t: z.number(),
      mahalanobis: z.number(),
      combined_score: z.number(),
      threshold: z.number(),
      rejected: z.boolean(),
    })
    .nullable()
    .optional(),
  model_versions: z.record(z.string(), z.string()),
  requires_expert_review: z.boolean(),
  inference_time_ms: z.number().nonnegative(),
});
```

---

## 2. Backend Handling of `ACCEPTED` vs. `REJECTED_*`

| FastAPI `gate_status` | Required `disease_prediction` | Backend Action (`ENABLE_AI_RELIABILITY_V2=true`) |
| :--- | :---: | :--- |
| `ACCEPTED` | Non-null (`success=true`) | Map `predicted_class`, calibrated `confidence`, `rawResponse`, and persist `Prediction` (`COMPLETED`) |
| `REJECTED_QUALITY` | `null` (`success=false`) | Return `422 Unprocessable Entity` with `rejection_reason` (prompt user to retake sharp/lit photo); no disease label |
| `REJECTED_LOW_GATE_MARGIN` | `null` (`success=false`) | Return `422` (`requires_expert_review=true`, prompt clearer crop leaf photo); no disease label |
| `REJECTED_NON_PLANT` | `null` (`success=false`) | Return `422` (`rejection_reason`, non-plant uploaded); no disease label |
| `REJECTED_UNSUPPORTED_CROP` | `null` (`success=false`) | Return `422` (`detected_crop`, unsupported or wrong crop); no disease label |
| `REJECTED_OOD` | `null` (`success=false`) | Return `422` (`requires_expert_review=true`, novel/unknown symptom abstention); no disease label |
| `INTERNAL_ERROR` | `null` (`success=false`) | Return `502 Bad Gateway` (`AppError.externalService`); do not persist partial DB record |
