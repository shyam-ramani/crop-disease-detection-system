-- Phase 10: Alerts Deduplication, Resolution Lifecycle & Notification Preferences

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'AlertType') THEN
    CREATE TYPE "AlertType" AS ENUM (
      'DEVICE_OFFLINE',
      'DEVICE_RECONNECTED',
      'MISSING_TELEMETRY',
      'SENSOR_MALFUNCTION',
      'ENVIRONMENTAL_RISK',
      'SYSTEM_NOTIFICATION'
    );
  END IF;
END$$;

ALTER TABLE "alerts"
  ADD COLUMN IF NOT EXISTS "alert_type" "AlertType" NOT NULL DEFAULT 'SYSTEM_NOTIFICATION',
  ADD COLUMN IF NOT EXISTS "dedup_key" TEXT,
  ADD COLUMN IF NOT EXISTS "metadata" JSONB,
  ADD COLUMN IF NOT EXISTS "is_read" BOOLEAN NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS "read_at" TIMESTAMP(3),
  ADD COLUMN IF NOT EXISTS "is_resolved" BOOLEAN NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS "resolved_at" TIMESTAMP(3);

CREATE INDEX IF NOT EXISTS "alerts_user_id_is_read_created_at_idx"
  ON "alerts"("user_id", "is_read", "created_at");

CREATE INDEX IF NOT EXISTS "alerts_user_id_dedup_key_created_at_idx"
  ON "alerts"("user_id", "dedup_key", "created_at");

CREATE TABLE IF NOT EXISTS "notification_preferences" (
  "id" UUID NOT NULL,
  "user_id" UUID NOT NULL,
  "in_app_enabled" BOOLEAN NOT NULL DEFAULT true,
  "email_enabled" BOOLEAN NOT NULL DEFAULT false,
  "push_enabled" BOOLEAN NOT NULL DEFAULT false,
  "offline_alerts" BOOLEAN NOT NULL DEFAULT true,
  "missing_telemetry_alerts" BOOLEAN NOT NULL DEFAULT true,
  "malfunction_alerts" BOOLEAN NOT NULL DEFAULT true,
  "environmental_risk_alerts" BOOLEAN NOT NULL DEFAULT true,
  "cooldown_minutes" INTEGER NOT NULL DEFAULT 30,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMP(3) NOT NULL,

  CONSTRAINT "notification_preferences_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "notification_preferences_user_id_key"
  ON "notification_preferences"("user_id");

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'notification_preferences_user_id_fkey'
  ) THEN
    ALTER TABLE "notification_preferences"
      ADD CONSTRAINT "notification_preferences_user_id_fkey"
      FOREIGN KEY ("user_id") REFERENCES "users"("id")
      ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
END$$;
