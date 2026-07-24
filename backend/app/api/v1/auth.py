from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.dependencies import WebPrincipal
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    login_rate_limiter,
    verify_credentials,
)
from app.schemas.auth import LoginRequest, SessionResponse, TokenResponse

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request) -> TokenResponse:
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    limiter_key = f"{client_host}:{payload.username.casefold()}"
    login_rate_limiter.ensure_allowed(limiter_key, settings)

    if not verify_credentials(payload.username, payload.password, settings):
        login_rate_limiter.register_failure(limiter_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_rate_limiter.reset(limiter_key)
    token, expires_at = create_access_token(
        username=settings.app_username,
        audience="planilhaflow-web",
        expires_minutes=settings.access_token_minutes,
        settings=settings,
    )
    return TokenResponse(
        access_token=token,
        expires_in=max(0, expires_at - int(time.time())),
    )


@router.post("/exchange", response_model=TokenResponse)
def exchange_token(principal: WebPrincipal) -> TokenResponse:
    settings = get_settings()
    token, expires_at = create_access_token(
        username=principal.username,
        audience="planilhaflow-direct",
        expires_minutes=settings.direct_token_minutes,
        settings=settings,
    )
    return TokenResponse(
        access_token=token,
        expires_in=max(0, expires_at - int(time.time())),
    )


@router.get("/me", response_model=SessionResponse)
def me(principal: WebPrincipal) -> SessionResponse:
    return SessionResponse(
        username=principal.username,
        expires_at=principal.expires_at,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_principal: WebPrincipal) -> Response:
    # JWTs are stateless; the frontend removes the HttpOnly session cookie.
    return Response(status_code=status.HTTP_204_NO_CONTENT)
