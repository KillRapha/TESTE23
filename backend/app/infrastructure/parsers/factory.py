from __future__ import annotations

from app.domain.enums import ParserType
from app.domain.models import LayoutDefinition
from app.infrastructure.parsers.base import LineParser
from app.infrastructure.parsers.delimited import DelimitedParser
from app.infrastructure.parsers.fixed_width import FixedWidthParser
from app.infrastructure.parsers.multi_space import MultiSpaceParser


def create_parser(layout: LayoutDefinition) -> LineParser:
    if layout.parser_type == ParserType.FIXED_WIDTH:
        return FixedWidthParser()
    if layout.parser_type == ParserType.MULTI_SPACE:
        min_spaces = int(layout.parser_options.get("min_spaces", 2))
        return MultiSpaceParser(min_spaces=min_spaces)
    if layout.parser_type == ParserType.DELIMITER:
        return DelimitedParser(
            delimiter=layout.delimiter or ";",
            quotechar=str(layout.parser_options.get("quotechar", '"')),
            escapechar=layout.parser_options.get("escapechar"),
        )
    raise ValueError(f"Parser não suportado: {layout.parser_type}")
