import json
import logging
import os
import subprocess
import uuid
from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from api.db import get_db
from api.main import create_app
from api.principal import Principal, get_current_principal
from api.schemas import ErrorResponse

MIGRATION_URL = os.environ.get("TEST_MIGRATION_URL")
RUNTIME_URL = os.environ.get("TEST_RUNTIME_URL")

requires_db = pytest.mark.skipif(
    not MIGRATION_URL or not RUNTIME_URL,
    reason="TEST_MIGRATION_URL and TEST_RUNTIME_URL not set",
)


class _BrokenSession:
    def execute(self, _stmt: object) -> None:
        raise OperationalError(
            "SELECT 1",
            {},
            Exception("connection refused postgresql://app_runtime:SuperSecret@postgres/app_db"),
        )


def _broken_db() -> Iterator[_BrokenSession]:
    yield _BrokenSession()


def _assert_error_envelope(response, expected_status: int, expected_code: str) -> str:
    assert response.status_code == expected_status
    parsed = ErrorResponse.model_validate(response.json())
    assert parsed.error.code == expected_code
    assert len(parsed.error.trace_id) == 32
    return parsed.error.trace_id


@pytest.mark.parametrize(
    ("status_code", "expected_code"),
    [
        (400, "bad_request"),
        (403, "forbidden"),
        (409, "conflict"),
        (429, "rate_limited"),
        (503, "service_unavailable"),
    ],
)
def test_http_error_statuses_use_section_5_envelope(
    status_code: int, expected_code: str
) -> None:
    app = create_app()

    @app.get("/_test/error")
    def trigger_error() -> None:
        raise HTTPException(status_code=status_code, detail="Contract error test")

    client = TestClient(app)
    res = client.get("/_test/error")
    _assert_error_envelope(res, status_code, expected_code)


def test_core_401_404_422_and_503_envelopes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LOCAL_DEV_PRINCIPAL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    client = TestClient(create_app())

    _assert_error_envelope(client.post("/v1/conversations", json={}), 401, "unauthorized")
    _assert_error_envelope(client.get("/does-not-exist"), 404, "not_found")
    _assert_error_envelope(
        client.post("/dev/echo", json={"text": "   "}), 422, "validation_error"
    )
    _assert_error_envelope(client.get("/health/ready"), 503, "database_unavailable")


def test_database_outage_leaves_live_200_ready_503_and_logs_trace_without_secret(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = create_app()
    app.dependency_overrides[get_db] = _broken_db
    client = TestClient(app)

    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json() == {"status": "ok", "service": "api"}

    with caplog.at_level(logging.INFO, logger="api.access"):
        ready = client.get("/health/ready")

    trace_id = _assert_error_envelope(ready, 503, "database_unavailable")
    assert "SuperSecret" not in ready.text

    entries = [json.loads(record.message) for record in caplog.records if record.name == "api.access"]
    matching = [entry for entry in entries if entry.get("trace_id") == trace_id]
    assert len(matching) == 1
    assert matching[0]["status"] == 503
    assert matching[0]["error_code"] == "database_unavailable"
    assert matching[0]["error_type"] == "OperationalError"
    assert "SuperSecret" not in json.dumps(matching[0])


@requires_db
def test_end_to_end_contract_create_list_message_duplicate_and_outage() -> None:
    assert RUNTIME_URL is not None
    engine = create_engine(RUNTIME_URL)

    def _override_db() -> Iterator[Session]:
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        tenant_id="tenant-contract",
        owner_oid=f"user-{uuid.uuid4().hex}",
    )
    client = TestClient(app)

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {
        "status": "ok",
        "service": "api",
        "checks": {"database": "ok"},
    }

    created = client.post("/v1/conversations", json={"title": "Contract Demo"})
    assert created.status_code == 201
    conv_id = created.json()["id"]

    listed = client.get("/v1/conversations")
    assert listed.status_code == 200
    assert any(item["id"] == conv_id for item in listed.json()["items"])

    req_id = str(uuid.uuid4())
    msg1 = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello contract", "client_request_id": req_id},
    )
    msg2 = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello contract", "client_request_id": req_id},
    )
    assert msg1.status_code == 200
    assert msg2.status_code == 200
    assert msg1.json()["turn_id"] == msg2.json()["turn_id"]
    assert msg1.json()["message"]["id"] == msg2.json()["message"]["id"]

    detail = client.get(f"/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 2

    # Simulate database outage after normal persistence
    app.dependency_overrides[get_db] = _broken_db
    outage_list = client.get("/v1/conversations")
    _assert_error_envelope(outage_list, 503, "database_unavailable")

    @pytest.fixture(scope="module")
def db_env() -> str:
    env = os.environ.copy()
    env["MIGRATION_DATABASE_URL"] = MIGRATION_URL or ""
    result = subprocess.run(
        ["alembic", "upgrade", "head"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return RUNTIME_URL or ""


@requires_db
def test_end_to_end_contract_create_list_message_duplicate_and_outage(
    db_env: str,
) -> None:
    engine = create_engine(db_env)

    def _override_db() -> Iterator[Session]:
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        tenant_id="tenant-contract",
        owner_oid=f"user-{uuid.uuid4().hex}",
    )
    client = TestClient(app)

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {
        "status": "ok",
        "service": "api",
        "checks": {"database": "ok"},
    }

    created = client.post("/v1/conversations", json={"title": "Contract Demo"})
    assert created.status_code == 201
    conv_id = created.json()["id"]

    listed = client.get("/v1/conversations")
    assert listed.status_code == 200
    assert any(item["id"] == conv_id for item in listed.json()["items"])

    req_id = str(uuid.uuid4())
    msg1 = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello contract", "client_request_id": req_id},
    )
    msg2 = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello contract", "client_request_id": req_id},
    )
    assert msg1.status_code == 200
    assert msg2.status_code == 200
    assert msg1.json()["turn_id"] == msg2.json()["turn_id"]
    assert msg1.json()["message"]["id"] == msg2.json()["message"]["id"]

    detail = client.get(f"/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 2

    # Simulate database outage after normal persistence
    app.dependency_overrides[get_db] = _broken_db
    outage_list = client.get("/v1/conversations")
    _assert_error_envelope(outage_list, 503, "database_unavailable")