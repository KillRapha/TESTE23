from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.domain.enums import SourceType
from app.domain.models import LayoutFieldDefinition


class ParserError(ValueError):
    pass


class LineParser(ABC):
    @abstractmethod
    def prepare(self, line: str) -> Any:
        """Parse a line once so multiple fields can reuse the result."""

    def extract(
        self,
        prepared: Any,
        original_line: str,
        field: LayoutFieldDefinition,
    ) -> str:
        if field.source_type == SourceType.FIXED:
            return field.fixed_value or ""
        if field.source_type == SourceType.POSITION:
            if field.start_position is None or field.end_position is None:
                raise ParserError(f"Campo {field.output_name} sem posições configuradas")
            start = field.start_position - 1
            end = field.end_position
            return original_line[start:end]
        if field.source_type == SourceType.INDEX:
            return self.extract_index(prepared, field)
        raise ParserError(f"Tipo de origem não suportado: {field.source_type}")

    def extract_index(self, prepared: Any, field: LayoutFieldDefinition) -> str:
        if field.source_index is None:
            raise ParserError(f"Campo {field.output_name} sem índice configurado")
        try:
            return str(prepared[field.source_index])
        except (IndexError, KeyError, TypeError):
            return ""
