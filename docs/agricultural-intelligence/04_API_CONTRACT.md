# 04 — Agricultural Intelligence API Contract

All endpoints remain under `/api/v1` on Member 2's Node.js/Express backend (`backend/src/routes/`), protected by JWT Bearer authentication (`authenticate`) and owner/role authorization. The React frontend communicates strictly with `/api/v1`.

---

## 1. Existing Prediction Endpoints (Backward-Compatible Enhancements)

### `POST /api/v1/predictions`
**Request Body (existing fields preserved, new optional evidence fields added):**
```json
{
  "imageId": "uuid",
  "farmId": "uuid",
  "cropId": "uuid",
  "cropName": "cotton",
  "region": "India",
  "fieldEvidence": {
    "estimatedAffectedLeafPercent": 35,
    "fieldSpread": "PATCHY_AREA",
    "symptomProgression": "MODERATE",
    "systemicSymptomsObserved": false
  }
}
```
Both `region` and `fieldEvidence` are strictly optional. When omitted (photo-only diagnosis), `severity` is `null` and `severityAssessment.status` is `"UNDETERMINED"` with `"Severity cannot be reliably determined from the available information."`.

**Response (`201 Created`):**
Preserves all existing `prediction` fields (`id`, `farmerId`, `farmId`, `cropId`, `status`, `predictedDisease`, `isHealthy`, `confidence`, `severity`, `modelName`, `modelVersion`, `inferenceSource`, `rawResponse`, `processingTimeMs`, `predictedAt`, `images`, `recommendations`) and adds grounded intelligence objects:
- `prediction.severityAssessment`:
  ```json
  {
    "status": "UNDETERMINED",
    "severity": null,
    "canDetermineFieldSeverity": false,
    "basis": "INSUFFICIENT_FIELD_EVIDENCE",
    "message": "Severity cannot be reliably determined from the available information.",
    "confidenceNote": "Model confidence reflects classification certainty only and is never used to compute disease severity."
  }
  ```
- `prediction.farmerExplanation`:
  ```json
  {
    "title": "Cotton Bacterial Blight (Angular Leaf Spot / Blackarm)",
    "whatItIs": "...",
    "visibleSymptoms": ["..."],
    "whyInspectionMatters": "...",
    "recommendedActions": ["..."],
    "doNotDoWithoutExpert": ["..."],
    "verificationStatus": "VERIFIED"
  }
  ```
- `prediction.recommendations[]`: Each recommendation retains `id`, `predictionId`, `title`, `category`, `description`, `priority`, `isVerified`, `source`, `createdAt`, plus `explanation`, `actionSteps`, `safetyPrecautions`, `sourceUrl`, `applicableCrop`, `applicableDisease`.

---

## 2. New Agricultural Intelligence Endpoints (`/api/v1/intelligence`)

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/intelligence/diseases` | `authenticate` | Paginated query of Disease Knowledge Base (`crop`, `causalAgentType`, `verifiedOnly`, `search`, `page`, `limit`). |
| `GET` | `/api/v1/intelligence/diseases/:crop/:diseaseKey` | `authenticate` | Retrieve complete verified disease knowledge, sources, recommendations, and optional `?region=` regional guidance. |
| `POST` | `/api/v1/intelligence/assess` | `authenticate` | Assess `(crop, predictedDisease, confidence, isHealthy, region?, fieldEvidence?)` returning `knowledge`, `severityAssessment`, `recommendations`, and `farmerExplanation`. |
