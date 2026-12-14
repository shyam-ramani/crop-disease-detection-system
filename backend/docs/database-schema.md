# Smart Crop Health — PostgreSQL Database Schema (Phase 1.2)

This schema is defined in [schema.prisma](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/backend/prisma/schema.prisma) and generates the initial migration in [migration.sql](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/backend/prisma/migrations/20261214000000_init/migration.sql).

## Entity Relationship Diagram

```mermaid
erDiagram
    User ||--o| FarmerProfile : has
    User ||--o{ RefreshToken : owns
    User ||--o{ Farm : owns
    User ||--o{ CropImage : uploads
    User ||--o{ Prediction : requests
    User ||--o{ Alert : receives

    Farm ||--o{ Crop : contains
    Farm ||--o{ CropImage : associates
    Farm ||--o{ Prediction : scopes
    Farm ||--o{ IotDevice : hosts
    Farm ||--o{ Alert : triggers

    CropVariety ||--o{ Crop : classifies
    Crop ||--o{ CropImage : associates
    Crop ||--o{ Prediction : evaluates
    Crop ||--o{ Alert : triggers

    Prediction ||--o{ CropImage : analyzes
    Prediction ||--o{ Recommendation : produces

    IotDevice ||--o{ Sensor : contains
    IotDevice ||--o{ Alert : triggers
    Sensor ||--o{ SensorReading : records
```

## Core Domain Tables

- **`users` (`User`)**: Authentication credentials (`email`, `passwordHash`), RBAC `role` (`FARMER`, `AGRONOMIST`, `ADMIN`), and account flags.
- **`farmer_profiles` (`FarmerProfile`)**: 1:1 farmer metadata (`fullName`, `phone`, `preferredLanguage`, `location`, `region`, `experienceYears`, `avatarUrl`).
- **`refresh_tokens` (`RefreshToken`)**: Hashed refresh tokens with expiration and revocation tracking for Phase 1.3 authentication.
- **`farms` (`Farm`)**: Multi-farm ownership (`ownerId`), coordinates, area, soil type, and irrigation type.
- **`crop_varieties` (`CropVariety`)**: Reference catalog of supported crop species and typical growing cycles.
- **`crops` (`Crop`)**: Cultivation cycles per farm with status (`PLANNED`, `ACTIVE`, `HARVESTED`, `FAILED`) and planting/harvest dates.
- **`crop_images` (`CropImage`)**: Metadata for uploaded crop photos across `LOCAL` or `S3` storage providers.
- **`predictions` (`Prediction`)**: AI disease diagnoses, confidence scores, severity, model name/version, `inferenceSource` (`MOCK` or `FASTAPI`), and raw JSON output.
- **`recommendations` (`Recommendation`)**: Actionable agricultural recommendations linked to predictions.

## Future IoT & Alerting Tables (Endpoints Deferred to Phase 2+)

- **`iot_devices` (`IotDevice`)**: Provisioned hardware nodes per farm (`deviceKey`, `status`, `firmwareVersion`).
- **`sensors` (`Sensor`)**: Individual sensors attached to a device (`TEMPERATURE`, `HUMIDITY`, `SOIL_MOISTURE`, `SOIL_PH`, `LIGHT_INTENSITY`, `RAINFALL`).
- **`sensor_readings` (`SensorReading`)**: Time-series measurements indexed by `(sensor_id, recorded_at)`.
- **`alerts` (`Alert`)**: Threshold or disease alerts delivered to farmers.

## Applying Migrations & Seeding Locally

Once PostgreSQL is running and `DATABASE_URL` is configured in `backend/.env`:

```bash
npm run prisma:migrate:deploy
npm run prisma:seed
```
