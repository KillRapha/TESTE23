from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domain.enums import DataType, IssueSeverity, ParserType, SourceType


@dataclass(frozen=True, slots=True)
class LayoutFieldDefinition:
    output_name: str
    order_index: int
    source_type: SourceType
    data_type: DataType
    required: bool = False
    start_position: int | None = None
    end_position: int | None = None
    source_index: int | None = None
    fixed_value: str | None = None
    default_value: str | None = None
    max_length: int | None = None
    decimal_separator: str = ","
    thousands_separator: str | None = "."
    decimal_scale: int = 2
    date_input_format: str | None = None
    date_output_format: str = "%Y-%m-%d"
    transformations: tuple[str, ...] = ()
    validation_rules: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class LayoutDefinition:
    id: str
    code: str
    name: str
    description: str | None
    version: int
    parser_type: ParserType
    delimiter: str | None
    parser_options: dict[str, Any]
    output_delimiter: str
    output_encoding: str
    include_header: bool
    skip_top_lines: int
    skip_bottom_lines: int
    ignore_blank_lines: bool
    protect_csv_formula: bool
    deduplicate_by: tuple[str, ...]
    fields: tuple[LayoutFieldDefinition, ...]


@dataclass(frozen=True, slots=True)
class ConversionIssue:
    row_number: int
    field_name: str | None
    code: str
    message: str
    severity: IssueSeverity
    raw_value: str | None = None
    raw_line_preview: str | None = None


@dataclass(slots=True)
class ConversionResult:
    total_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    duplicate_rows: int = 0
    issues: list[ConversionIssue] = field(default_factory=list)
    preview_rows: list[dict[str, str]] = field(default_factory=list)
