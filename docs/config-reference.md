# Configuration Reference (T13)

Every setting is classified as **Public** (safe to expose to browsers or logs) or **Secret** (backend/database only, never committed to git or shipped in browser JS/JSON).

## Backend Settings (`services/api`)

| Setting | Classification | Required? | Default / Example | Purpose & Validation Rule |
| --- | --- | --- | --- | --- |
| `DATABASE_URL` | **Secret** | Yes (at startup) | `postgresql+psycopg://app_runtime:<pw>@postgres:5432/app_db` | PostgreSQL connection string (`SecretStr`; redacted in startup errors). |
| `POSTGRES_PASSWORD` | **Secret** | Yes (Compose DB) | Placeholder in `.env.example` | Postgres superuser password used only by DB container/init. |
| `APP_MIGRATOR_PASSWORD` | **Secret** | Yes (Compose DB) | Placeholder in `.env.example` | Password for `app_migrator` DDL role. |
| `APP_RUNTIME_PASSWORD` | **Secret** | Yes (Compose DB) | Placeholder in `.env.example` | Password for `app_runtime` DML role. |
| `TOOLS_MIGRATOR_PASSWORD` | **Secret** | Yes (Compose DB) | Placeholder in `.env.example` | Password for `tools_migrator` DDL role. |
| `TOOLS_RUNTIME_PASSWORD` | **Secret** | Yes (Compose DB) | Placeholder in `.env.example` | Password for `tools_runtime` DML role. |
| `ENTRA_CLIENT_SECRET` | **Secret** | When `AUTH_MODE=entra` | Placeholder in `.env.example` | Confidential-client OBO credential (`SecretStr`, backend-only). |
| `AUTH_MODE` | **Public** | No | `local_dev` (`local_dev` or `entra`) | Selects local dev stub vs Entra JWT mode; unknown values rejected. |
| `LOCAL_DEV_PRINCIPAL` | **Public** (Dev flag) | No | `false` (`true` in local Compose) | Temporary local-only principal opt-in; forbidden when `AUTH_MODE=entra`. |
| `LOCAL_DEV_TENANT_ID` | **Public** (Dev label) | No | `local-dev-tenant` | Tenant label for local dev principal. |
| `LOCAL_DEV_OWNER_OID` | **Public** (Dev label) | No | `local-dev-user` | Owner label for local dev principal. |
| `APP_DISPLAY_NAME` | **Public** | No | `Workspace Chat API` | API title / public display label shown by `GET /v1/public-info`. |
| `CORS_ALLOW_ORIGINS` | **Public** | No | `""` (empty behind Nginx) | Comma-separated exact `http(s)://host[:port]` list; `*` is rejected. |
| `ENTRA_TENANT_ID` | **Public** | When `AUTH_MODE=entra` | `00000000-0000-0000-0000-000000000000` | Entra tenant GUID. |
| `ENTRA_CLIENT_ID` | **Public** | When `AUTH_MODE=entra` | `00000000-0000-0000-0000-000000000000` | API application client GUID. |

> **Unknown setting guard:** Unknown keys under `CHAT_API_*`, `AUTH_*`, or `CORS_*` are rejected at startup (`extra="forbid"`).

## Browser Runtime Settings (`web/public/config.json`)

Loaded at runtime via `GET /config.json` (`Cache-Control: no-store`). Never compiled into Vite `.js` bundles and strictly rejects secret keys (`clientSecret`, `databaseUrl`, `password`, `apiKey`).

| Key | Classification | Default / Example | Purpose |
| --- | --- | --- | --- |
| `displayName` | **Public** | `"Workspace Chat"` | UI navbar title and browser `<title>`. |
| `apiBaseUrl` | **Public** | `"/api"` | Relative API prefix proxied by Nginx (compose) or Vite (dev). |
| `auth.tenantId` | **Public** | `00000000-0000-0000-0000-000000000000` | Entra tenant ID for SPA login. |
| `auth.clientId` | **Public** | `00000000-0000-0000-0000-000000000000` | Entra SPA client ID (no secret). |
| `auth.redirectOrigin` | **Public** | `"http://localhost:8080"` | Exact browser redirect origin (`http://` or `https://`). |

## Local Origin & CORS Policy

- **Docker Compose (`http://localhost:8080`):** Single origin via Nginx (`/` serves SPA, `/api/` proxies to `http://api:8000/`). `CORS_ALLOW_ORIGINS` stays empty (`[]`).
- **Vite Dev Server (`http://localhost:5173`):** `web/vite.config.ts` proxies `/api` to `http://127.0.0.1:8000` (same-origin from browser view). If an external local frontend port calls FastAPI directly, set `CORS_ALLOW_ORIGINS=http://localhost:5173` explicitly.
