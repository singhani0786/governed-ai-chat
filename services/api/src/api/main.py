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
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from api import repositories
from api.config import load_public_http_settings, load_settings
from api.db import get_db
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


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "trace_id": uuid.uuid4().hex,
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
    async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            422,
            "validation_error",
            "Invalid request parameters or payload.",
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "http_error"
        return _error_response(exc.status_code, code, str(exc.detail))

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
        conversation_id: uuid.UUID,
        payload: CreateMessageRequest,
        principal: Annotated[Principal, Depends(get_current_principal)],
        db: Annotated[Session, Depends(get_db)],
    ) -> SendMessageResponse:
        trace_id = uuid.uuid4().hex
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