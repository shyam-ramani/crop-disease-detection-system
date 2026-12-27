-- PROPOSAL of Member 1. Member 2 owns the database and decides. This file is NOT a migration and is not run by any program of the application.
-- One row for each time a user presses "Run Diagnosis". The app creates the key and sends it again only when it repeats the same request.
-- The rules are in docs/integration-resolution/16_DATABASE_AND_E2E_GAP_CLOSURE.md. Way back: DROP TABLE prediction_requests;

CREATE TABLE prediction_requests (
  user_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  idempotency_key TEXT NOT NULL CHECK (length(idempotency_key) BETWEEN 16 AND 128),
  request_hash TEXT NOT NULL,             -- photo, farm, crop and all other values of the request
  prediction_id UUID REFERENCES predictions (id) ON DELETE CASCADE,  -- empty while it is running
  created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, idempotency_key)  -- the same key of another user is another request
);
CREATE INDEX prediction_requests_created_at_idx ON prediction_requests (created_at);
