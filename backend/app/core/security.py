from __future__ import annotations

import hmac
import threading
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


_password_hasher = PasswordHasher()


@dataclass(frozen=True, slots=True)
class TokenPrincipal:
    username: str
    audience: str
    expires_at: int


class LoginRateLimiter:
    """Small in-memory guard suitable for one internal application instance."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def ensure_allowed(self, key: str, settings: Settings) -> None:
        now = time.monotonic()
        threshold = now - settings.login_rate_limit_window_seconds
        with self._lock:
            attempts = self._attempts[key]
            while attempts and attempts[0] < threshold:
                attempts.popleft()
            if len(attempts) >= settings.login_rate_limit_attempts:
                retry_after = max(
                    1,
                    int(settings.login_rate_limit_window_seconds - (now - attempts[0])),
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Muitas tentativas de acesso. Tente novamente em alguns minutos.",
                    headers={"Retry-After": str(retry_after)},
                )

    def register_failure(self, key: str) -> None:
        with self._lock:
            self._attempts[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


login_rate_limiter = LoginRateLimiter()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_credentials(username: str, password: str, settings: Settings) -> bool:
    username_matches = hmac.compare_digest(username, settings.app_username)
    try:
        password_matches = _password_hasher.verify(settings.app_password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        password_matches = False
    return username_matches and password_matches


def create_access_token(
    *,
    username: str,
    audience: str,
    expires_minutes: int,
    settings: Settings | None = None,
) -> tuple[str, int]:
    settings = settings or get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=expires_minutes)
    payload: dict[str, Any] = {
        "sub": username,
        "aud": audience,
        "iss": settings.jwt_issuer,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, int(expires_at.timestamp())


def decode_access_token(
    token: str,
    *,
    accepted_audiences: list[str],
    settings: Settings | None = None,
) -> TokenPrincipal:
    settings = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=accepted_audiences,
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "aud", "iss", "iat", "nbf", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão expirada. Entre novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    audience = payload.get("aud")
    if isinstance(audience, list):
        audience = next(
            (item for item in audience if item in accepted_audiences), "unknown"
        )
    return TokenPrincipal(
        username=str(payload["sub"]),
        audience=str(audience),
        expires_at=int(payload["exp"]),
    )
