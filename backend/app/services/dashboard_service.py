from __future__ import annotations

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.import_record import ImportBatch
from app.db.repositories.layout_repository import LayoutRepository
from app.domain.enums import ImportStatus
from app.schemas.imports import DashboardSummary


class DashboardService:
    def __init__(self, session: Session, timezone_name: str = "America/Sao_Paulo") -> None:
        self._session = session
        self._timezone = ZoneInfo(timezone_name)
        self._layout_repository = LayoutRepository(session)

    def summary(self) -> DashboardSummary:
        local_now = datetime.now(self._timezone)
        start_day_local = datetime.combine(local_now.date(), time.min, self._timezone)
        start_month_local = start_day_local.replace(day=1)
        start_day = start_day_local.astimezone(timezone.utc)
        start_month = start_month_local.astimezone(timezone.utc)

        imported_today = self._count_batches_since(start_day)
        month_values = self._session.execute(
            select(
                func.count(ImportBatch.id),
                func.coalesce(func.sum(ImportBatch.total_files), 0),
                func.coalesce(func.sum(ImportBatch.total_rows), 0),
                func.coalesce(func.sum(ImportBatch.invalid_rows), 0),
            ).where(ImportBatch.created_at >= start_month)
        ).one()

        last_import_at = self._session.scalar(
            select(func.max(ImportBatch.created_at))
        )
        recent_statuses = list(
            self._session.scalars(
                select(ImportBatch.status)
                .order_by(ImportBatch.created_at.desc())
                .limit(30)
            )
        )
        successful = sum(
            1
            for value in recent_statuses
            if value
            in {
                ImportStatus.COMPLETED.value,
                ImportStatus.COMPLETED_WITH_ERRORS.value,
            }
        )
        success_rate = (
            round(successful / len(recent_statuses) * 100, 1)
            if recent_statuses
            else 100.0
        )

        return DashboardSummary(
            imported_today=imported_today,
            imported_this_month=int(month_values[0] or 0),
            processed_files_this_month=int(month_values[1] or 0),
            processed_rows_this_month=int(month_values[2] or 0),
            invalid_rows_this_month=int(month_values[3] or 0),
            active_layouts=self._layout_repository.count_active(),
            last_import_at=last_import_at,
            recent_success_rate=success_rate,
        )

    def _count_batches_since(self, start: datetime) -> int:
        return int(
            self._session.scalar(
                select(func.count(ImportBatch.id)).where(
                    ImportBatch.created_at >= start
                )
            )
            or 0
        )
