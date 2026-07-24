from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenPrincipal, decode_access_token
from app.db.session import get_db


bearer_scheme = HTTPBearer(auto_error=False)
DbSession = Annotated[Session, Depends(get_db)]


def _require_token(
    credentials: HTTPAuthorizationCredentials | None,
    audiences: list[str],
) -> TokenPrincipal:
    if credentials is None or credentials.scheme.casefold() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação obrigatória.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_access_token(credentials.credentials, accepted_audiences=audiences)


def require_api_access(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> TokenPrincipal:
    return _require_token(
        credentials, ["planilhaflow-web", "planilhaflow-direct"]
    )


def require_web_access(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> TokenPrincipal:
    return _require_token(credentials, ["planilhaflow-web"])


ApiPrincipal = Annotated[TokenPrincipal, Depends(require_api_access)]
WebPrincipal = Annotated[TokenPrincipal, Depends(require_web_access)]
