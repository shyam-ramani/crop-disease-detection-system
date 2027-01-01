# Smart Crop Health — Monitoring, Backup & Recovery Runbook (Phase 15)

## 1. Runtime Observability & Metrics

- **Public Liveness:** `GET /api/v1/health` (process health, HTTP `200`)
- **Public Readiness:** `GET /api/v1/health/ready` (PostgreSQL connectivity, HTTP `200` or `503`)
- **Authenticated Operational Metrics:** `GET /api/v1/health/metrics` (requires Bearer JWT with `ADMIN` or `AGRONOMIST` role)
  - Exposes process uptime & RSS/heap memory
  - Tracks dependency health: PostgreSQL, Member 1 FastAPI AI Service, MQTT broker connection & queue depth
  - Tracks IoT fleet counts (`totalActive`, `onlineCount`)
  - Tracks rolling HTTP request count, 4xx/5xx error counts, Avg / P95 / P99 latency
  - Tracks telemetry ingestion counts (`messagesTotal`, `acceptedReadingsTotal`, `rejectedMessagesTotal`, `deduplicatedReadingsTotal`) and `storageFailuresTotal`

Structured JSON logs are emitted via Pino with request correlation IDs (`x-request-id`) and strict redaction of passwords, tokens, cookies, API keys, and device secrets.

---

## 2. Recovery Objectives

| Scope | Target RPO | Target RTO | Verification Cadence |
| :--- | :---: | :---: | :--- |
| PostgreSQL Database | <= 24 hours (daily dump) / <= 15m with managed PITR | <= 30 minutes | Weekly isolated restore test |
| Crop Image Storage | <= 24 hours (local tar) / near-zero with S3 versioning | <= 30 minutes | Weekly checksum spot-check |
| Config & Broker ACLs | Version-controlled (`git` + encrypted secret store) | <= 10 minutes | On every deployment |

---

## 3. Backup & Restore Procedures

### 3.1 PostgreSQL Backup
```bash
DATABASE_URL="postgresql://..." ./scripts/ops/backup-postgres.sh
```
Retains compressed custom dumps (`pg_dump --format=custom --compress=9`) for 14 days by default (`BACKUP_RETENTION_DAYS`).

### 3.2 Isolated Restore Verification (Never Run Against Production DB)
```bash
VERIFY_DATABASE_URL="postgresql://postgres:pass@localhost:5432/smart_crop_restore_verify" \
  ./scripts/ops/verify-restore-isolated.sh ./backups/postgres/smart_crop_health_YYYYMMDDTHHMMSSZ.dump
```

### 3.3 Storage & Config Recovery
- Run `./scripts/ops/backup-storage.sh` for local development upload volumes; in staging/production use `STORAGE_PROVIDER=s3` with bucket versioning enabled.
- Mosquitto broker configuration and ACL templates live under `iot/mosquitto/config/`. Back up generated `pwfile` alongside your secret manager.

### 3.4 Failed Prisma Migration & Application Rollback
1. Inspect migration status without altering production tables:
   `npx prisma migrate status`
2. If a forward migration fails cleanly before applying SQL, resolve/fix forward and re-run `npx prisma migrate deploy` (never `migrate reset` in staging/production).
3. To roll back an application release in Docker Compose, redeploy the previous container tag (`docker compose up -d --no-build`) paired with forward-compatible schema changes.
