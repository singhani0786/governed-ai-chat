import os
import subprocess
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

MIGRATION_URL = os.environ.get("TEST_MIGRATION_URL")
RUNTIME_URL = os.environ.get("TEST_RUNTIME_URL")

pytestmark = pytest.mark.skipif(
    not MIGRATION_URL or not RUNTIME_URL,
    reason="TEST_MIGRATION_URL and TEST_RUNTIME_URL not set",
)


def _run_alembic(target: str) -> None:
    env = os.environ.copy()
    env["MIGRATION_DATABASE_URL"] = MIGRATION_URL or ""
    result = subprocess.run(
        ["alembic", "upgrade", target],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_upgrade_preserves_seeded_conversation_and_is_idempotent() -> None:
    _run_alembic("0001_initial")

    runtime_engine = create_engine(RUNTIME_URL or "")
    conv_id = uuid.uuid4()
    with runtime_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO conversations (id, tenant_id, owner_oid) "
                "VALUES (:id, :tenant, :owner)"
            ),
            {"id": conv_id, "tenant": "tenant-test", "owner": "user-a"},
        )

    _run_alembic("head")
    _run_alembic("head")

    with runtime_engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, title FROM conversations WHERE id = :id"),
            {"id": conv_id},
        ).one()
        assert row.id == conv_id
        assert row.title is None


def test_invalid_foreign_key_is_rejected() -> None:
    _run_alembic("head")
    runtime_engine = create_engine(RUNTIME_URL or "")

    with pytest.raises(IntegrityError), runtime_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO turns "
                "(id, conversation_id, tenant_id, owner_oid, client_request_id, status) "
                "VALUES (:id, :cid, :tenant, :owner, :req, 'running')"
            ),
            {
                "id": uuid.uuid4(),
                "cid": uuid.uuid4(),
                "tenant": "tenant-test",
                "owner": "user-a",
                "req": uuid.uuid4(),
            },
        )


def test_duplicate_turn_request_id_is_rejected() -> None:
    _run_alembic("head")
    runtime_engine = create_engine(RUNTIME_URL or "")
    conv_id = uuid.uuid4()
    req_id = uuid.uuid4()

    with runtime_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO conversations (id, tenant_id, owner_oid, title) "
                "VALUES (:id, :tenant, :owner, 'Test chat')"
            ),
            {"id": conv_id, "tenant": "tenant-test", "owner": "user-a"},
        )
        conn.execute(
            text(
                "INSERT INTO turns "
                "(id, conversation_id, tenant_id, owner_oid, client_request_id, status) "
                "VALUES (:id, :cid, :tenant, :owner, :req, 'running')"
            ),
            {
                "id": uuid.uuid4(),
                "cid": conv_id,
                "tenant": "tenant-test",
                "owner": "user-a",
                "req": req_id,
            },
        )

    with pytest.raises(IntegrityError), runtime_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO turns "
                "(id, conversation_id, tenant_id, owner_oid, client_request_id, status) "
                "VALUES (:id, :cid, :tenant, :owner, :req, 'running')"
            ),
            {
                "id": uuid.uuid4(),
                "cid": conv_id,
                "tenant": "tenant-test",
                "owner": "user-a",
                "req": req_id,
            },
        )


def test_runtime_role_cannot_create_tables() -> None:
    _run_alembic("head")
    runtime_engine = create_engine(RUNTIME_URL or "")

    with pytest.raises(ProgrammingError), runtime_engine.begin() as conn:
        conn.execute(text("CREATE TABLE rogue_table (id INT PRIMARY KEY)"))