# Proposal for new fields

For: Member 2 and the project lead. Date: 27 December 2026.

**Only a proposal. Nothing was applied, no migration was written or run, and it was not tested against the real schema.**

```prisma
// Farm: only what the farmer types in. Never worked out from latitude and longitude.
//   state     String?
//   district  String?
// Crop:
//   stage     CropStage?

enum CropStage { SOWING VEGETATIVE FLOWERING POD_OR_BOLL_FORMATION MATURITY HARVEST }
enum SoilDataSource { LAB_REPORT SOIL_HEALTH_CARD SENSOR SIMULATED FARMER_REPORTED DISTRICT_ESTIMATE }

model SoilMeasurement {
  id         String         @id @default(uuid()) @db.Uuid
  farmId     String         @db.Uuid
  parameter  String         // ph, organic_carbon, nitrogen, phosphorus, potassium, moisture
  value      Float
  unit       String         // ph, percent, kg_per_ha
  source     SoilDataSource
  measuredOn DateTime?      @db.Date
  createdAt  DateTime       @default(now())
  farm       Farm           @relation(fields: [farmId], references: [id], onDelete: Cascade)
  @@index([farmId, parameter])
}

// Only after the consent text and the time of storage are decided:
model AgriculturalAdvisory {
  id            String   @id
  predictionId  String   @db.Uuid
  status        String
  engineVersion String
  kbVersion     String
  response      Json
  createdAt     DateTime @default(now())
  expiresAt     DateTime
  prediction    Prediction @relation(fields: [predictionId], references: [id], onDelete: Cascade)
  @@index([predictionId])
}
```

| Question | Why it matters |
| --- | --- |
| Does the farmer agree that weather is looked up for the district? | The advisory asks for it in `consent` |
| How long may an advisory be stored? | It holds soil values and a place |
| Who types in the values of a Soil Health Card? | A wrong value counts as measured |
