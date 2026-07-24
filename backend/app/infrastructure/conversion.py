from __future__ import annotations

import csv
from collections import deque
from collections.abc import Iterator
from pathlib import Path

from app.domain.enums import IssueSeverity
from app.domain.models import (
    ConversionIssue,
    ConversionResult,
    LayoutDefinition,
)
from app.infrastructure.exporters import CsvExporter
from app.infrastructure.parsers import ParserError, create_parser
from app.infrastructure.transformations import process_field_value


class ConversionEngine:
    """Converts one source file according to a versioned layout definition."""

    def convert(
        self,
        *,
        source_path: Path,
        output_path: Path,
        error_path: Path,
        layout: LayoutDefinition,
        source_encoding: str,
        issue_limit: int = 500,
        preview_limit: int = 0,
        max_rows: int | None = None,
    ) -> ConversionResult:
        result = ConversionResult()
        parser = create_parser(layout)
        ordered_fields = sorted(layout.fields, key=lambda item: item.order_index)
        fieldnames = [field.output_name for field in ordered_fields]
        seen_keys: set[tuple[str, ...]] = set()

        with CsvExporter(
            output_path,
            fieldnames=fieldnames,
            delimiter=layout.output_delimiter,
            encoding=layout.output_encoding,
            include_header=layout.include_header,
        ) as output, error_path.open(
            "w", encoding="utf-8-sig", newline=""
        ) as error_file:
            error_writer = csv.DictWriter(
                error_file,
                fieldnames=[
                    "linha",
                    "campo",
                    "codigo",
                    "severidade",
                    "mensagem",
                    "valor_original",
                    "linha_original",
                ],
                delimiter=";",
                lineterminator="\r\n",
            )
            error_writer.writeheader()

            for physical_row, raw_line in self._iter_data_lines(
                source_path,
                encoding=source_encoding,
                skip_top=layout.skip_top_lines,
                skip_bottom=layout.skip_bottom_lines,
            ):
                line = raw_line.rstrip("\r\n")
                if layout.ignore_blank_lines and not line.strip():
                    continue
                if max_rows is not None and result.total_rows >= max_rows:
                    break

                result.total_rows += 1
                row_values: dict[str, str] = {}
                row_issues: list[ConversionIssue] = []

                try:
                    prepared = parser.prepare(line)
                except ParserError as exc:
                    row_issues.append(
                        ConversionIssue(
                            row_number=physical_row,
                            field_name=None,
                            code="parser_error",
                            message=str(exc),
                            severity=IssueSeverity.ERROR,
                            raw_line_preview=line[:500],
                        )
                    )
                    prepared = None

                if prepared is not None:
                    for field in ordered_fields:
                        try:
                            raw_value = parser.extract(prepared, line, field)
                        except ParserError as exc:
                            raw_value = ""
                            row_issues.append(
                                ConversionIssue(
                                    row_number=physical_row,
                                    field_name=field.output_name,
                                    code="field_parser_error",
                                    message=str(exc),
                                    severity=IssueSeverity.ERROR,
                                    raw_line_preview=line[:500],
                                )
                            )

                        value, field_issues = process_field_value(
                            field,
                            raw_value,
                            row_number=physical_row,
                            raw_line_preview=line,
                            protect_csv_formula=layout.protect_csv_formula,
                        )
                        row_values[field.output_name] = value
                        row_issues.extend(field_issues)

                has_error = any(
                    issue.severity == IssueSeverity.ERROR for issue in row_issues
                )

                if not has_error and layout.deduplicate_by:
                    duplicate_key = tuple(
                        row_values.get(field_name, "")
                        for field_name in layout.deduplicate_by
                    )
                    if duplicate_key in seen_keys:
                        result.duplicate_rows += 1
                        row_issues.append(
                            ConversionIssue(
                                row_number=physical_row,
                                field_name=", ".join(layout.deduplicate_by),
                                code="duplicate",
                                message="Registro duplicado; a primeira ocorrência foi mantida.",
                                severity=IssueSeverity.WARNING,
                                raw_value=" | ".join(duplicate_key)[:500],
                                raw_line_preview=line[:500],
                            )
                        )
                    else:
                        seen_keys.add(duplicate_key)

                is_duplicate = any(issue.code == "duplicate" for issue in row_issues)
                if has_error:
                    result.invalid_rows += 1
                elif not is_duplicate:
                    output.write(row_values)
                    result.valid_rows += 1

                if preview_limit and len(result.preview_rows) < preview_limit:
                    preview_row = {name: row_values.get(name, "") for name in fieldnames}
                    preview_row["_row_number"] = str(physical_row)
                    preview_row["_status"] = (
                        "erro" if has_error else "duplicado" if is_duplicate else "válido"
                    )
                    result.preview_rows.append(preview_row)

                for issue in row_issues:
                    error_writer.writerow(
                        {
                            "linha": issue.row_number,
                            "campo": issue.field_name or "",
                            "codigo": issue.code,
                            "severidade": issue.severity.value,
                            "mensagem": issue.message,
                            "valor_original": issue.raw_value or "",
                            "linha_original": issue.raw_line_preview or "",
                        }
                    )
                    if len(result.issues) < issue_limit:
                        result.issues.append(issue)

        return result

    @staticmethod
    def _iter_data_lines(
        source_path: Path,
        *,
        encoding: str,
        skip_top: int,
        skip_bottom: int,
    ) -> Iterator[tuple[int, str]]:
        tail: deque[tuple[int, str]] = deque()
        with source_path.open(
            "r", encoding=encoding, errors="replace", newline=""
        ) as source:
            for physical_row, line in enumerate(source, start=1):
                if physical_row <= skip_top:
                    continue
                if skip_bottom:
                    tail.append((physical_row, line))
                    if len(tail) > skip_bottom:
                        yield tail.popleft()
                else:
                    yield physical_row, line
