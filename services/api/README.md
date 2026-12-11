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