from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    subject: str
    username: str
    email: str | None
    roles: set[str]


@lru_cache
def get_openid_configuration() -> dict[str, Any]:
    settings = get_settings()
    openid_config_url = (
        f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/"
        ".well-known/openid-configuration"
    )

    response = httpx.get(openid_config_url, timeout=10.0)
    response.raise_for_status()
    return response.json()


def get_expected_issuer() -> str:
    settings = get_settings()
    return f"{settings.keycloak_public_url}/realms/{settings.keycloak_realm}"


@lru_cache
def get_jwks_client() -> PyJWKClient:
    openid_config = get_openid_configuration()
    return PyJWKClient(openid_config["jwks_uri"])


def _build_authenticated_user(payload: dict[str, Any]) -> AuthenticatedUser:
    roles = set(payload.get("realm_access", {}).get("roles", []))
    username = payload.get("preferred_username") or payload.get("sub")

    return AuthenticatedUser(
        subject=payload["sub"],
        username=username,
        email=payload.get("email"),
        roles=roles,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    token = credentials.credentials
    openid_config = get_openid_configuration()
    signing_key = get_jwks_client().get_signing_key_from_jwt(token).key
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=settings.keycloak_audience,
            issuer=get_expected_issuer(),
            options={"require": ["exp", "iat", "iss", "sub"]},
        )
    except jwt.PyJWTError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation failed.",
        ) from error

    return _build_authenticated_user(payload)


def require_report_access(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    required_role = get_settings().required_role
    if required_role not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to prosthetic reports.",
        )

    return current_user
