import os
import subprocess
import threading
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api import repositories
from api.db import get_db
from api.main import create_app
from api.models import Message, Turn
from api.principal import Principal, get_current_principal

MIGRATION_URL = os.environ.get("TEST_MIGRATION_URL")
RUNTIME_URL = os.environ.get("TEST_RUNTIME_URL")

requires_db = pytest.mark.skipif(
    not MIGRATION_URL or not RUNTIME_URL,
    reason="TEST_MIGRATION_URL and TEST_RUNTIME_URL not set",
)


def _fake_db() -> Iterator[None]:
    yield None


def _unit_client() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db] = _fake_db
    return TestClient(app)


def _client_for_principal(tenant_id: str, owner_oid: str) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        tenant_id=tenant_id,
        owner_oid=owner_oid,
    )
    return TestClient(app)


def test_conversations_requires_local_dev_principal_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LOCAL_DEV_PRINCIPAL", raising=False)
    client = TestClient(create_app())

    response = client.post("/v1/conversations", json={"title": "Blocked"})
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "unauthorized"
    assert len(body["error"]["trace_id"]) == 32


def test_create_conversation_rejects_client_owner_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")
    client = _unit_client()

    response = client.post(
        "/v1/conversations",
        json={"title": "My chat", "owner_oid": "attacker"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("payload", [{"title": "   "}, {"title": "a" * 101}])
def test_create_conversation_rejects_invalid_title(
    monkeypatch: pytest.MonkeyPatch,
    payload: dict[str, str],
) -> None:
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")
    client = _unit_client()

    response = client.post("/v1/conversations", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize("limit", [0, 51])
def test_list_conversations_rejects_out_of_bounds_limit(
    monkeypatch: pytest.MonkeyPatch,
    limit: int,
) -> None:
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")
    client = _unit_client()

    response = client.get(f"/v1/conversations?limit={limit}")
    assert response.status_code == 422


def test_get_conversation_rejects_invalid_uuid_and_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")
    client = _unit_client()

    bad_id = client.get("/v1/conversations/not-a-uuid")
    bad_limit = client.get(f"/v1/conversations/{uuid.uuid4()}?limit=101")
    assert bad_id.status_code == 422
    assert bad_limit.status_code == 422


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
def test_empty_account_returns_200_empty_items(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t10", f"empty-{uuid.uuid4().hex}")

    response = client.get("/v1/conversations")
    assert response.status_code == 200
    assert response.json() == {"items": [], "next_cursor": None}


@requires_db
def test_create_and_retrieve_conversation_returns_201_and_uuid(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t10", f"user-{uuid.uuid4().hex}")

    created = client.post("/v1/conversations", json={"title": "First chat"})
    assert created.status_code == 201
    created_body = created.json()
    conv_id = uuid.UUID(created_body["id"])
    assert created_body["title"] == "First chat"

    fetched = client.get(f"/v1/conversations/{conv_id}")
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["id"] == str(conv_id)
    assert fetched_body["messages"] == []
    assert fetched_body["next_cursor"] is None


@requires_db
def test_unknown_and_other_owner_conversation_returns_404(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    owner_a = _client_for_principal("tenant-t10", f"owner-a-{uuid.uuid4().hex}")
    owner_b = _client_for_principal("tenant-t10", f"owner-b-{uuid.uuid4().hex}")

    created = owner_a.post("/v1/conversations", json={"title": "Private chat"})
    assert created.status_code == 201
    conv_id = created.json()["id"]

    unknown_resp = owner_a.get(f"/v1/conversations/{uuid.uuid4()}")
    other_get = owner_b.get(f"/v1/conversations/{conv_id}")
    other_list = owner_b.get("/v1/conversations")

    assert unknown_resp.status_code == 404
    assert unknown_resp.json()["error"]["code"] == "not_found"
    assert other_get.status_code == 404
    assert other_get.json()["error"]["code"] == "not_found"
    assert other_list.status_code == 200
    assert other_list.json() == {"items": [], "next_cursor": None}


@requires_db
def test_pagination_three_conversations_page_size_two_and_stable_order(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t10", f"pager-{uuid.uuid4().hex}")

    created_ids: list[str] = []
    for idx in range(1, 4):
        resp = client.post("/v1/conversations", json={"title": f"Conv {idx}"})
        assert resp.status_code == 201
        created_ids.append(resp.json()["id"])

    page1_a = client.get("/v1/conversations?limit=2")
    page1_b = client.get("/v1/conversations?limit=2")
    assert page1_a.status_code == 200
    assert page1_a.json() == page1_b.json()

    page1_body = page1_a.json()
    assert len(page1_body["items"]) == 2
    assert page1_body["next_cursor"] is not None

    page2 = client.get(
        "/v1/conversations",
        params={"limit": 2, "cursor": page1_body["next_cursor"]},
    )
    assert page2.status_code == 200
    page2_body = page2.json()
    assert len(page2_body["items"]) == 1
    assert page2_body["next_cursor"] is None

    returned_ids = [item["id"] for item in page1_body["items"] + page2_body["items"]]
    assert len(set(returned_ids)) == 3
    assert set(returned_ids) == set(created_ids)


@requires_db
def test_invalid_cursor_returns_422(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t10", f"cursor-{uuid.uuid4().hex}")

    response = client.get("/v1/conversations?cursor=not-valid-cursor")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_cursor"


@requires_db
def test_get_conversation_paginates_messages(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    tenant_id = "tenant-t10"
    owner_oid = f"msg-{uuid.uuid4().hex}"
    client = _client_for_principal(tenant_id, owner_oid)

    created = client.post("/v1/conversations", json={"title": "With messages"})
    assert created.status_code == 201
    conv_id = uuid.UUID(created.json()["id"])

    engine = create_engine(db_env)
    with Session(engine) as session:
        turn = Turn(
            conversation_id=conv_id,
            tenant_id=tenant_id,
            owner_oid=owner_oid,
            client_request_id=uuid.uuid4(),
            status="completed",
        )
        session.add(turn)
        session.flush()
        session.add_all(
            [
                Message(
                    conversation_id=conv_id,
                    turn_id=turn.id,
                    role="user",
                    content="Hello",
                    sequence=1,
                ),
                Message(
                    conversation_id=conv_id,
                    turn_id=turn.id,
                    role="assistant",
                    content="Hi there",
                    sequence=2,
                ),
                Message(
                    conversation_id=conv_id,
                    turn_id=turn.id,
                    role="user",
                    content="Second question",
                    sequence=3,
                ),
            ]
        )
        session.commit()

    page1 = client.get(f"/v1/conversations/{conv_id}?limit=2")
    assert page1.status_code == 200
    body1 = page1.json()
    assert [m["sequence"] for m in body1["messages"]] == [1, 2]
    assert body1["next_cursor"] is not None

    page2 = client.get(
        f"/v1/conversations/{conv_id}",
        params={"limit": 2, "cursor": body1["next_cursor"]},
    )
    assert page2.status_code == 200
    body2 = page2.json()
    assert [m["sequence"] for m in body2["messages"]] == [3]
    assert body2["next_cursor"] is None



@pytest.mark.parametrize(
    "payload",
    [
        {"text": "   ", "client_request_id": str(uuid.uuid4())},
        {
            "text": "hello",
            "client_request_id": str(uuid.uuid4()),
            "owner_oid": "attacker",
        },
    ],
)
def test_send_message_rejects_blank_or_invalid_payload(
    monkeypatch: pytest.MonkeyPatch,
    payload: dict[str, object],
) -> None:
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")
    client = _unit_client()

    response = client.post(
        f"/v1/conversations/{uuid.uuid4()}/messages",
        json=payload,
    )
    assert response.status_code == 422


@requires_db
def test_send_message_persists_user_and_fixture_reply(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t11", f"msg-user-{uuid.uuid4().hex}")

    conv_resp = client.post("/v1/conversations", json={"title": "Fixture chat"})
    assert conv_resp.status_code == 201
    conv_id = conv_resp.json()["id"]

    req_id = str(uuid.uuid4())
    msg_resp = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello fixture", "client_request_id": req_id},
    )
    assert msg_resp.status_code == 200
    body = msg_resp.json()
    assert body["conversation_id"] == conv_id
    assert body["status"] == "completed"
    assert body["citations"] == []
    assert body["tool_calls"] == []
    assert body["message"]["role"] == "assistant"
    assert "[Fixture reply]" in body["message"]["content"]
    assert "Hello fixture" in body["message"]["content"]

    detail = client.get(f"/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    messages = detail.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello fixture"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["id"] == body["message"]["id"]


@requires_db
def test_send_message_idempotent_replay_does_not_duplicate(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    client = _client_for_principal("tenant-t11", f"replay-{uuid.uuid4().hex}")

    conv_id = client.post("/v1/conversations", json={"title": "Replay"}).json()["id"]
    req_id = str(uuid.uuid4())

    first = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Ping", "client_request_id": req_id},
    )
    second = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Ping", "client_request_id": req_id},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["turn_id"] == second.json()["turn_id"]
    assert first.json()["message"]["id"] == second.json()["message"]["id"]

    messages = client.get(f"/v1/conversations/{conv_id}").json()["messages"]
    assert len(messages) == 2


@requires_db
def test_send_message_to_unknown_or_other_owner_returns_404(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    owner_a = _client_for_principal("tenant-t11", f"a-{uuid.uuid4().hex}")
    owner_b = _client_for_principal("tenant-t11", f"b-{uuid.uuid4().hex}")

    conv_id = owner_a.post("/v1/conversations", json={"title": "Private"}).json()["id"]
    payload = {"text": "Sneak in", "client_request_id": str(uuid.uuid4())}

    unknown = owner_a.post(f"/v1/conversations/{uuid.uuid4()}/messages", json=payload)
    other = owner_b.post(f"/v1/conversations/{conv_id}/messages", json=payload)
    assert unknown.status_code == 404
    assert other.status_code == 404



@requires_db
def test_replay_completed_request_does_not_reinvoke_reply_fn(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    calls: list[str] = []

    def spy_reply(text: str) -> str:
        calls.append(text)
        return f"[Fixture reply] Spy: {text}"

    monkeypatch.setattr(repositories, "generate_fixture_reply", spy_reply)
    client = _client_for_principal("tenant-t12", f"replay-spy-{uuid.uuid4().hex}")

    conv_id = client.post("/v1/conversations", json={"title": "Spy replay"}).json()["id"]
    req_id = str(uuid.uuid4())

    first = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello once", "client_request_id": req_id},
    )
    second = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hello once", "client_request_id": req_id},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["message"]["id"] == second.json()["message"]["id"]
    assert len(calls) == 1
    assert len(client.get(f"/v1/conversations/{conv_id}").json()["messages"]) == 2


@requires_db
def test_simultaneous_requests_same_id_create_one_turn_and_409(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    started = threading.Event()
    release = threading.Event()
    calls: list[str] = []

    def slow_reply(text: str) -> str:
        calls.append(text)
        started.set()
        release.wait(timeout=5)
        return f"[Fixture reply] Slow: {text}"

    monkeypatch.setattr(repositories, "generate_fixture_reply", slow_reply)
    tenant = "tenant-t12"
    owner = f"race-{uuid.uuid4().hex}"
    setup_client = _client_for_principal(tenant, owner)
    conv_id = setup_client.post("/v1/conversations", json={"title": "Race"}).json()["id"]
    req_id = str(uuid.uuid4())

    def send_once() -> int:
        c = _client_for_principal(tenant, owner)
        resp = c.post(
            f"/v1/conversations/{conv_id}/messages",
            json={"text": "Concurrent", "client_request_id": req_id},
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        future1 = pool.submit(send_once)
        assert started.wait(timeout=5)
        future2 = pool.submit(send_once)
        status2 = future2.result(timeout=5)
        release.set()
        status1 = future1.result(timeout=5)

    assert status1 == 200
    assert status2 == 409
    assert len(calls) == 1
    assert len(setup_client.get(f"/v1/conversations/{conv_id}").json()["messages"]) == 2


@requires_db
def test_failed_turn_has_explicit_status_and_no_invented_answer(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)

    def failing_reply(_text: str) -> str:
        raise RuntimeError("simulated reply outage")

    monkeypatch.setattr(repositories, "generate_fixture_reply", failing_reply)
    tenant = "tenant-t12"
    owner = f"fail-{uuid.uuid4().hex}"
    client = _client_for_principal(tenant, owner)
    conv_id = client.post("/v1/conversations", json={"title": "Failure"}).json()["id"]
    req_id = str(uuid.uuid4())

    failed = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Will fail", "client_request_id": req_id},
    )
    assert failed.status_code == 503
    assert failed.json()["error"]["code"] == "reply_failed"

    detail = client.get(f"/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    assert detail.json()["messages"] == []

    engine = create_engine(db_env)
    with Session(engine) as session:
        turn_row = session.query(Turn).filter(
            Turn.conversation_id == uuid.UUID(conv_id),
            Turn.client_request_id == uuid.UUID(req_id),
        ).one()
        assert turn_row.status == "failed"
        assert turn_row.failure_code == "reply_failed"
        turn_id = turn_row.id

    turn_resp = client.get(f"/v1/conversations/{conv_id}/turns/{turn_id}")
    assert turn_resp.status_code == 200
    assert turn_resp.json()["status"] == "failed"
    assert turn_resp.json()["failure_code"] == "reply_failed"

    replay_failed = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Will fail", "client_request_id": req_id},
    )
    assert replay_failed.status_code == 409
    assert replay_failed.json()["error"]["code"] == "turn_failed"


@requires_db
def test_get_turn_status_unknown_or_other_owner_returns_404(
    monkeypatch: pytest.MonkeyPatch,
    db_env: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", db_env)
    owner_a = _client_for_principal("tenant-t12", f"ta-{uuid.uuid4().hex}")
    owner_b = _client_for_principal("tenant-t12", f"tb-{uuid.uuid4().hex}")

    conv_id = owner_a.post("/v1/conversations", json={"title": "Owned"}).json()["id"]
    turn_id = owner_a.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"text": "Hi", "client_request_id": str(uuid.uuid4())},
    ).json()["turn_id"]

    assert owner_a.get(f"/v1/conversations/{conv_id}/turns/{turn_id}").status_code == 200
    assert owner_b.get(f"/v1/conversations/{conv_id}/turns/{turn_id}").status_code == 404