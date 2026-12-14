# Smart Crop Health — Backend Architecture

## 1. Application Architecture

The backend follows a **Layered Modular Monolith** architecture organized strictly by **technical layer** rather than feature-based folders:

```text
src/
├── config/       # Environment validation, database client, CORS, logger
├── constants/    # Shared application-wide constants
├── controllers/  # HTTP request/response orchestration
├── docs/         # OpenAPI specification builder
├── errors/       # Custom AppError class & machine-readable error codes
├── middlewares/  # Cross-cutting Express middlewares
├── routes/       # Centralized API route definitions & versioning
├── services/     # Business logic & dependency coordination
├── types/        # TypeScript declaration augmentations
├── utils/        # Pure, reusable helper utilities
├── app.ts        # Express app assembly (exported for tests)
└── server.ts     # Process entry point, DB startup, graceful shutdown
```

Planned future layers (created in Phases 1.2+ when actually needed):

- `src/repositories/` — Prisma database query encapsulation
- `src/validators/` — Feature-specific Zod request schemas
- `src/integrations/ai/` — Member 1 FastAPI inference HTTP client
- `src/integrations/storage/` — Local & object storage adapters
- `src/integrations/iot/` — Future MQTT client and telemetry ingestion

---

## 2. Folder Responsibilities & Boundaries

| Layer           | Responsibilities                                                | Forbidden Actions                                     |
| --------------- | --------------------------------------------------------------- | ----------------------------------------------------- |
| `routes/`       | Paths, HTTP methods, attaching validation/auth middlewares      | Business logic, direct Prisma queries                 |
| `middlewares/`  | Request IDs, security headers, logging, validation, rate limit  | Domain rules, database writes                         |
| `controllers/`  | Read validated inputs (`req.validated`), call services, respond | Complex business logic, direct Prisma queries         |
| `services/`     | Business rules, ownership checks, transactions, orchestration   | Importing Express `Request`/`Response` objects        |
| `repositories/` | Prisma queries, filtering, pagination (Phase 1.2+)              | HTTP status codes or Express responses                |
| `validators/`   | Zod schemas and inferred input types (Phase 1.2+)               | Database queries or side effects                      |
| `integrations/` | External HTTP/MQTT/storage clients (Phase 1.7+)                 | HTTP route handling                                   |
| `config/`       | Validated `env`, Prisma singleton, Pino logger, CORS options    | Scattered `process.env` reads outside `config/env.ts` |

---

## 3. Request Lifecycle

Every HTTP request flows through a deterministic middleware and layer pipeline:

1. **`requestIdMiddleware`**: Reads a safe `x-request-id` header or generates a UUID, attaching it to `req.requestId` and echoing it in the `x-request-id` response header.
2. **`helmet()`**: Applies protective HTTP response headers and disables `X-Powered-By`.
3. **`cors(corsOptions)`**: Validates the `Origin` against the `CLIENT_URL` allowlist (`credentials: true`, no wildcard `*`).
4. **`httpLogger` (`pino-http`)**: Logs structured request metadata (`id`, `method`, sanitized `path`, `statusCode`, `responseTime`) while redacting sensitive headers and secrets.
5. **Body Parsers**: `express.json({ limit: "1mb" })` and `express.urlencoded({ extended: true, limit: "1mb" })`.
6. **`apiRateLimiter`**: Enforces configurable per-window request quotas under `/api/v1`.
7. **Route + Validation Middleware (`validateRequest`)**: Parses `body`, `query`, and `params` via Zod and stores typed results in `req.validated`.
8. **Controller -> Service -> (Repository -> PostgreSQL)**: Executes application logic and returns standardized JSON via `sendSuccess` or `sendPaginated`.
9. **`notFoundMiddleware`**: Converts unmatched paths into a standardized `404 ROUTE_NOT_FOUND` `AppError`.
10. **`errorMiddleware`**: Normalizes all errors, logs safely, and responds via `sendError` without leaking internal stack traces or credentials.

---

## 4. Error Handling

- Operational errors use `AppError` with HTTP status codes (`statusCode`), machine-readable codes (`ERROR_CODES`), and optional structured `details`.
- Express 5 automatically forwards rejected promises from `async` route/controller functions to `errorMiddleware`.
- `errorMiddleware` distinguishes operational errors (`AppError`, Zod `ZodError`, malformed JSON `SyntaxError`, `entity.too.large`, known Prisma errors) from unexpected `500` failures.
- In production or on non-operational `500` errors, internal error messages, SQL details, and stack traces are never sent to clients.

---

## 5. Validation Flow

- In Express 5, `req.query` is a read-only getter property; mutating `req.query = ...` throws a `TypeError`.
- `validateRequest({ body, query, params })` parses inputs with Zod's `safeParse` and attaches typed parsed values to `req.validated`.
- Controllers retrieve parsed values via `getValidated<TBody, TQuery, TParams>(req)`.
- Validation failures produce a standardized `400 VALIDATION_ERROR` response listing `{ location, field, message, code }`.

---

## 6. Logging Strategy

- Uses `pino` for fast structured JSON logging in production and `pino-pretty` in development.
- Sensitive paths (`authorization`, `cookie`, `x-api-key`, `set-cookie`, `password`, `token`, `accessToken`, `refreshToken`, `apiKey`, `secret`, `DATABASE_URL`) are redacted with `[REDACTED]`.
- Query strings are stripped from logged request URLs (`sanitizePath`) and raw request bodies / uploaded images are never logged.

---

## 7. Database Access Boundaries

- `src/config/database.ts` manages a single Prisma Client instance backed by `@prisma/adapter-pg` and `pg.Pool`.
- Database credentials are read only from validated `env.DATABASE_URL` and never logged.
- `connectDatabase()` and `checkDatabaseHealth()` verify PostgreSQL readiness via `SELECT 1`.
- `disconnectDatabase()` closes both Prisma and the `pg` connection pool cleanly on `SIGINT`/`SIGTERM`.

---

## 8. Future Integrations & Security Roadmap

### Cookie Authentication & CSRF Protection (Phase 1.3)

Because CORS is configured with `credentials: true` to support `HttpOnly` refresh/session cookies in Phase 1.3, state-changing endpoints using cookie authentication will require CSRF protection:

- `SameSite=Lax` or `SameSite=Strict` cookie attributes (with `Secure` in production)
- Double-submit CSRF token validation (or `Origin`/`Referer` verification + custom header / CSRF token middleware) on mutating routes (`POST`, `PUT`, `PATCH`, `DELETE`)

### Member 1 AI Service Integration (`src/integrations/ai/`, Phase 1.8)

- The Node.js backend will act as the sole gateway to Member 1's FastAPI service (`AI_SERVICE_URL`), enforcing timeouts, retries, response schema validation (Zod), and circuit/fallback handling so the frontend never calls Python directly.

### Storage Integration (`src/integrations/storage/`, Phase 1.7)

- Storage will be abstracted behind a provider interface (local disk during early development, S3-compatible object storage for production) with strict MIME-type, magic-byte, and file-size checks.

### IoT Integration (`src/integrations/iot/`, Future Phase)

- An MQTT adapter will subscribe to device telemetry topics, validate payloads with Zod, persist historical sensor readings via repositories, and trigger agricultural alerts asynchronously without blocking core farmer APIs.
