-- PROPOSAL of Member 1. Takes proposed_schema_additions.sql back. It deletes everything that was stored in the new fields and tables.
-- It stops without a change if a sensor reading without a value exists, because the old table cannot hold it.

BEGIN;
ALTER TABLE sensor_readings
  ALTER COLUMN value SET NOT NULL,
  DROP COLUMN measured_at, DROP COLUMN received_at, DROP COLUMN measurement_type, DROP COLUMN unit,
  DROP COLUMN calibration_status, DROP COLUMN error_flag, DROP COLUMN data_origin, DROP COLUMN reading_status;
DROP TABLE access_log, field_assessments, advice_answers, prediction_images;
ALTER TABLE farms DROP COLUMN state, DROP COLUMN district;
ALTER TABLE predictions
  DROP COLUMN ai_prediction_id, DROP COLUMN requested_crop, DROP COLUMN ai_status, DROP COLUMN predicted_class, DROP COLUMN displayable_class,
  DROP COLUMN alternatives, DROP COLUMN decision_reasons, DROP COLUMN quality_warnings, DROP COLUMN requires_expert_review;
COMMIT;
