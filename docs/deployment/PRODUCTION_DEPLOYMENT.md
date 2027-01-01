# Smart Crop Health — Cost-Conscious Staging & Production Deployment Guide (Phase 16)

## 1. Hosting & Cost Evaluation (Student-Developed SaaS Architecture)

| Deployment Option | Estimated Monthly Cost | Postgres + Persistent Storage | Mosquitto MQTTS | PyTorch AI Memory (2–4 GB) | Complexity & Verdict |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Single Cloud VPS + Docker Compose (`caddy` + `postgres` + `mosquitto` + `ai-service` + `backend` + `frontend`)** | **~\$12–\$24/mo** (4–8 GB RAM, 80 GB NVMe VPS) | Included via Docker named volumes (`postgres_data`, `backend_uploads` or R2 S3) | Native MQTTS port `8883` with full ACL control | Shared host RAM fits CPU PyTorch cleanly without per-container Cold Starts | **Recommended for Pilot & MVP** — lowest cost, zero vendor lock-in, full MQTT + SSE support |
| Managed PaaS Split (Vercel + Render + Managed Postgres + HiveMQ Cloud) | ~\$35–\$65/mo | Managed backups, free tiers sleep or expire | Requires paid broker above connection caps | 2 GB Python instances often cost \$25+/mo alone | Moderate cost, higher latency across regions |
| Kubernetes (EKS/GKE) | \$100+/mo | Separate RDS + EFS/S3 | Ingress controller + LB costs | Separate GPU/memory node pools | Overengineered for a 2-engineer student team |

---

## 2. Production & Staging Environments

1. **Reverse Proxy & Automatic HTTPS (`deploy/caddy/Caddyfile`):**
   - Caddy automatically provisions & renews Let's Encrypt TLS certificates on port `443` when `APP_DOMAIN` points at the server.
   - Enables HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and disables response buffering (`flush_interval -1`) on `/api/*` so live IoT SSE telemetry streams flush immediately.
2. **Network Isolation (`docker-compose.prod.yml`):**
   - Strips public host port bindings from `postgres`, `backend`, `ai-service`, and `frontend`; only Caddy (`80`/`443`) and TLS-protected Mosquitto (`8883`) face the external network.
3. **Storage & Secrets Security:**
   - Never use `AI_PROVIDER=mock` or default `JWT_*` strings in staging/production (`deploy-production.sh` aborts on `REPLACE_WITH_*` placeholders).
   - Use private S3 / Cloudflare R2 object storage (`STORAGE_PROVIDER=s3`) so uploads survive container replacements cleanly.
   - Ensure Swagger UI (`/api-docs`) stays hidden (`NODE_ENV=production`).

---

## 3. Deploying, Rolling Back & Smoke Testing

```bash
# Deploy to staging or production
cp deploy/.env.production.example deploy/.env.production
# (populate secrets + generate ./deploy/mosquitto/pwfile and TLS certs)
./scripts/ops/deploy-production.sh ./deploy/.env.production

# Verify live stack read-only
./scripts/ops/smoke-test.sh https://app.smartcrophealth.example.com

# Roll back application release without losing database or uploaded volumes
./scripts/ops/rollback-release.sh HEAD~1 ./deploy/.env.production
```
