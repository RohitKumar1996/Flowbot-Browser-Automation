"""Auth dependency.

DEV_AUTH=1 trusts the `X-Org-Id` header — enough to bring up the dashboard
without Clerk. Production sets DEV_AUTH=0 and we'll plug in Clerk's JWT
verification (TODO: see ADR 0003).
"""
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from .config import Settings, get_settings


@dataclass(frozen=True)
class Principal:
    org_id: str
    user_id: str


def _dev_principal(
    x_org_id: str | None = Header(default=None, alias="X-Org-Id"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> Principal:
    if not x_org_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing X-Org-Id")
    return Principal(org_id=x_org_id, user_id=x_user_id or "dev-user")


def require_principal(
    settings: Settings = Depends(get_settings),
    x_org_id: str | None = Header(default=None, alias="X-Org-Id"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> Principal:
    if settings.dev_auth:
        return _dev_principal(x_org_id=x_org_id, x_user_id=x_user_id)
    # TODO(auth): verify Clerk JWT, derive org_id and user_id from claims.
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Clerk auth not yet wired")
