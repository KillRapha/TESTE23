from __future__ import annotations

import codecs
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.enums import DataType, ParserType, SourceType


class LayoutFieldBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    output_name: str = Field(min_length=1, max_length=120)
    order_index: int = Field(ge=0)
    source_type: SourceType
    data_type: DataType = DataType.TEXT
    required: bool = False
    start_position: int | None = Field(default=None, ge=1)
    end_position: int | None = Field(default=None, ge=1)
    source_index: int | None = Field(default=None, ge=0)
    fixed_value: str | None = None
    default_value: str | None = None
    max_length: int | None = Field(default=None, ge=1)
    decimal_separator: str = Field(default=",", min_length=1, max_length=2)
    thousands_separator: str | None = Field(default=".", max_length=2)
    decimal_scale: int = Field(default=2, ge=0, le=10)
    date_input_format: str | None = Field(default=None, max_length=50)
    date_output_format: str = Field(default="%Y-%m-%d", max_length=50)
    transformations: list[str] = Field(default_factory=list)
    validation_rules: dict[str, Any] = Field(default_factory=dict)

    @field_validator("output_name")
    @classmethod
    def normalize_output_name(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_source_configuration(self) -> "LayoutFieldBase":
        if self.source_type == SourceType.POSITION:
            if self.start_position is None or self.end_position is None:
                raise ValueError("Informe as posições inicial e final para campos por posição.")
            if self.end_position < self.start_position:
                raise ValueError("A posição final deve ser maior ou igual à posição inicial.")
        elif self.source_type == SourceType.INDEX and self.source_index is None:
            raise ValueError("Informe o índice de origem para campos por índice.")
        elif self.source_type == SourceType.FIXED and self.fixed_value is None:
            raise ValueError("Informe o valor constante para campos de valor fixo.")

        if (
            self.data_type in {DataType.INTEGER, DataType.DECIMAL}
            and self.thousands_separator
            and self.thousands_separator == self.decimal_separator
        ):
            raise ValueError("O separador de milhar deve ser diferente do separador decimal.")
        return self


class LayoutFieldCreate(LayoutFieldBase):
    pass


class LayoutFieldRead(LayoutFieldBase):
    id: str

    model_config = ConfigDict(from_attributes=True)


class LayoutBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    parser_type: ParserType
    delimiter: str | None = Field(default=None, min_length=1, max_length=1)
    parser_options: dict[str, Any] = Field(default_factory=dict)
    output_delimiter: str = Field(default=";", min_length=1, max_length=1)
    output_encoding: str = Field(default="utf-8-sig", min_length=1, max_length=40)
    include_header: bool = True
    skip_top_lines: int = Field(default=0, ge=0, le=10000)
    skip_bottom_lines: int = Field(default=0, ge=0, le=10000)
    ignore_blank_lines: bool = True
    protect_csv_formula: bool = True
    deduplicate_by: list[str] = Field(default_factory=list)
    active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("output_encoding")
    @classmethod
    def validate_output_encoding(cls, value: str) -> str:
        normalized = value.strip()
        try:
            codecs.lookup(normalized)
        except LookupError as exc:
            raise ValueError("A codificação de saída informada não é suportada.") from exc
        return normalized

    @model_validator(mode="after")
    def validate_parser(self) -> "LayoutBase":
        if self.parser_type == ParserType.DELIMITER:
            if not self.delimiter:
                raise ValueError("Informe o delimitador de entrada.")
            quotechar = self.parser_options.get("quotechar", '"')
            escapechar = self.parser_options.get("escapechar")
            if not isinstance(quotechar, str) or len(quotechar) != 1:
                raise ValueError("O caractere de aspas deve conter exatamente um caractere.")
            if escapechar is not None and (
                not isinstance(escapechar, str) or len(escapechar) != 1
            ):
                raise ValueError("O caractere de escape deve conter exatamente um caractere.")
        elif self.parser_type == ParserType.MULTI_SPACE:
            min_spaces = self.parser_options.get("min_spaces", 2)
            if isinstance(min_spaces, bool) or not isinstance(min_spaces, int):
                raise ValueError("O mínimo de espaços deve ser um número inteiro.")
            if min_spaces < 1 or min_spaces > 100:
                raise ValueError("O mínimo de espaços deve estar entre 1 e 100.")
        return self


class LayoutCreate(LayoutBase):
    fields: list[LayoutFieldCreate] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_fields(self) -> "LayoutCreate":
        canonical_names = {
            field.output_name.casefold(): field.output_name for field in self.fields
        }
        names = [field.output_name.casefold() for field in self.fields]
        orders = [field.order_index for field in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("Os nomes das colunas de saída não podem se repetir.")
        if len(orders) != len(set(orders)):
            raise ValueError("A ordem das colunas não pode se repetir.")

        normalized_deduplication: list[str] = []
        missing_keys: list[str] = []
        for key in self.deduplicate_by:
            canonical = canonical_names.get(key.casefold())
            if canonical is None:
                missing_keys.append(key)
            elif canonical not in normalized_deduplication:
                normalized_deduplication.append(canonical)
        if missing_keys:
            raise ValueError(
                f"A deduplicação referencia colunas inexistentes: {sorted(missing_keys)}"
            )
        self.deduplicate_by = normalized_deduplication
        return self


class LayoutUpdate(LayoutCreate):
    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")


class LayoutSummary(BaseModel):
    id: str
    code: str
    name: str
    description: str | None
    version: int
    parser_type: ParserType
    active: bool
    field_count: int
    updated_at: str


class LayoutRead(LayoutBase):
    id: str
    version: int
    fields: list[LayoutFieldRead]
    created_at: str
    updated_at: str


class LayoutCloneRequest(BaseModel):
    new_code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    new_name: str = Field(min_length=2, max_length=160)
