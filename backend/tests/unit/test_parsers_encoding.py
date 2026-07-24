from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.enums import DataType, SourceType
from app.domain.models import LayoutFieldDefinition
from app.infrastructure.encoding import detect_encoding
from app.infrastructure.parsers.base import ParserError
from app.infrastructure.parsers.delimited import DelimitedParser
from app.infrastructure.parsers.fixed_width import FixedWidthParser
from app.infrastructure.parsers.multi_space import MultiSpaceParser


def _field(**overrides: object) -> LayoutFieldDefinition:
    values: dict[str, object] = {
        "output_name": "CAMPO",
        "order_index": 0,
        "source_type": SourceType.INDEX,
        "source_index": 0,
        "data_type": DataType.TEXT,
    }
    values.update(overrides)
    return LayoutFieldDefinition(**values)  # type: ignore[arg-type]


def test_multi_space_preserves_spaces_inside_description() -> None:
    parser = MultiSpaceParser(min_spaces=2)

    assert parser.prepare("A100   Filtro de oleo premium   15") == [
        "A100",
        "Filtro de oleo premium",
        "15",
    ]


def test_delimited_parser_respects_quoted_delimiter() -> None:
    parser = DelimitedParser(delimiter=";")

    assert parser.prepare('A100;"Filtro; premium";42,90') == [
        "A100",
        "Filtro; premium",
        "42,90",
    ]


def test_invalid_delimited_line_raises_domain_parser_error() -> None:
    parser = DelimitedParser(delimiter=";")

    with pytest.raises(ParserError, match="Linha delimitada inválida"):
        parser.prepare('A100;"texto sem fechamento')


def test_fixed_width_extracts_inclusive_business_positions() -> None:
    parser = FixedWidthParser()
    line = "ABCDEF123"
    field = _field(
        source_type=SourceType.POSITION,
        source_index=None,
        start_position=2,
        end_position=5,
    )

    assert parser.extract(parser.prepare(line), line, field) == "BCDE"


def test_encoding_detection_handles_utf8_bom_and_windows_1252(tmp_path: Path) -> None:
    utf8_file = tmp_path / "utf8.txt"
    utf8_file.write_bytes(b"\xef\xbb\xbfCODIGO;DESCRICAO\n")
    assert detect_encoding(utf8_file) == "utf-8-sig"

    windows_file = tmp_path / "windows.txt"
    windows_file.write_bytes("AÇÃO;PREÇO\n".encode("windows-1252"))
    assert detect_encoding(windows_file) == "windows-1252"
