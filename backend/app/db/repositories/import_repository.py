from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.import_record import ImportBatch, ImportFile, ImportIssue
from app.domain.enums import ImportStatus
from app.domain.models import ConversionIssue, ConversionResult, LayoutDefinition


class ImportRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_batch(self, layout: LayoutDefinition, total_files: int) -> ImportBatch:
        now = datetime.now(timezone.utc)
        batch = ImportBatch(
            layout_id=layout.id,
            layout_code=layout.code,
            layout_name=layout.name,
            layout_version=layout.version,
            layout_snapshot=self._layout_snapshot(layout),
            status=ImportStatus.PROCESSING.value,
            total_files=total_files,
            started_at=now,
        )
        self._session.add(batch)
        self._session.flush()
        return batch

    def create_file(self, batch: ImportBatch, original_name: str) -> ImportFile:
        record = ImportFile(
            batch_id=batch.id,
            original_name=original_name,
            status=ImportStatus.PROCESSING.value,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def complete_file(
        self,
        record: ImportFile,
        result: ConversionResult,
        *,
        output_name: str,
        size_bytes: int,
        checksum_sha256: str,
        detected_encoding: str,
        source_storage_key: str | None,
        output_storage_key: str | None,
        error_storage_key: str | None,
        status: ImportStatus,
    ) -> None:
        record.output_name = output_name
        record.size_bytes = size_bytes
        record.checksum_sha256 = checksum_sha256
        record.detected_encoding = detected_encoding
        record.total_rows = result.total_rows
        record.valid_rows = result.valid_rows
        record.invalid_rows = result.invalid_rows
        record.duplicate_rows = result.duplicate_rows
        record.source_storage_key = source_storage_key
        record.output_storage_key = output_storage_key
        record.error_storage_key = error_storage_key
        record.status = status.value
        self._session.flush()

    def fail_file(self, record: ImportFile, message: str) -> None:
        record.status = ImportStatus.FAILED.value
        record.error_message = message[:4000]
        self._session.flush()

    def add_issues(
        self,
        record: ImportFile,
        issues: list[ConversionIssue],
        *,
        max_issues: int,
    ) -> None:
        for issue in issues[:max_issues]:
            self._session.add(
                ImportIssue(
                    import_file_id=record.id,
                    row_number=issue.row_number,
                    field_name=issue.field_name,
                    code=issue.code,
                    message=issue.message,
                    severity=issue.severity.value,
                    raw_value=issue.raw_value,
                    raw_line_preview=issue.raw_line_preview,
                )
            )
        self._session.flush()

    def complete_batch(
        self,
        batch: ImportBatch,
        *,
        bundle_storage_key: str | None,
    ) -> None:
        batch.success_files = sum(
            1
            for file in batch.files
            if file.status
            in {
                ImportStatus.COMPLETED.value,
                ImportStatus.COMPLETED_WITH_ERRORS.value,
            }
        )
        batch.error_files = sum(
            1 for file in batch.files if file.status == ImportStatus.FAILED.value
        )
        batch.total_rows = sum(file.total_rows for file in batch.files)
        batch.valid_rows = sum(file.valid_rows for file in batch.files)
        batch.invalid_rows = sum(file.invalid_rows for file in batch.files)
        batch.duplicate_rows = sum(file.duplicate_rows for file in batch.files)
        batch.bundle_storage_key = bundle_storage_key
        batch.completed_at = datetime.now(timezone.utc)

        if batch.error_files == batch.total_files:
            batch.status = ImportStatus.FAILED.value
        elif batch.error_files or batch.invalid_rows or batch.duplicate_rows:
            batch.status = ImportStatus.COMPLETED_WITH_ERRORS.value
        else:
            batch.status = ImportStatus.COMPLETED.value
        self._session.flush()


    @staticmethod
    def _layout_snapshot(layout: LayoutDefinition) -> dict[str, object]:
        return {
            "id": layout.id,
            "code": layout.code,
            "name": layout.name,
            "description": layout.description,
            "version": layout.version,
            "parser_type": layout.parser_type.value,
            "delimiter": layout.delimiter,
            "parser_options": layout.parser_options,
            "output_delimiter": layout.output_delimiter,
            "output_encoding": layout.output_encoding,
            "include_header": layout.include_header,
            "skip_top_lines": layout.skip_top_lines,
            "skip_bottom_lines": layout.skip_bottom_lines,
            "ignore_blank_lines": layout.ignore_blank_lines,
            "protect_csv_formula": layout.protect_csv_formula,
            "deduplicate_by": list(layout.deduplicate_by),
            "fields": [
                {
                    "output_name": field.output_name,
                    "order_index": field.order_index,
                    "source_type": field.source_type.value,
                    "data_type": field.data_type.value,
                    "required": field.required,
                    "start_position": field.start_position,
                    "end_position": field.end_position,
                    "source_index": field.source_index,
                    "fixed_value": field.fixed_value,
                    "default_value": field.default_value,
                    "max_length": field.max_length,
                    "decimal_separator": field.decimal_separator,
                    "thousands_separator": field.thousands_separator,
                    "decimal_scale": field.decimal_scale,
                    "date_input_format": field.date_input_format,
                    "date_output_format": field.date_output_format,
                    "transformations": list(field.transformations),
                    "validation_rules": field.validation_rules,
                }
                for field in layout.fields
            ],
        }

    def fail_batch(self, batch: ImportBatch, message: str) -> None:
        batch.status = ImportStatus.FAILED.value
        batch.error_message = message[:4000]
        batch.completed_at = datetime.now(timezone.utc)
        self._session.flush()

    def get(self, batch_id: str) -> ImportBatch | None:
        return self._session.scalar(
            select(ImportBatch)
            .options(
                selectinload(ImportBatch.files).selectinload(ImportFile.issues)
            )
            .where(ImportBatch.id == batch_id)
        )

    def get_file(self, batch_id: str, file_id: str) -> ImportFile | None:
        return self._session.scalar(
            select(ImportFile).where(
                ImportFile.batch_id == batch_id,
                ImportFile.id == file_id,
            )
        )

    def list(
        self,
        *,
        page: int,
        page_size: int,
        status: str | None = None,
        layout_code: str | None = None,
        search: str | None = None,
    ) -> tuple[list[ImportBatch], int]:
        filters = []
        if status:
            filters.append(ImportBatch.status == status)
        if layout_code:
            filters.append(ImportBatch.layout_code == layout_code.upper())
        if search:
            term = f"%{search.strip()}%"
            matching_batches = select(ImportFile.batch_id).where(
                ImportFile.original_name.ilike(term)
            )
            filters.append(
                or_(
                    ImportBatch.layout_name.ilike(term),
                    ImportBatch.layout_code.ilike(term),
                    ImportBatch.id.ilike(term),
                    ImportBatch.id.in_(matching_batches),
                )
            )

        count_statement = select(func.count(ImportBatch.id))
        statement: Select[tuple[ImportBatch]] = select(ImportBatch)
        if filters:
            count_statement = count_statement.where(*filters)
            statement = statement.where(*filters)

        total = int(self._session.scalar(count_statement) or 0)
        statement = (
            statement.order_by(ImportBatch.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self._session.scalars(statement)), total
