FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir uv \
    && addgroup --system app \
    && adduser --system --ingroup app app

COPY pyproject.toml uv.lock .python-version README.md alembic.ini ./
COPY src ./src
COPY alembic ./alembic

RUN uv sync --locked --no-dev --no-editable \
    && chown -R app:app /app

USER app

EXPOSE 8000

CMD [".venv/bin/uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]