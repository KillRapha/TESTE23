from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ImportIssueRead(BaseModel):
    id: str | None = None
    row_number: int
    field_name: str | None
    code: str
    message: str
    severity: str
    raw_value: str | None = None
    raw_line_preview: str | None = None


class ImportFileRead(BaseModel):
    id: str
    original_name: str
    output_name: str | None
    status: str
    size_bytes: int
    detected_encoding: str | None
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    has_output: bool
    has_error_report: bool
    error_message: str | None
    issues: list[ImportIssueRead] = Field(default_factory=list)


class ImportBatchRead(BaseModel):
    id: str
    layout_code: str
    layout_name: str
    layout_version: int
    layout_snapshot: dict[str, object] = Field(default_factory=dict)
    status: str
    total_files: int
    success_files: int
    error_files: int
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    has_bundle: bool
    error_message: str | None
    files: list[ImportFileRead] = Field(default_factory=list)


class ImportListItem(BaseModel):
    id: str
    layout_code: str
    layout_name: str
    layout_version: int
    status: str
    total_files: int
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    created_at: datetime
    completed_at: datetime | None


class ImportListResponse(BaseModel):
    items: list[ImportListItem]
    page: int
    page_size: int
    total: int
    total_pages: int


class PreviewResponse(BaseModel):
    layout_code: str
    file_name: str
    detected_encoding: str
    total_rows_read: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    columns: list[str]
    rows: list[dict[str, str]]
    issues: list[ImportIssueRead]


class DashboardSummary(BaseModel):
    imported_today: int
    imported_this_month: int
    processed_files_this_month: int
    processed_rows_this_month: int
    invalid_rows_this_month: int
    active_layouts: int
    last_import_at: datetime | None
    recent_success_rate: float
