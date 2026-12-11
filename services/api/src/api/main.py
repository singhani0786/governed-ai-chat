import json
import logging
import time
import uuid

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger("api.access")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


class EchoRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("text")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank or whitespace-only")
        return value


class EchoResponse(BaseModel):
    text: str
    request_id: str


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="API Service")

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        log_entry = {
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
        }
        logger.info(json.dumps(log_entry))
        return response

    @app.get("/health/live")
    def health_live() -> dict[str, str]:
        return {"status": "ok", "service": "api"}

    @app.post("/dev/echo", response_model=EchoResponse)
    def dev_echo(payload: EchoRequest) -> EchoResponse:
        return EchoResponse(
            text=payload.text,
            request_id=str(uuid.uuid4()),
        )

    return app


app = create_app()