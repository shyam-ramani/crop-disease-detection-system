-- Phase 4 & Phase 6: AI Prediction Idempotency & IoT Device Management

ALTER TYPE "IotDeviceStatus" ADD VALUE IF NOT EXISTS 'DEACTIVATED';
ALTER TYPE "SensorType" ADD VALUE IF NOT EXISTS 'SOIL_TEMPERATURE';
ALTER TYPE "SensorType" ADD VALUE IF NOT EXISTS 'LEAF_WETNESS';

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'DeviceKind') THEN
    CREATE TYPE "DeviceKind" AS ENUM ('VIRTUAL', 'PHYSICAL');
  END IF;
END$$;

ALTER TABLE "predictions"
  ADD COLUMN IF NOT EXISTS "idempotency_key" TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS "predictions_farmer_id_idempotency_key_key"
  ON "predictions"("farmer_id", "idempotency_key");

ALTER TABLE "iot_devices"
  ADD COLUMN IF NOT EXISTS "registered_by_id" UUID,
  ADD COLUMN IF NOT EXISTS "device_type" "DeviceKind" NOT NULL DEFAULT 'VIRTUAL',
  ADD COLUMN IF NOT EXISTS "hardware_model" TEXT,
  ADD COLUMN IF NOT EXISTS "serial_number" TEXT,
  ADD COLUMN IF NOT EXISTS "metadata" JSONB,
  ADD COLUMN IF NOT EXISTS "is_active" BOOLEAN NOT NULL DEFAULT true,
  ADD COLUMN IF NOT EXISTS "deactivated_at" TIMESTAMP(3);

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'iot_devices_registered_by_id_fkey'
  ) THEN
    ALTER TABLE "iot_devices"
      ADD CONSTRAINT "iot_devices_registered_by_id_fkey"
      FOREIGN KEY ("registered_by_id") REFERENCES "users"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END$$;

CREATE INDEX IF NOT EXISTS "iot_devices_farm_id_is_active_idx"
  ON "iot_devices"("farm_id", "is_active");

CREATE TABLE IF NOT EXISTS "device_credentials" (
  "id" UUID NOT NULL,
  "device_id" UUID NOT NULL,
  "key_prefix" TEXT NOT NULL,
  "secret_hash" TEXT NOT NULL,
  "label" TEXT,
  "is_revoked" BOOLEAN NOT NULL DEFAULT false,
  "revoked_at" TIMESTAMP(3),
  "expires_at" TIMESTAMP(3),
  "last_used_at" TIMESTAMP(3),
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

  CONSTRAINT "device_credentials_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "device_credentials_device_id_key_prefix_key"
  ON "device_credentials"("device_id", "key_prefix");

CREATE INDEX IF NOT EXISTS "device_credentials_device_id_is_revoked_idx"
  ON "device_credentials"("device_id", "is_revoked");

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'device_credentials_device_id_fkey'
  ) THEN
    ALTER TABLE "device_credentials"
      ADD CONSTRAINT "device_credentials_device_id_fkey"
      FOREIGN KEY ("device_id") REFERENCES "iot_devices"("id")
      ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
END$$;

ALTER TABLE "sensors"
  ADD COLUMN IF NOT EXISTS "label" TEXT,
  ADD COLUMN IF NOT EXISTS "calibration_offset" DOUBLE PRECISION;
