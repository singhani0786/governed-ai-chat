import os
from collections.abc import Mapping
from typing import Literal
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)

RESTRICTED_PREFIXES = ("CHAT_API_", "AUTH_", "CORS_")
ENV_TO_FIELD = {
    "DATABASE_URL": "database_url",
    "AUTH_MODE": "auth_mode",
    "LOCAL_DEV_PRINCIPAL": "local_dev_principal",
    "LOCAL_DEV_TENANT_ID": "local_dev_tenant_id",
    "LOCAL_DEV_OWNER_OID": "local_dev_owner_oid",
    "CORS_ALLOW_ORIGINS": "cors_allow_origins",
    "APP_DISPLAY_NAME": "app_display_name",
    "ENTRA_TENANT_ID": "entra_tenant_id",
    "ENTRA_CLIENT_ID": "entra_client_id",
    "ENTRA_CLIENT_SECRET": "entra_client_secret",
}


class ConfigurationError(RuntimeError):
    """Raised when required configuration is missing or invalid (always redacted)."""


def _parse_bool(raw: str, field_name: str) -> bool:
    normalized = raw.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ValueError(f"{field_name} must be 'true' or 'false'.")


def _parse_origins(raw: str) -> list[str]:
    if not raw.strip():
        return []
    origins: list[str] = []
    for item in raw.split(","):
        origin = item.strip()
        if not origin:
            continue
        if origin == "*":
            raise ValueError("Wildcard '*' is not allowed in CORS_ALLOW_ORIGINS.")
        parsed = urlparse(origin)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Each CORS origin must use http:// or https:// with a host.")
        if parsed.path not in {"", "/"} or parsed.path == "/" or parsed.query or parsed.fragment:
            raise ValueError("Each CORS origin must be an exact origin without trailing slash, path, or query.")
        origins.append(origin)
    return origins


class PublicHttpSettings(BaseModel):
    """Non-secret HTTP/CORS settings safe to read while building the FastAPI app."""

    model_config = ConfigDict(extra="forbid")

    app_display_name: str = Field(default="Workspace Chat API", min_length=1, max_length=100)
    auth_mode: Literal["local_dev", "entra"] = "local_dev"
    cors_allow_origins: list[str] = Field(default_factory=list)

    @field_validator("app_display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("APP_DISPLAY_NAME must not be blank.")
        return stripped


class AppSettings(BaseModel):
    """Full validated backend settings required for secure runtime operation."""

    model_config = ConfigDict(extra="forbid")

    database_url: SecretStr
    auth_mode: Literal["local_dev", "entra"] = "local_dev"
    local_dev_principal: bool = False
    local_dev_tenant_id: str = Field(default="local-dev-tenant", min_length=1, max_length=128)
    local_dev_owner_oid: str = Field(default="local-dev-user", min_length=1, max_length=128)
    cors_allow_origins: list[str] = Field(default_factory=list)
    app_display_name: str = Field(default="Workspace Chat API", min_length=1, max_length=100)
    entra_tenant_id: str | None = None
    entra_client_id: str | None = None
    entra_client_secret: SecretStr | None = None

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw:
            raise ValueError("DATABASE_URL must not be blank.")
        parsed = urlparse(raw)
        if not parsed.scheme.startswith("postgresql") or not parsed.hostname or not parsed.path.strip("/"):
            raise ValueError("DATABASE_URL must be a valid postgresql connection URL.")
        return SecretStr(raw)

    @field_validator("app_display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("APP_DISPLAY_NAME must not be blank.")
        return stripped

    @model_validator(mode="after")
    def validate_security_combinations(self) -> AppSettings:
        if self.auth_mode == "entra":
            if self.local_dev_principal:
                raise ValueError("LOCAL_DEV_PRINCIPAL cannot be true when AUTH_MODE=entra.")
            missing = [
                name
                for name, val in (
                    ("ENTRA_TENANT_ID", self.entra_tenant_id),
                    ("ENTRA_CLIENT_ID", self.entra_client_id),
                    ("ENTRA_CLIENT_SECRET", self.entra_client_secret),
                )
                if not val or (isinstance(val, SecretStr) and not val.get_secret_value().strip())
            ]
            if missing:
                raise ValueError(f"Missing required Entra settings: {', '.join(missing)}.")
        return self


def _format_redacted_error(exc: ValidationError) -> str:
    problems: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"]) or "config"
        err_type = err["type"]
        if err_type == "missing":
            problems.append(f"{loc}: missing required setting")
        elif err_type == "extra_forbidden":
            problems.append(f"{loc}: unknown setting is not allowed")
        else:
            problems.append(f"{loc}: {err['msg']}")
    return "Invalid backend configuration: " + "; ".join(problems)


def load_public_http_settings(environ: Mapping[str, str] | None = None) -> PublicHttpSettings:
    """Load non-secret HTTP/CORS settings and reject unsafe CORS or unknown config."""
    env = os.environ if environ is None else environ
    payload: dict[str, object] = {}

    if "APP_DISPLAY_NAME" in env:
        payload["app_display_name"] = env["APP_DISPLAY_NAME"]
    if "AUTH_MODE" in env:
        payload["auth_mode"] = env["AUTH_MODE"].strip()
    if "CORS_ALLOW_ORIGINS" in env:
        try:
            payload["cors_allow_origins"] = _parse_origins(env["CORS_ALLOW_ORIGINS"])
        except ValueError as exc:
            raise ConfigurationError(f"Invalid backend configuration: cors_allow_origins: {exc}") from None

    for key in env:
        if key.startswith(RESTRICTED_PREFIXES) and key not in ENV_TO_FIELD:
            payload[key] = "<redacted>"

    try:
        return PublicHttpSettings.model_validate(payload)
    except ValidationError as exc:
        raise ConfigurationError(_format_redacted_error(exc)) from None


def load_settings(environ: Mapping[str, str] | None = None) -> AppSettings:
    """Validate all required backend configuration at startup without leaking secrets."""
    env = os.environ if environ is None else environ
    payload: dict[str, object] = {}

    for env_key, field_name in ENV_TO_FIELD.items():
        if env_key not in env:
            continue
        raw_val = env[env_key]
        if env_key == "LOCAL_DEV_PRINCIPAL":
            try:
                payload[field_name] = _parse_bool(raw_val, env_key)
            except ValueError as exc:
                raise ConfigurationError(f"Invalid backend configuration: {field_name}: {exc}") from None
        elif env_key == "CORS_ALLOW_ORIGINS":
            try:
                payload[field_name] = _parse_origins(raw_val)
            except ValueError as exc:
                raise ConfigurationError(f"Invalid backend configuration: {field_name}: {exc}") from None
        elif env_key == "AUTH_MODE":
            payload[field_name] = raw_val.strip()
        else:
            payload[field_name] = raw_val

    for key in env:
        if key.startswith(RESTRICTED_PREFIXES) and key not in ENV_TO_FIELD:
            payload[key] = "<redacted>"

    try:
        return AppSettings.model_validate(payload)
    except ValidationError as exc:
        raise ConfigurationError(_format_redacted_error(exc)) from None