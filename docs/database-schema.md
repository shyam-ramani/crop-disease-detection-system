# Smart Crop Health — Master Database Schema Reference

Managed via **Prisma 7** (`backend/prisma/schema.prisma`) against **PostgreSQL 16**.

## Reviewed Migrations (`backend/prisma/migrations/`)

1. `20261214000000_init` — Core entities (`User`, `FarmerProfile`, `RefreshToken`, `Farm`, `CropVariety`, `Crop`, `CropImage`, `Prediction`, `Recommendation`, baseline IoT `IotDevice`, `Sensor`, `SensorReading`, `Alert`).
2. `20261222000000_agricultural_intelligence` — Disease knowledge base (`DiseaseKnowledge`, `DiseaseReference`, `DiseaseRecommendationTemplate`, `RegionalDiseaseGuidance`), prediction severity & explanation JSON snapshots.
3. `20261227000000_security_audit_and_storage_reliability` — `AuditLog` (`audit_logs`) security audit table + composite indexes across `RefreshToken`, `Farm`, `CropImage`, and `Prediction`.
4. `20261227010000_ai_idempotency_and_iot_device_management` — `Prediction.idempotencyKey` (`UNIQUE(farmer_id, idempotency_key)`), `DeviceKind` (`VIRTUAL | PHYSICAL`), `IotDevice` extensions, `DeviceCredential` hashed device credentials, and `Sensor` calibration/metadata fields.
5. `20261228000000_mqtt_telemetry_and_commands` — `SensorReading.messageId` (`UNIQUE(sensor_id, message_id)`), `SensorReading.deviceRecordedAt`, and `DeviceCommand` (`PENDING | SENT | ACKED | FAILED | EXPIRED`).
6. `20261228010000_alerts_and_preferences` — `AlertType`, deduplication `dedupKey`, read/ack/resolved lifecycle timestamps, and `NotificationPreference`.

See [docs/iot/02_DATABASE_SCHEMA.md](./iot/02_DATABASE_SCHEMA.md) for detailed IoT foreign keys, cascade behavior, indexes, and retention rules.
