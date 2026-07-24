from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


def new_uuid() -> str:
    return str(uuid.uuid4())


class ImportBatch(TimestampMixin, Base):
    __tablename__ = "import_batches"
    __table_args__ = (
        Index("ix_import_batches_created_status", "created_at", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    layout_id: Mapped[str | None] = mapped_column(
        ForeignKey("layouts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    layout_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    layout_name: Mapped[str] = mapped_column(String(160), nullable=False)
    layout_version: Mapped[int] = mapped_column(Integer, nullable=False)
    layout_snapshot: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    total_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    success_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    bundle_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    files: Mapped[list["ImportFile"]] = relationship(
        back_populates="batch",
        cascade="all, delete-orphan",
        order_by="ImportFile.created_at",
        lazy="selectin",
    )


class ImportFile(TimestampMixin, Base):
    __tablename__ = "import_files"
    __table_args__ = (
        Index("ix_import_files_batch_status", "batch_id", "status"),
        Index("ix_import_files_original_name", "original_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    output_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detected_encoding: Mapped[str | None] = mapped_column(String(50), nullable=True)
    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    output_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    batch: Mapped[ImportBatch] = relationship(back_populates="files")
    issues: Mapped[list["ImportIssue"]] = relationship(
        back_populates="import_file",
        cascade="all, delete-orphan",
        order_by="ImportIssue.row_number",
        lazy="selectin",
    )


class ImportIssue(TimestampMixin, Base):
    __tablename__ = "import_issues"
    __table_args__ = (
        Index("ix_import_issues_file_row", "import_file_id", "row_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    import_file_id: Mapped[str] = mapped_column(
        ForeignKey("import_files.id", ondelete="CASCADE"), nullable=False, index=True
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    raw_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_line_preview: Mapped[str | None] = mapped_column(Text, nullable=True)

    import_file: Mapped[ImportFile] = relationship(back_populates="issues")
