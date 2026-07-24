from __future__ import annotations

from fastapi import APIRouter

from app.api.dependencies import ApiPrincipal, DbSession
from app.schemas.imports import DashboardSummary
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: DbSession, _principal: ApiPrincipal
) -> DashboardSummary:
    return DashboardService(db).summary()
