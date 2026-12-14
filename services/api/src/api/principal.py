import os
from dataclasses import dataclass

from api.schemas import ApiError


@dataclass(frozen=True)
class Principal:
    """Verified caller identity used for tenant/owner scoping."""

    tenant_id: str
    owner_oid: str


def get_current_principal() -> Principal:
    """Return the temporary local-only development principal.

    This dependency must only succeed when LOCAL_DEV_PRINCIPAL=true.
    Real Entra JWT validation replaces this in later authentication tickets.
    """
    if os.environ.get("LOCAL_DEV_PRINCIPAL", "").lower() != "true":
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="Authentication is required.",
        )

    tenant_id = os.environ.get("LOCAL_DEV_TENANT_ID", "local-dev-tenant").strip()
    owner_oid = os.environ.get("LOCAL_DEV_OWNER_OID", "local-dev-user").strip()
    if not tenant_id or not owner_oid:
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="Development principal is not configured.",
        )

    return Principal(tenant_id=tenant_id, owner_oid=owner_oid)