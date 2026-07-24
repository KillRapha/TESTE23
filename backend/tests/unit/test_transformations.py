from __future__ import annotations

from app.domain.enums import DataType, SourceType
from app.domain.models import LayoutFieldDefinition
from app.infrastructure.transformations import apply_transformations, process_field_value


def field(**overrides: object) -> LayoutFieldDefinition:
    defaults: dict[str, object] = {
        "output_name": "VALOR",
        "order_index": 0,
        "source_type": SourceType.INDEX,
        "source_index": 0,
        "data_type": DataType.TEXT,
        "transformations": ("strip",),
    }
    defaults.update(overrides)
    return LayoutFieldDefinition(**defaults)  # type: ignore[arg-type]


def test_applies_text_transformations_in_order() -> None:
    result = apply_transformations(
        "  ação   premium  ",
        ("strip", "collapse_spaces", "remove_accents", "upper"),
    )
    assert result == "ACAO PREMIUM"


def test_formats_brazilian_decimal() -> None:
    value, issues = process_field_value(
        field(
            data_type=DataType.DECIMAL,
            decimal_separator=",",
            thousands_separator=".",
            decimal_scale=2,
        ),
        "1.234,5",
        row_number=2,
        raw_line_preview="1.234,5",
        protect_csv_formula=True,
    )
    assert value == "1234,50"
    assert issues == []


def test_required_and_invalid_type_generate_issues() -> None:
    _, required_issues = process_field_value(
        field(required=True),
        "",
        row_number=3,
        raw_line_preview="",
        protect_csv_formula=True,
    )
    _, type_issues = process_field_value(
        field(data_type=DataType.INTEGER),
        "ABC",
        row_number=4,
        raw_line_preview="ABC",
        protect_csv_formula=True,
    )
    assert required_issues[0].code == "required"
    assert type_issues[0].code == "invalid_type"


def test_protects_text_from_csv_formula_execution() -> None:
    value, issues = process_field_value(
        field(),
        "=1+1",
        row_number=1,
        raw_line_preview="=1+1",
        protect_csv_formula=True,
    )
    assert value == "'=1+1"
    assert issues == []
