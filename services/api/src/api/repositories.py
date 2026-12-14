import base64
import binascii
import json
import uuid
from datetime import datetime

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from api.models import Conversation, Message
from api.schemas import ApiError


def _encode_conversation_cursor(updated_at: datetime, conv_id: uuid.UUID) -> str:
    payload = json.dumps({"updated_at": updated_at.isoformat(), "id": str(conv_id)})
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def _decode_conversation_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TypeError("cursor must be a JSON object")
        updated_at = datetime.fromisoformat(data["updated_at"])
        conv_id = uuid.UUID(data["id"])
    except (binascii.Error, UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
        raise ApiError(
            status_code=422,
            code="invalid_cursor",
            message="Invalid pagination cursor.",
        ) from exc
    return updated_at, conv_id


def _encode_message_cursor(sequence: int) -> str:
    payload = json.dumps({"sequence": sequence})
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def _decode_message_cursor(cursor: str) -> int:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TypeError("cursor must be a JSON object")
        sequence = data["sequence"]
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
    except (binascii.Error, UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
        raise ApiError(
            status_code=422,
            code="invalid_cursor",
            message="Invalid pagination cursor.",
        ) from exc
    return sequence


def create_conversation(
    db: Session,
    *,
    tenant_id: str,
    owner_oid: str,
    title: str | None,
) -> Conversation:
    conversation = Conversation(
        tenant_id=tenant_id,
        owner_oid=owner_oid,
        title=title,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def list_conversations(
    db: Session,
    *,
    tenant_id: str,
    owner_oid: str,
    limit: int,
    cursor: str | None = None,
) -> tuple[list[Conversation], str | None]:
    stmt = select(Conversation).where(
        Conversation.tenant_id == tenant_id,
        Conversation.owner_oid == owner_oid,
    )
    if cursor is not None:
        cursor_updated_at, cursor_id = _decode_conversation_cursor(cursor)
        stmt = stmt.where(
            tuple_(Conversation.updated_at, Conversation.id)
            < (cursor_updated_at, cursor_id)
        )

    stmt = stmt.order_by(
        Conversation.updated_at.desc(),
        Conversation.id.desc(),
    ).limit(limit + 1)

    rows = list(db.scalars(stmt).all())
    has_more = len(rows) > limit
    items = rows[:limit]
    next_cursor = (
        _encode_conversation_cursor(items[-1].updated_at, items[-1].id)
        if has_more and items
        else None
    )
    return items, next_cursor


def get_conversation_with_messages(
    db: Session,
    *,
    tenant_id: str,
    owner_oid: str,
    conversation_id: uuid.UUID,
    limit: int,
    cursor: str | None = None,
) -> tuple[Conversation, list[Message], str | None]:
    conv_stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.tenant_id == tenant_id,
        Conversation.owner_oid == owner_oid,
    )
    conversation = db.scalars(conv_stmt).first()
    if conversation is None:
        raise ApiError(
            status_code=404,
            code="not_found",
            message="Conversation not found.",
        )

    msg_stmt = (
        select(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            Message.conversation_id == conversation.id,
            Conversation.tenant_id == tenant_id,
            Conversation.owner_oid == owner_oid,
        )
    )
    if cursor is not None:
        cursor_sequence = _decode_message_cursor(cursor)
        msg_stmt = msg_stmt.where(Message.sequence > cursor_sequence)

    msg_stmt = msg_stmt.order_by(
        Message.sequence.asc(),
        Message.id.asc(),
    ).limit(limit + 1)

    msg_rows = list(db.scalars(msg_stmt).all())
    has_more = len(msg_rows) > limit
    messages = msg_rows[:limit]
    next_cursor = (
        _encode_message_cursor(messages[-1].sequence)
        if has_more and messages
        else None
    )
    return conversation, messages, next_cursor