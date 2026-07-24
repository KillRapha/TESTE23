from __future__ import annotations

import csv
import hashlib
import json
import logging
import re
import tempfile
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import InvalidFileError, NotFoundError
from app.db.models.import_record import ImportBatch, ImportFile
from app.db.repositories.import_repository import ImportRepository
from app.db.repositories.layout_repository import LayoutRepository
from app.domain.enums import ImportStatus
from app.domain.models import ConversionIssue, LayoutDefinition
from app.domain.ports import Storage
from app.infrastructure.conversion import ConversionEngine
from app.infrastructure.encoding import detect_encoding
from app.infrastructure.exporters import CsvSplitter, XlsxExporter
from app.infrastructure.storage import get_storage
from app.schemas.imports import (
    ImportBatchRead,
    ImportFileRead,
    ImportIssueRead,
    ImportListItem,
    ImportListResponse,
    PreviewResponse,
)

logger = logging.getLogger(__name__)


class ImportService:
    def __init__(
        self,
        session: Session,
        *,
        storage: Storage | None = None,
        settings: Settings | None = None,
        engine: ConversionEngine | None = None,
        splitter: CsvSplitter | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._storage = storage or get_storage()
        self._engine = engine or ConversionEngine()
        self._splitter = splitter or CsvSplitter()
        self._layout_repository = LayoutRepository(session)
        self._import_repository = ImportRepository(session)

    def preview(self, layout_code: str, upload: UploadFile) -> PreviewResponse:
        layout_record = self._layout_repository.get_by_code(layout_code)
        if layout_record is None:
            raise NotFoundError(f"Layout {layout_code.upper()} não encontrado.")
        layout = self._layout_repository.as_definition(layout_record)

        safe_name = self._validate_filename(upload.filename or "arquivo.txt")
        with tempfile.TemporaryDirectory(prefix="planilhaflow-preview-") as temp_dir:
            root = Path(temp_dir)
            source_path = root / safe_name
            size, _checksum = self._copy_upload(upload.file, source_path)
            self._validate_size(size)
            encoding = detect_encoding(source_path)
            result = self._engine.convert(
                source_path=source_path,
                output_path=root / "preview.csv",
                error_path=root / "preview-erros.csv",
                layout=layout,
                source_encoding=encoding,
                issue_limit=self._settings.max_issues_per_file,
                preview_limit=self._settings.preview_rows,
                max_rows=self._settings.preview_rows,
            )

        return PreviewResponse(
            layout_code=layout.code,
            file_name=safe_name,
            detected_encoding=encoding,
            total_rows_read=result.total_rows,
            valid_rows=result.valid_rows,
            invalid_rows=result.invalid_rows,
            duplicate_rows=result.duplicate_rows,
            columns=[field.output_name for field in layout.fields],
            rows=result.preview_rows,
            issues=[self._issue_to_schema(issue) for issue in result.issues],
        )

    def process(
        self,
        layout_code: str,
        uploads: list[UploadFile],
        *,
        output_format: str = "csv",
        split_output: bool = False,
        rows_per_file: int = 5000,
    ) -> ImportBatchRead:
        if not uploads:
            raise InvalidFileError("Selecione pelo menos um arquivo.")
        if len(uploads) > self._settings.max_files_per_batch:
            raise InvalidFileError(
                f"O limite é de {self._settings.max_files_per_batch} arquivos por importação."
            )

        layout_record = self._layout_repository.get_by_code(layout_code)
        if layout_record is None:
            raise NotFoundError(f"Layout {layout_code.upper()} não encontrado.")
        layout = self._layout_repository.as_definition(layout_record)
        normalized_output_format = self._validate_output_format(output_format)
        rows_per_output_file = self._validate_split_options(
            split_output=split_output,
            rows_per_file=rows_per_file,
        )

        batch = self._import_repository.create_batch(layout, len(uploads))
        batch.layout_snapshot = {
            **(batch.layout_snapshot or {}),
            "import_options": {
                "output_format": normalized_output_format,
                "split_output": rows_per_output_file is not None,
                "rows_per_file": rows_per_output_file,
            },
        }
        self._session.commit()

        used_names: set[str] = set()
        generated_files: list[tuple[Path, str]] = []

        try:
            with tempfile.TemporaryDirectory(prefix=f"planilhaflow-{batch.id}-") as temp_dir:
                root = Path(temp_dir)
                for upload in uploads:
                    original_name = self._unique_filename(
                        self._validate_filename(upload.filename or "arquivo.txt"),
                        used_names,
                    )
                    record = self._import_repository.create_file(batch, original_name)
                    self._session.commit()

                    try:
                        generated = self._process_one(
                            batch=batch,
                            record=record,
                            layout=layout,
                            upload=upload,
                            original_name=original_name,
                            root=root,
                            output_format=normalized_output_format,
                            rows_per_output_file=rows_per_output_file,
                        )
                        generated_files.extend(generated)
                        self._session.commit()
                    except Exception as exc:  # isolated file failure; batch continues
                        logger.exception("Failed to process file %s", original_name)
                        self._session.rollback()
                        record = self._import_repository.get_file(batch.id, record.id)
                        if record is not None:
                            self._import_repository.fail_file(record, self._safe_error(exc))
                            self._session.commit()

                refreshed = self._import_repository.get(batch.id)
                if refreshed is None:
                    raise RuntimeError("Import batch disappeared during processing")

                bundle_key: str | None = None
                if generated_files:
                    bundle_path = root / f"importacao-{batch.id}.zip"
                    self._build_bundle(
                        bundle_path,
                        refreshed,
                        generated_files,
                        output_format=normalized_output_format,
                        rows_per_output_file=rows_per_output_file,
                    )
                    bundle_key = f"imports/{batch.id}/importacao-{batch.id}.zip"
                    self._storage.save_file(bundle_key, bundle_path)

                self._import_repository.complete_batch(
                    refreshed, bundle_storage_key=bundle_key
                )
                self._session.commit()
        except Exception as exc:
            logger.exception("Import batch %s failed", batch.id)
            self._session.rollback()
            refreshed = self._import_repository.get(batch.id)
            if refreshed is not None:
                self._import_repository.fail_batch(refreshed, self._safe_error(exc))
                self._session.commit()
            raise

        completed = self._import_repository.get(batch.id)
        if completed is None:
            raise RuntimeError("Import batch was not found after completion")
        return self._batch_to_schema(completed)

    def list(
        self,
        *,
        page: int,
        page_size: int,
        status: str | None,
        layout_code: str | None,
        search: str | None,
    ) -> ImportListResponse:
        items, total = self._import_repository.list(
            page=page,
            page_size=page_size,
            status=status,
            layout_code=layout_code,
            search=search,
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        return ImportListResponse(
            items=[
                ImportListItem(
                    id=item.id,
                    layout_code=item.layout_code,
                    layout_name=item.layout_name,
                    layout_version=item.layout_version,
                    status=item.status,
                    total_files=item.total_files,
                    total_rows=item.total_rows,
                    valid_rows=item.valid_rows,
                    invalid_rows=item.invalid_rows,
                    duplicate_rows=item.duplicate_rows,
                    created_at=item.created_at,
                    completed_at=item.completed_at,
                )
                for item in items
            ],
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    def get(self, batch_id: str) -> ImportBatchRead:
        batch = self._import_repository.get(batch_id)
        if batch is None:
            raise NotFoundError("Importação não encontrada.")
        return self._batch_to_schema(batch)

    def get_bundle(self, batch_id: str) -> tuple[bytes, str]:
        batch = self._import_repository.get(batch_id)
        if batch is None:
            raise NotFoundError("Importação não encontrada.")
        if not batch.bundle_storage_key:
            raise NotFoundError("Esta importação não possui pacote para download.")
        return (
            self._storage.read_bytes(batch.bundle_storage_key),
            f"importacao-{batch.id}.zip",
        )

    def get_file_artifact(
        self, batch_id: str, file_id: str, artifact: str
    ) -> tuple[bytes, str, str]:
        record = self._import_repository.get_file(batch_id, file_id)
        if record is None:
            raise NotFoundError("Arquivo de importação não encontrado.")

        if artifact == "output":
            key = record.output_storage_key
            name = record.output_name or "resultado.csv"
            suffix = Path(name).suffix.lower()
            if suffix == ".zip":
                media_type = "application/zip"
            elif suffix == ".xlsx":
                media_type = (
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                )
            else:
                media_type = "text/csv; charset=utf-8"
        elif artifact == "errors":
            key = record.error_storage_key
            stem = Path(record.original_name).stem
            name = f"{stem}-erros.csv"
            media_type = "text/csv; charset=utf-8"
        elif artifact == "source":
            key = record.source_storage_key
            name = record.original_name
            media_type = "application/octet-stream"
        else:
            raise InvalidFileError("Tipo de artefato inválido.")

        if not key:
            raise NotFoundError("Artefato não disponível.")
        return self._storage.read_bytes(key), name, media_type

    def _process_one(
        self,
        *,
        batch: ImportBatch,
        record: ImportFile,
        layout: LayoutDefinition,
        upload: UploadFile,
        original_name: str,
        root: Path,
        output_format: str,
        rows_per_output_file: int | None,
    ) -> list[tuple[Path, str]]:
        source_path = root / "sources" / original_name
        source_path.parent.mkdir(parents=True, exist_ok=True)
        size, checksum = self._copy_upload(upload.file, source_path)
        self._validate_size(size)
        encoding = detect_encoding(source_path)

        stem = Path(original_name).stem
        temporary_csv_name = f"{stem}-layout-{layout.code}.csv"
        temporary_csv_path = root / "outputs" / temporary_csv_name
        error_name = f"{stem}-erros.csv"
        error_path = root / "errors" / error_name
        temporary_csv_path.parent.mkdir(parents=True, exist_ok=True)
        error_path.parent.mkdir(parents=True, exist_ok=True)

        result = self._engine.convert(
            source_path=source_path,
            output_path=temporary_csv_path,
            error_path=error_path,
            layout=layout,
            source_encoding=encoding,
            issue_limit=self._settings.max_issues_per_file,
        )

        csv_files = [temporary_csv_path]
        if rows_per_output_file is not None:
            csv_files = self._splitter.split(
                temporary_csv_path,
                rows_per_file=rows_per_output_file,
                delimiter=layout.output_delimiter,
                encoding=layout.output_encoding,
                include_header=layout.include_header,
            )

        if output_format == "xlsx":
            output_files = []
            for csv_path in csv_files:
                xlsx_path = csv_path.with_suffix(".xlsx")
                self._convert_csv_to_xlsx(
                    source=csv_path,
                    destination=xlsx_path,
                    layout=layout,
                )
                csv_path.unlink(missing_ok=True)
                output_files.append(xlsx_path)
        else:
            output_files = csv_files

        prefix = f"imports/{batch.id}"
        source_key: str | None = None
        if self._settings.retain_original_files:
            source_key = f"{prefix}/originais/{original_name}"
            self._storage.save_file(source_key, source_path)

        generated: list[tuple[Path, str]] = []

        if len(output_files) == 1:
            stored_output_path = output_files[0]
            stored_output_name = stored_output_path.name
            output_key = f"{prefix}/resultados/{stored_output_name}"
            self._storage.save_file(output_key, stored_output_path)
            generated.append(
                (stored_output_path, f"resultados/{stored_output_name}")
            )
        else:
            stored_output_name = f"{stem}-layout-{layout.code}-partes.zip"
            output_package_path = root / "output-packages" / stored_output_name
            output_package_path.parent.mkdir(parents=True, exist_ok=True)
            self._build_output_package(
                output_package_path,
                output_files,
                output_format=output_format,
            )

            output_key = f"{prefix}/resultados/{stored_output_name}"
            self._storage.save_file(output_key, output_package_path)

            archive_folder = f"resultados/{stem}-layout-{layout.code}"
            generated.extend(
                (path, f"{archive_folder}/{path.name}") for path in output_files
            )

        error_key: str | None = None
        if result.issues:
            error_key = f"{prefix}/erros/{error_name}"
            self._storage.save_file(error_key, error_path)
            generated.append((error_path, f"erros/{error_name}"))

        status = (
            ImportStatus.COMPLETED_WITH_ERRORS
            if result.invalid_rows or result.duplicate_rows
            else ImportStatus.COMPLETED
        )
        self._import_repository.complete_file(
            record,
            result,
            output_name=stored_output_name,
            size_bytes=size,
            checksum_sha256=checksum,
            detected_encoding=encoding,
            source_storage_key=source_key,
            output_storage_key=output_key,
            error_storage_key=error_key,
            status=status,
        )
        self._import_repository.add_issues(
            record,
            result.issues,
            max_issues=self._settings.max_issues_per_file,
        )
        return generated

    @staticmethod
    def _validate_output_format(output_format: str) -> str:
        normalized = output_format.strip().lower()
        if normalized not in {"csv", "xlsx"}:
            raise InvalidFileError(
                "Formato de saída inválido. Escolha CSV ou Excel (.xlsx)."
            )
        return normalized

    @staticmethod
    def _convert_csv_to_xlsx(
        *,
        source: Path,
        destination: Path,
        layout: LayoutDefinition,
    ) -> None:
        ordered_fields = sorted(layout.fields, key=lambda item: item.order_index)
        fieldnames = [field.output_name for field in ordered_fields]

        with source.open(
            "r",
            encoding=layout.output_encoding,
            newline="",
            errors="strict",
        ) as source_file, XlsxExporter(
            destination,
            fieldnames=fieldnames,
            include_header=layout.include_header,
            sheet_name=layout.code,
        ) as exporter:
            reader = csv.reader(
                source_file,
                delimiter=layout.output_delimiter,
            )

            if layout.include_header:
                next(reader, None)

            for values in reader:
                row = {
                    fieldname: values[index] if index < len(values) else ""
                    for index, fieldname in enumerate(fieldnames)
                }
                exporter.write(row)

    @staticmethod
    def _validate_split_options(
        *,
        split_output: bool,
        rows_per_file: int,
    ) -> int | None:
        if not split_output:
            return None
        if rows_per_file < 1:
            raise InvalidFileError(
                "A quantidade de linhas por arquivo precisa ser maior que zero."
            )
        if rows_per_file > 100_000:
            raise InvalidFileError(
                "O limite máximo é de 100.000 linhas por arquivo."
            )
        return rows_per_file

    @staticmethod
    def _build_output_package(
        destination: Path,
        files: list[Path],
        *,
        output_format: str,
    ) -> None:
        with zipfile.ZipFile(
            destination,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=6,
        ) as archive:
            for path in files:
                archive.write(path, path.name)

            format_label = "Excel (.xlsx)" if output_format == "xlsx" else "CSV"
            archive.writestr(
                "LEIA-ME.txt",
                "PlanilhaFlow\n\n"
                f"Este pacote contém um arquivo {format_label} por parte.\n"
                "Cada parte possui o cabeçalho e pode ser importada separadamente.\n",
            )

    def _copy_upload(self, source: BinaryIO, destination: Path) -> tuple[int, str]:
        destination.parent.mkdir(parents=True, exist_ok=True)
        source.seek(0)
        digest = hashlib.sha256()
        total = 0
        with destination.open("wb") as target:
            while True:
                chunk = source.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > self._settings.max_upload_size_bytes:
                    raise InvalidFileError(
                        f"Arquivo maior que {self._settings.max_upload_size_mb} MB."
                    )
                digest.update(chunk)
                target.write(chunk)
        source.seek(0)
        return total, digest.hexdigest()

    def _validate_filename(self, filename: str) -> str:
        name = Path(filename.replace("\\", "/")).name.strip()
        if not name:
            raise InvalidFileError("Nome de arquivo inválido.")
        extension = Path(name).suffix.lower()
        if extension not in self._settings.allowed_extensions:
            allowed = ", ".join(self._settings.allowed_extensions)
            raise InvalidFileError(
                f"Extensão {extension or '(sem extensão)'} não permitida. Use: {allowed}."
            )
        return self._sanitize_filename(name)

    def _validate_size(self, size: int) -> None:
        if size <= 0:
            raise InvalidFileError("O arquivo está vazio.")
        if size > self._settings.max_upload_size_bytes:
            raise InvalidFileError(
                f"Arquivo maior que {self._settings.max_upload_size_mb} MB."
            )

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        normalized = unicodedata.normalize("NFKC", filename)
        normalized = re.sub(r"[\x00-\x1f<>:\"/\\|?*]+", "-", normalized)
        normalized = re.sub(r"\s+", " ", normalized).strip(" .")
        if len(normalized) > 180:
            suffix = Path(normalized).suffix
            normalized = f"{Path(normalized).stem[:160]}{suffix}"
        return normalized or "arquivo.txt"

    @staticmethod
    def _unique_filename(filename: str, used: set[str]) -> str:
        candidate = filename
        stem = Path(filename).stem
        suffix = Path(filename).suffix
        counter = 2
        while candidate.casefold() in used:
            candidate = f"{stem}-{counter}{suffix}"
            counter += 1
        used.add(candidate.casefold())
        return candidate

    @staticmethod
    def _build_bundle(
        destination: Path,
        batch: ImportBatch,
        files: list[tuple[Path, str]],
        *,
        output_format: str,
        rows_per_output_file: int | None,
    ) -> None:
        summary = {
            "id": batch.id,
            "layout": {
                "codigo": batch.layout_code,
                "nome": batch.layout_name,
                "versao": batch.layout_version,
            },
            "gerado_em": datetime.now(timezone.utc).isoformat(),
            "layout_snapshot": batch.layout_snapshot or {},
            "opcoes_saida": {
                "formato": output_format,
                "dividir_arquivos": rows_per_output_file is not None,
                "linhas_por_arquivo": rows_per_output_file,
            },
            "arquivos_resultado": [archive_name for _path, archive_name in files],
            "arquivos": [
                {
                    "nome_original": item.original_name,
                    "nome_saida": item.output_name,
                    "status": item.status,
                    "linhas": item.total_rows,
                    "validas": item.valid_rows,
                    "invalidas": item.invalid_rows,
                    "duplicadas": item.duplicate_rows,
                }
                for item in batch.files
            ],
        }
        with zipfile.ZipFile(
            destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as archive:
            for path, archive_name in files:
                if path.exists():
                    archive.write(path, archive_name)
            archive.writestr(
                "resumo_importacao.json",
                json.dumps(summary, ensure_ascii=False, indent=2),
            )
            format_label = "arquivos Excel (.xlsx)" if output_format == "xlsx" else "CSVs"
            archive.writestr(
                "LEIA-ME.txt",
                "PlanilhaFlow\n\n"
                f"A pasta 'resultados' contém os {format_label} gerados.\n"
                "Quando a divisão estiver ativa, os arquivos são numerados como parte-001, parte-002 etc.\n"
                "Cada parte repete o cabeçalho e contém somente linhas válidas.\n"
                "A pasta 'erros' contém os relatórios por linha, quando existirem.\n"
                "O arquivo resumo_importacao.json registra o layout, as opções e os totais.\n",
            )

    @staticmethod
    def _safe_error(exc: Exception) -> str:
        if isinstance(exc, InvalidFileError):
            return exc.message
        return "Falha inesperada durante o processamento do arquivo."

    @staticmethod
    def _issue_to_schema(issue: ConversionIssue) -> ImportIssueRead:
        return ImportIssueRead(
            row_number=issue.row_number,
            field_name=issue.field_name,
            code=issue.code,
            message=issue.message,
            severity=issue.severity.value,
            raw_value=issue.raw_value,
            raw_line_preview=issue.raw_line_preview,
        )

    @staticmethod
    def _batch_to_schema(batch: ImportBatch) -> ImportBatchRead:
        return ImportBatchRead(
            id=batch.id,
            layout_code=batch.layout_code,
            layout_name=batch.layout_name,
            layout_version=batch.layout_version,
            layout_snapshot=batch.layout_snapshot or {},
            status=batch.status,
            total_files=batch.total_files,
            success_files=batch.success_files,
            error_files=batch.error_files,
            total_rows=batch.total_rows,
            valid_rows=batch.valid_rows,
            invalid_rows=batch.invalid_rows,
            duplicate_rows=batch.duplicate_rows,
            started_at=batch.started_at,
            completed_at=batch.completed_at,
            created_at=batch.created_at,
            has_bundle=bool(batch.bundle_storage_key),
            error_message=batch.error_message,
            files=[
                ImportFileRead(
                    id=file.id,
                    original_name=file.original_name,
                    output_name=file.output_name,
                    status=file.status,
                    size_bytes=file.size_bytes,
                    detected_encoding=file.detected_encoding,
                    total_rows=file.total_rows,
                    valid_rows=file.valid_rows,
                    invalid_rows=file.invalid_rows,
                    duplicate_rows=file.duplicate_rows,
                    has_output=bool(file.output_storage_key),
                    has_error_report=bool(file.error_storage_key),
                    error_message=file.error_message,
                    issues=[
                        ImportIssueRead(
                            id=issue.id,
                            row_number=issue.row_number,
                            field_name=issue.field_name,
                            code=issue.code,
                            message=issue.message,
                            severity=issue.severity,
                            raw_value=issue.raw_value,
                            raw_line_preview=issue.raw_line_preview,
                        )
                        for issue in file.issues
                    ],
                )
                for file in batch.files
            ],
        )