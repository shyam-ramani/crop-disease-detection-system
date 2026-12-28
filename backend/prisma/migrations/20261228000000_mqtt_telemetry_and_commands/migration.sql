-- Phase 7: MQTT Telemetry Deduplication, Device Timestamps & Downlink Commands

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'DeviceCommandStatus') THEN
    CREATE TYPE "DeviceCommandStatus" AS ENUM ('PENDING', 'SENT', 'ACKED', 'FAILED', 'EXPIRED');
  END IF;
END$$;

ALTER TABLE "sensor_readings"
  ADD COLUMN IF NOT EXISTS "message_id" TEXT,
  ADD COLUMN IF NOT EXISTS "device_recorded_at" TIMESTAMP(3);

CREATE UNIQUE INDEX IF NOT EXISTS "sensor_readings_sensor_id_message_id_key"
  ON "sensor_readings"("sensor_id", "message_id");

CREATE INDEX IF NOT EXISTS "sensor_readings_sensor_id_device_recorded_at_idx"
  ON "sensor_readings"("sensor_id", "device_recorded_at");

CREATE TABLE IF NOT EXISTS "device_commands" (
  "id" UUID NOT NULL,
  "device_id" UUID NOT NULL,
  "issued_by_id" UUID,
  "command_type" TEXT NOT NULL,
  "payload" JSONB NOT NULL,
  "status" "DeviceCommandStatus" NOT NULL DEFAULT 'PENDING',
  "correlation_id" TEXT NOT NULL,
  "ack_payload" JSONB,
  "issued_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "acked_at" TIMESTAMP(3),

  CONSTRAINT "device_commands_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "device_commands_correlation_id_key"
  ON "device_commands"("correlation_id");

CREATE INDEX IF NOT EXISTS "device_commands_device_id_issued_at_idx"
  ON "device_commands"("device_id", "issued_at");

CREATE INDEX IF NOT EXISTS "device_commands_status_idx"
  ON "device_commands"("status");

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'device_commands_device_id_fkey'
  ) THEN
    ALTER TABLE "device_commands"
      ADD CONSTRAINT "device_commands_device_id_fkey"
      FOREIGN KEY ("device_id") REFERENCES "iot_devices"("id")
      ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
END$$;
