import pytest
from fastapi.testclient import TestClient

from api.config import ConfigurationError, load_settings
from api.main import create_app


def test_missing_database_url_fails_startup_with_redacted_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ConfigurationError) as exc_info, TestClient(create_app()):
        pass

    message = str(exc_info.value)
    assert "database_url" in message
    assert "missing required setting" in message


def test_invalid_database_url_redacts_embedded_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret_password = "SuperSecretPassword123!"
    monkeypatch.setenv(
        "DATABASE_URL",
        f"mysql://app_runtime:{secret_password}@postgres:5432/app_db",
    )

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    message = str(exc_info.value)
    assert "database_url" in message
    assert secret_password not in message


def test_unknown_security_setting_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app_runtime:pw@postgres:5432/app_db",
    )
    monkeypatch.setenv("AUTH_BYPASS", "true")

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    assert "AUTH_BYPASS" in str(exc_info.value)


def test_wildcard_cors_origin_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app_runtime:pw@postgres:5432/app_db",
    )
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "*")

    with pytest.raises(ConfigurationError):
        create_app()


def test_unapproved_cross_origin_receives_no_permissive_cors_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CORS_ALLOW_ORIGINS", raising=False)
    client = TestClient(create_app())

    res = client.get("/health/live", headers={"Origin": "https://evil.example"})
    assert res.status_code == 200
    assert "access-control-allow-origin" not in res.headers

    preflight = client.options(
        "/v1/conversations",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in preflight.headers


def test_explicit_local_cors_origin_allows_only_approved_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:5173")
    client = TestClient(create_app())

    allowed = client.get("/health/live", headers={"Origin": "http://localhost:5173"})
    assert allowed.status_code == 200
    assert (
        allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    )

    blocked = client.get("/health/live", headers={"Origin": "https://evil.example"})
    assert blocked.status_code == 200
    assert "access-control-allow-origin" not in blocked.headers


def test_entra_mode_requires_entra_settings_and_blocks_local_dev(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app_runtime:pw@postgres:5432/app_db",
    )
    monkeypatch.setenv("AUTH_MODE", "entra")
    monkeypatch.setenv("LOCAL_DEV_PRINCIPAL", "true")

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    assert "LOCAL_DEV_PRINCIPAL" in str(exc_info.value)


def test_public_info_reflects_display_name_without_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_DISPLAY_NAME", "Custom Display Name")
    client = TestClient(create_app())

    res = client.get("/v1/public-info")
    assert res.status_code == 200
    assert res.json() == {
        "display_name": "Custom Display Name",
        "auth_mode": "local_dev",
    }
