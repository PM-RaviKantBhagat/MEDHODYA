"""Checks the Supabase access token on every request. Nothing in the web app is trusted to do this."""

import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from medhodya.config import get_settings
from medhodya.errors import ApiError, ErrorCode

RECENT_SIGN_IN_SECONDS = 10 * 60
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class User:
    id: str
    email: str | None
    signed_in_at: int  # last time a password or emailed link was used, not the last token refresh


@lru_cache
def _keys() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(get_settings().jwks_url, cache_keys=True, lifespan=600, timeout=5)


def _signed_in_at(claims: dict[str, Any]) -> int:
    methods = claims.get("amr")
    if not isinstance(methods, list):
        return 0
    times = [m.get("timestamp") for m in methods if isinstance(m, dict)]
    return max((t for t in times if isinstance(t, int)), default=0)


def verify_token(token: str) -> User:
    try:
        key = _keys().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["ES256", "RS256"],  # public-key algorithms only: a shared secret is never accepted
            audience="authenticated",
            issuer=get_settings().issuer,
            options={"require": ["exp", "iat", "sub", "aud", "iss"]},
        )
    except jwt.PyJWKClientConnectionError as exc:
        raise ApiError(503, ErrorCode.service_unavailable) from exc
    except jwt.PyJWTError as exc:
        raise ApiError(401, ErrorCode.not_signed_in) from exc
    if claims.get("role") != "authenticated" or claims.get("is_anonymous"):
        raise ApiError(401, ErrorCode.not_signed_in)
    return User(id=claims["sub"], email=claims.get("email"), signed_in_at=_signed_in_at(claims))


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise ApiError(401, ErrorCode.not_signed_in)
    return verify_token(credentials.credentials)


def recently_signed_in(user: Annotated[User, Depends(current_user)]) -> User:
    if time.time() - user.signed_in_at > RECENT_SIGN_IN_SECONDS:
        raise ApiError(403, ErrorCode.recent_sign_in_required)
    return user


CurrentUser = Annotated[User, Depends(current_user)]
RecentUser = Annotated[User, Depends(recently_signed_in)]
