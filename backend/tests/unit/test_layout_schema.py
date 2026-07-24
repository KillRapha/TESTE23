from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.layout import LayoutCreate


def _field(**overrides: object) -> dict[str, object]:
    value: dict[str, object] = {
        "output_name": "CODIGO",
        "order_index": 0,
        "source_type": "index",
        "source_index": 0,
        "data_type": "text",
        "required": True,
    }
    value.update(overrides)
    return value


def _layout(**overrides: object) -> dict[str, object]:
    value: dict[str, object] = {
        "code": "test",
        "name": "Layout de teste",
        "parser_type": "delimiter",
        "delimiter": ";",
        "parser_options": {},
        "output_delimiter": ";",
        "output_encoding": "utf-8-sig",
        "deduplicate_by": ["codigo"],
        "fields": [_field()],
    }
    value.update(overrides)
    return value


def test_deduplication_keys_are_normalized_to_output_name() -> None:
    layout = LayoutCreate.model_validate(_layout())

    assert layout.code == "TEST"
    assert layout.deduplicate_by == ["CODIGO"]


@pytest.mark.parametrize(
    ("field", "message"),
    [
        (
            _field(
                data_type="decimal",
                decimal_separator=".",
                thousands_separator=".",
            ),
            "separador de milhar",
        ),
    ],
)
def test_invalid_numeric_separators_are_rejected(
    field: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        LayoutCreate.model_validate(_layout(fields=[field]))


def test_multi_character_csv_delimiter_is_rejected() -> None:
    with pytest.raises(ValidationError):
        LayoutCreate.model_validate(_layout(output_delimiter=";;"))


def test_invalid_delimited_parser_options_are_rejected() -> None:
    with pytest.raises(ValidationError, match="caractere de aspas"):
        LayoutCreate.model_validate(_layout(parser_options={"quotechar": "xx"}))


def test_invalid_output_encoding_is_rejected() -> None:
    with pytest.raises(ValidationError, match="codificação de saída"):
        LayoutCreate.model_validate(_layout(output_encoding="encoding-inexistente"))
