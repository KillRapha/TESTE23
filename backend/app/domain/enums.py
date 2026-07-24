from __future__ import annotations

from enum import StrEnum


class ParserType(StrEnum):
    FIXED_WIDTH = "fixed_width"
    MULTI_SPACE = "multi_space"
    DELIMITER = "delimiter"


class SourceType(StrEnum):
    POSITION = "position"
    INDEX = "index"
    FIXED = "fixed"


class DataType(StrEnum):
    TEXT = "text"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    BOOLEAN = "boolean"


class ImportStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class IssueSeverity(StrEnum):
    WARNING = "warning"
    ERROR = "error"
