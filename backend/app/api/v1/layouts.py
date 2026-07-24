from __future__ import annotations

from fastapi import APIRouter, Query, status

from app.api.dependencies import ApiPrincipal, DbSession
from app.schemas.common import MessageResponse
from app.schemas.layout import (
    LayoutCloneRequest,
    LayoutCreate,
    LayoutRead,
    LayoutSummary,
)
from app.services.layout_service import LayoutService

router = APIRouter(prefix="/layouts", tags=["Layouts"])


@router.get("", response_model=list[LayoutSummary])
def list_layouts(
    db: DbSession,
    _principal: ApiPrincipal,
    include_inactive: bool = Query(default=False),
) -> list[LayoutSummary]:
    return LayoutService(db).list(include_inactive=include_inactive)


@router.get("/{code}", response_model=LayoutRead)
def get_layout(code: str, db: DbSession, _principal: ApiPrincipal) -> LayoutRead:
    return LayoutService(db).get(code, include_inactive=True)


@router.post("", response_model=LayoutRead, status_code=status.HTTP_201_CREATED)
def create_layout(
    payload: LayoutCreate, db: DbSession, _principal: ApiPrincipal
) -> LayoutRead:
    return LayoutService(db).create(payload)


@router.put("/{code}", response_model=LayoutRead)
def update_layout(
    code: str,
    payload: LayoutCreate,
    db: DbSession,
    _principal: ApiPrincipal,
) -> LayoutRead:
    return LayoutService(db).update(code, payload)


@router.post("/{code}/clone", response_model=LayoutRead, status_code=status.HTTP_201_CREATED)
def clone_layout(
    code: str,
    payload: LayoutCloneRequest,
    db: DbSession,
    _principal: ApiPrincipal,
) -> LayoutRead:
    return LayoutService(db).clone(code, payload)


@router.delete("/{code}", response_model=MessageResponse)
def deactivate_layout(
    code: str, db: DbSession, _principal: ApiPrincipal
) -> MessageResponse:
    LayoutService(db).deactivate(code)
    return MessageResponse(message="Layout desativado com sucesso.")
