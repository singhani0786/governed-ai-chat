# API Service

Minimal FastAPI service with a health check endpoint.

## Supported Python Version

- Python `3.14` (verified on `3.14.7`, pinned in `.python-version` and `pyproject.toml`).

## Install from Lockfile

```zsh
cd services/api
uv sync --locked
```

## Start on Loopback Port 8000

```zsh
cd services/api
uv run uvicorn api.main:app --host 127.0.0.1 --port 8000
```

## Check with `curl`

```zsh
curl -i http://127.0.0.1:8000/health/live
```

Expected response: `HTTP/1.1 200 OK` with `{"status":"ok","service":"api"}`.


## Database Migrations (Alembic)

Schema changes are versioned with Alembic in `services/api/alembic/`.
Use the **migration role** (`app_migrator`) for `alembic upgrade head`, never the runtime role (`app_runtime`) or a superuser.

### Run Migrations on `app_db`

```zsh
set -a && source .env && set +a
docker compose up -d postgres
docker run --rm --network governed-ai-chat_default \
  -v "$PWD/services/api:/app" -w /app \
  -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
  -e MIGRATION_DATABASE_URL="postgresql+psycopg://app_migrator:${APP_MIGRATOR_PASSWORD}@postgres:5432/app_db" \
  python:3.14-slim \
  sh -c "pip install -q uv && uv sync --locked && uv run alembic upgrade head"
```

### Run Migration Tests on Separate `app_test_db`

```zsh
docker run --rm --network governed-ai-chat_default \
  -v "$PWD/services/api:/app" -w /app \
  -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
  -e TEST_MIGRATION_URL="postgresql+psycopg://app_migrator:${APP_MIGRATOR_PASSWORD}@postgres:5432/app_test_db" \
  -e TEST_RUNTIME_URL="postgresql+psycopg://app_runtime:${APP_RUNTIME_PASSWORD}@postgres:5432/app_test_db" \
  python:3.14-slim \
  sh -c "pip install -q uv && uv sync --locked && uv run pytest -v"
```