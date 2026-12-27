-- PROPOSAL of Member 1. Member 2 owns the database and decides. This file is NOT a migration and is not run by any program of the application.
-- It only adds: no column is renamed or removed, and no old row changes. ai-service/tests/e2e/run_e2e.py tries it on a temporary database.
-- In schema.prisma, write the same fields and let Prisma create the migration.

BEGIN;

-- Prediction: values that are only inside raw_response today. Empty for old rows.
ALTER TABLE predictions
  ADD COLUMN ai_prediction_id TEXT,
  ADD COLUMN requested_crop TEXT,
  ADD COLUMN ai_status TEXT,              -- prediction_status of the AI service. Empty means "held back"
  ADD COLUMN predicted_class TEXT,        -- raw name, not for farmers
  ADD COLUMN displayable_class TEXT,
  ADD COLUMN alternatives JSONB,          -- top_3, not for farmers
  ADD COLUMN decision_reasons JSONB,
  ADD COLUMN quality_warnings JSONB,
  ADD COLUMN requires_expert_review BOOLEAN;
CREATE INDEX predictions_ai_status_idx ON predictions (ai_status);

-- One photo can belong to several predictions. Today a second prediction takes the photo away from the first.
CREATE TABLE prediction_images (
  prediction_id UUID NOT NULL REFERENCES predictions (id) ON DELETE CASCADE,
  image_id UUID NOT NULL REFERENCES crop_images (id) ON DELETE CASCADE,
  PRIMARY KEY (prediction_id, image_id)
);
INSERT INTO prediction_images (prediction_id, image_id) SELECT prediction_id, id FROM crop_images WHERE prediction_id IS NOT NULL;

-- One row for each answer of POST /v1/recommendations, also if it holds no advice.
CREATE TABLE advice_answers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  prediction_id UUID NOT NULL REFERENCES predictions (id) ON DELETE CASCADE,
  recommendation_id TEXT NOT NULL,
  status TEXT NOT NULL,
  knowledge_base_version TEXT,
  engine_version TEXT NOT NULL,
  response JSONB NOT NULL,                -- complete answer with claims, sources and approval
  created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX advice_answers_prediction_id_idx ON advice_answers (prediction_id, created_at);

-- One row for each checked sensor message or comparison with disease conditions.
CREATE TABLE field_assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  farm_id UUID NOT NULL REFERENCES farms (id) ON DELETE CASCADE,
  device_id UUID REFERENCES iot_devices (id) ON DELETE SET NULL,
  kind TEXT NOT NULL CHECK (kind IN ('ENVIRONMENT', 'DISEASE_RISK')),
  assessment_id TEXT NOT NULL,
  data_origin TEXT NOT NULL CHECK (data_origin IN ('SENSOR', 'SIMULATED', 'MANUAL')),
  status TEXT NOT NULL,
  response JSONB NOT NULL,                -- complete answer with all versions. It never holds a risk level today
  created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX field_assessments_farm_id_idx ON field_assessments (farm_id, kind, created_at);

-- Sensor history. A reading without a value is information too.
ALTER TABLE sensor_readings
  ALTER COLUMN value DROP NOT NULL,
  ADD COLUMN measured_at TIMESTAMP(3),
  ADD COLUMN received_at TIMESTAMP(3),
  ADD COLUMN measurement_type TEXT,
  ADD COLUMN unit TEXT,
  ADD COLUMN calibration_status TEXT,
  ADD COLUMN error_flag BOOLEAN,
  ADD COLUMN data_origin TEXT CHECK (data_origin IN ('SENSOR', 'SIMULATED', 'MANUAL')),
  ADD COLUMN reading_status TEXT;

-- From fixed lists, chosen by the farmer. Waits for decision 6.
ALTER TABLE farms ADD COLUMN state TEXT, ADD COLUMN district TEXT;

-- Who opened or changed what. The application only adds rows.
CREATE TABLE access_log (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID,                           -- no foreign key: the row stays if the account is deleted
  role TEXT NOT NULL,
  action TEXT NOT NULL,
  object_type TEXT NOT NULL,
  object_id UUID,
  request_id TEXT,
  created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX access_log_object_idx ON access_log (object_type, object_id, created_at);

COMMIT;

-- Not in this file: new values of the enum "SensorType" (soil temperature, leaf wetness). PostgreSQL can add an enum value but not remove it.
