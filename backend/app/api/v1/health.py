from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from app import APP_VERSION

from app.api.dependencies import DbSession
from app.schemas.common import HealthResponse

router = APIRouter(prefix="/health", tags=["Saúde"])


@router.get("/live", response_model=HealthResponse)
def liveness() -> HealthResponse:
    return HealthResponse(status="ok", service="planilhaflow-api", version=APP_VERSION)


@router.get("/ready", response_model=HealthResponse)
def readiness(db: DbSession) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Banco de dados indisponível.",
        ) from exc
    return HealthResponse(status="ok", service="planilhaflow-api", version=APP_VERSION)
