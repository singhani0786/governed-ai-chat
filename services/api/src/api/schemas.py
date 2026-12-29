import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiError(Exception):
    """Domain/HTTP error rendered using the Section 5 error envelope."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class ErrorDetail(BaseModel):
    code: str
    message: str
    trace_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class CreateConversationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("title")
    @classmethod
    def reject_blank_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("title must not be blank or whitespace-only")
        return stripped


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    items: list[ConversationResponse]
    next_cursor: str | None


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    turn_id: uuid.UUID
    role: str
    content: str
    sequence: int
    created_at: datetime


class ConversationDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse]
    next_cursor: str | None


class CreateMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=4000)
    client_request_id: uuid.UUID

    @field_validator("text")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be blank or whitespace-only")
        return stripped


class CitationResponse(BaseModel):
    label: str
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    title: str


class ToolCallSummaryResponse(BaseModel):
    id: uuid.UUID
    name: str
    status: str
    duration_ms: int
    cache_hit: bool


class SendMessageResponse(BaseModel):
    conversation_id: uuid.UUID
    turn_id: uuid.UUID
    status: str
    message: MessageResponse
    citations: list[CitationResponse]
    tool_calls: list[ToolCallSummaryResponse]
    trace_id: str



class TurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    status: str
    failure_code: str | None
    trace_id: str | None
    created_at: datetime
    completed_at: datetime | None