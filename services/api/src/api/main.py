import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Body, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from api import repositories
from api.config import load_public_http_settings, load_settings
from api.db import check_database_ready, get_db
from api.principal import Principal, get_current_principal
from api.schemas import (
    ApiError,
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationResponse,
    CreateConversationRequest,
    CreateMessageRequest,
    MessageResponse,
    SendMessageResponse,
    TurnResponse,
)

logger = logging.getLogger("api.access")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    429: "rate_limited",
    503: "service_unavailable",
}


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


def _get_trace_id(request: Request) -> str:
    trace_id = getattr(request.state, "trace_id", None)
    if isinstance(trace_id, str) and trace_id:
        return trace_id
    trace_id = uuid.uuid4().hex
    request.state.trace_id = trace_id
    return trace_id


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    *,
    error_type: str | None = None,
) -> JSONResponse:
    trace_id = _get_trace_id(request)
    request.state.error_code = code
    if error_type is not None:
        request.state.error_type = error_type
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "trace_id": trace_id,
            }
        },
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    public_settings = load_public_http_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Validate all required runtime secrets and settings before accepting traffic.
        _app.state.settings = load_settings()
        yield

    app = FastAPI(title=public_settings.app_display_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=public_settings.cors_allow_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return _error_response(
            request,
            exc.status_code,
            exc.code,
            exc.message,
            error_type=getattr(request.state, "error_type", None),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            request,
            422,
            "validation_error",
            "Invalid request parameters or payload.",
            error_type="RequestValidationError",
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = _HTTP_STATUS_CODES.get(exc.status_code, "http_error")
        return _error_response(
            request,
            exc.status_code,
            code,
            str(exc.detail),
            error_type=type(exc).__name__,
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        return _error_response(
            request,
            503,
            "database_unavailable",
            "Database is unavailable. Please try again shortly.",
            error_type=type(exc).__name__,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return _error_response(
            request,
            500,
            "internal_error",
            "An unexpected error occurred. Please try again shortly.",
            error_type=type(exc).__name__,
        )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        trace_id = uuid.uuid4().hex
        request.state.trace_id = trace_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.error(
                json.dumps(
                    {
                        "trace_id": trace_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status": 500,
                        "duration_ms": duration_ms,
                        "error_type": type(exc).__name__,
                    }
                )
            )
            raise

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        log_entry: dict[str, object] = {
            "trace_id": trace_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
        }
        error_code = getattr(request.state, "error_code", None)
        error_type = getattr(request.state, "error_type", None)
        if error_code:
            log_entry["error_code"] = error_code
        if error_type:
            log_entry["error_type"] = error_type
        logger.info(json.dumps(log_entry))
        return response

    @app.get("/health/live")
    def health_live() -> dict[str, str]:
        return {"status": "ok", "service": "api"}

    @app.get("/health/ready")
    def health_ready(
        request: Request,
        db: Annotated[Session, Depends(get_db)],
    ) -> dict[str, object]:
        try:
            check_database_ready(db)
        except SQLAlchemyError as exc:
            request.state.error_type = type(exc).__name__
            raise ApiError(
                status_code=503,
                code="database_unavailable",
                message="Database is unavailable.",
            ) from None
        return {"status": "ok", "service": "api", "checks": {"database": "ok"}}

    @app.get("/v1/public-info")
    def public_info() -> dict[str, str]:
        return {
            "display_name": public_settings.app_display_name,
            "auth_mode": public_settings.auth_mode,
        }

    @app.post("/dev/echo", response_model=EchoResponse)
    def dev_echo(payload: EchoRequest) -> EchoResponse:
        return EchoResponse(
            text=payload.text,
            request_id=str(uuid.uuid4()),
        )

    @app.post(
        "/v1/conversations",
        response_model=ConversationResponse,
        status_code=201,
    )
    def create_conversation(
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
        payload: Annotated[CreateConversationRequest | None, Body()] = None,
    ) -> ConversationResponse:
        title = payload.title if payload is not None else None
        conversation = repositories.create_conversation(
            db,
            tenant_id=principal.tenant_id,
            owner_oid=principal.owner_oid,
            title=title,
        )
        return ConversationResponse.model_validate(conversation)

    @app.get("/v1/conversations", response_model=ConversationListResponse)
    def list_conversations(
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
        cursor: Annotated[str | None, Query()] = None,
    ) -> ConversationListResponse:
        items, next_cursor = repositories.list_conversations(
            db,
            tenant_id=principal.tenant_id,
            owner_oid=principal.owner_oid,
            limit=limit,
            cursor=cursor,
        )
        return ConversationListResponse(
            items=[ConversationResponse.model_validate(item) for item in items],
            next_cursor=next_cursor,
        )

    @app.get(
        "/v1/conversations/{conversation_id}",
        response_model=ConversationDetailResponse,
    )
    def get_conversation(
        conversation_id: uuid.UUID,
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
        cursor: Annotated[str | None, Query()] = None,
    ) -> ConversationDetailResponse:
        conversation, messages, next_cursor = (
            repositories.get_conversation_with_messages(
                db,
                tenant_id=principal.tenant_id,
                owner_oid=principal.owner_oid,
                conversation_id=conversation_id,
                limit=limit,
                cursor=cursor,
            )
        )
        return ConversationDetailResponse(
            id=conversation.id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=[MessageResponse.model_validate(msg) for msg in messages],
            next_cursor=next_cursor,
        )

    @app.post(
        "/v1/conversations/{conversation_id}/messages",
        response_model=SendMessageResponse,
    )
    def send_message(
        request: Request,
        conversation_id: uuid.UUID,
        payload: CreateMessageRequest,
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
    ) -> SendMessageResponse:
        trace_id = _get_trace_id(request)
        turn, reply = repositories.create_fixture_turn_and_messages(
            db,
            tenant_id=principal.tenant_id,
            owner_oid=principal.owner_oid,
            conversation_id=conversation_id,
            client_request_id=payload.client_request_id,
            text=payload.text,
            trace_id=trace_id,
        )
        return SendMessageResponse(
            conversation_id=conversation_id,
            turn_id=turn.id,
            status=turn.status,
            message=MessageResponse.model_validate(reply),
            citations=[],
            tool_calls=[],
            trace_id=turn.trace_id or trace_id,
        )

    @app.get(
        "/v1/conversations/{conversation_id}/turns/{turn_id}",
        response_model=TurnResponse,
    )
    def get_turn_status(
        conversation_id: uuid.UUID,
        turn_id: uuid.UUID,
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
    ) -> TurnResponse:
        turn = repositories.get_turn(
            db,
            tenant_id=principal.tenant_id,
            owner_oid=principal.owner_oid,
            conversation_id=conversation_id,
            turn_id=turn_id,
        )
        return TurnResponse.model_validate(turn)

    return app


app = create_app()