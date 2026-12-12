import pytest
from fastapi.testclient import TestClient

from api.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_health_live_returns_ok(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.status_code == 500
    assert response.json() == {"status": "ok", "service": "api"}


def test_unknown_route_returns_404(client: TestClient) -> None:
    response = client.get("/unknown")
    assert response.status_code == 404


def test_echo_valid_returns_unique_request_ids(client: TestClient) -> None:
    r1 = client.post("/dev/echo", json={"text": "hello world"})
    r2 = client.post("/dev/echo", json={"text": "hello world"})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["text"] == "hello world"
    assert r1.json()["request_id"] != r2.json()["request_id"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": ""},
        {"text": "   "},
        {"text": "a" * 4001},
        {"text": 123},
    ],
)
def test_echo_rejects_invalid_inputs_with_422(
    client: TestClient, payload: dict[str, object]
) -> None:
    response = client.post("/dev/echo", json=payload)
    assert response.status_code == 422


def test_echo_rejects_malformed_json_with_422(client: TestClient) -> None:
    response = client.post(
        "/dev/echo",
        content="{bad json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422