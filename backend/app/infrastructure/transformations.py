from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.domain.enums import DataType, IssueSeverity
from app.domain.models import ConversionIssue, LayoutFieldDefinition


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def apply_transformations(value: str, transformations: tuple[str, ...]) -> str:
    result = value
    for raw_rule in transformations:
        rule = raw_rule.strip()
        if not rule:
            continue
        name, separator, argument = rule.partition(":")
        name = name.casefold()

        if name == "strip":
            result = result.strip()
        elif name == "upper":
            result = result.upper()
        elif name == "lower":
            result = result.lower()
        elif name == "title":
            result = result.title()
        elif name == "collapse_spaces":
            result = re.sub(r"\s+", " ", result).strip()
        elif name == "remove_accents":
            normalized = unicodedata.normalize("NFKD", result)
            result = "".join(char for char in normalized if not unicodedata.combining(char))
        elif name == "digits_only":
            result = re.sub(r"\D+", "", result)
        elif name == "alphanumeric_only":
            result = re.sub(r"[^0-9A-Za-zÀ-ÖØ-öø-ÿ]+", "", result)
        elif name == "remove_leading_zeros":
            result = result.lstrip("0") or "0"
        elif name == "replace" and separator:
            old, second_separator, new = argument.partition(":")
            if second_separator:
                result = result.replace(old, new)
        elif name == "prefix" and separator:
            result = f"{argument}{result}"
        elif name == "suffix" and separator:
            result = f"{result}{argument}"
        elif name == "truncate" and separator:
            try:
                result = result[: int(argument)]
            except ValueError:
                continue
        elif name == "default" and separator and not result.strip():
            result = argument
    return result


def process_field_value(
    field: LayoutFieldDefinition,
    raw_value: str,
    *,
    row_number: int,
    raw_line_preview: str,
    protect_csv_formula: bool,
) -> tuple[str, list[ConversionIssue]]:
    issues: list[ConversionIssue] = []
    value = apply_transformations(raw_value, field.transformations)
    value = value.strip()

    value_map = field.validation_rules.get("value_map")
    if isinstance(value_map, dict):
        value = str(value_map.get(value, value))

    if not value and field.default_value is not None:
        value = field.default_value

    if not value:
        if field.required:
            issues.append(
                _issue(
                    field,
                    row_number,
                    "required",
                    "Campo obrigatório não informado.",
                    raw_value,
                    raw_line_preview,
                )
            )
        return "", issues

    try:
        value = _coerce(field, value)
    except ValueError as exc:
        issues.append(
            _issue(
                field,
                row_number,
                "invalid_type",
                str(exc),
                raw_value,
                raw_line_preview,
            )
        )
        return value, issues

    if field.max_length is not None and len(value) > field.max_length:
        issues.append(
            _issue(
                field,
                row_number,
                "max_length",
                f"Valor excede o limite de {field.max_length} caracteres.",
                value,
                raw_line_preview,
            )
        )

    minimum_length = field.validation_rules.get("min_length")
    if isinstance(minimum_length, int) and len(value) < minimum_length:
        issues.append(
            _issue(
                field,
                row_number,
                "min_length",
                f"Valor deve ter pelo menos {minimum_length} caracteres.",
                value,
                raw_line_preview,
            )
        )

    pattern = field.validation_rules.get("regex")
    if isinstance(pattern, str) and not re.fullmatch(pattern, value):
        issues.append(
            _issue(
                field,
                row_number,
                "regex",
                "Valor não atende ao formato esperado.",
                value,
                raw_line_preview,
            )
        )

    allowed_values = field.validation_rules.get("allowed_values")
    if isinstance(allowed_values, list) and value not in {str(item) for item in allowed_values}:
        issues.append(
            _issue(
                field,
                row_number,
                "allowed_values",
                "Valor não está na lista de valores permitidos.",
                value,
                raw_line_preview,
            )
        )

    if (
        protect_csv_formula
        and field.data_type == DataType.TEXT
        and value.startswith(_FORMULA_PREFIXES)
    ):
        value = f"'{value}"

    return value, issues


def _coerce(field: LayoutFieldDefinition, value: str) -> str:
    if field.data_type == DataType.TEXT:
        return value
    if field.data_type == DataType.INTEGER:
        cleaned = value.replace(" ", "")
        if field.thousands_separator:
            cleaned = cleaned.replace(field.thousands_separator, "")
        if field.decimal_separator and field.decimal_separator in cleaned:
            decimal_value = _parse_decimal(field, cleaned)
            if decimal_value != decimal_value.to_integral_value():
                raise ValueError("Número inteiro inválido.")
            return str(int(decimal_value))
        try:
            return str(int(cleaned))
        except ValueError as exc:
            raise ValueError("Número inteiro inválido.") from exc
    if field.data_type == DataType.DECIMAL:
        decimal_value = _parse_decimal(field, value)
        quantizer = Decimal(1).scaleb(-field.decimal_scale)
        decimal_value = decimal_value.quantize(quantizer, rounding=ROUND_HALF_UP)
        rendered = f"{decimal_value:.{field.decimal_scale}f}"
        if field.decimal_separator != ".":
            rendered = rendered.replace(".", field.decimal_separator)
        return rendered
    if field.data_type == DataType.DATE:
        if not field.date_input_format:
            raise ValueError("Formato de entrada da data não configurado.")
        try:
            parsed = datetime.strptime(value, field.date_input_format)
        except ValueError as exc:
            raise ValueError("Data inválida para o formato configurado.") from exc
        return parsed.strftime(field.date_output_format)
    if field.data_type == DataType.BOOLEAN:
        normalized = value.strip().casefold()
        true_values = {
            str(item).casefold()
            for item in field.validation_rules.get(
                "true_values", ["1", "true", "sim", "s", "yes", "y"]
            )
        }
        false_values = {
            str(item).casefold()
            for item in field.validation_rules.get(
                "false_values", ["0", "false", "nao", "não", "n", "no"]
            )
        }
        if normalized in true_values:
            return str(field.validation_rules.get("true_output", "1"))
        if normalized in false_values:
            return str(field.validation_rules.get("false_output", "0"))
        raise ValueError("Valor booleano inválido.")
    return value


def _parse_decimal(field: LayoutFieldDefinition, value: str) -> Decimal:
    cleaned = value.strip().replace(" ", "")
    if field.thousands_separator:
        cleaned = cleaned.replace(field.thousands_separator, "")
    if field.decimal_separator and field.decimal_separator != ".":
        cleaned = cleaned.replace(field.decimal_separator, ".")
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Número decimal inválido.") from exc


def _issue(
    field: LayoutFieldDefinition,
    row_number: int,
    code: str,
    message: str,
    raw_value: str,
    raw_line_preview: str,
) -> ConversionIssue:
    return ConversionIssue(
        row_number=row_number,
        field_name=field.output_name,
        code=code,
        message=message,
        severity=IssueSeverity.ERROR,
        raw_value=raw_value[:500],
        raw_line_preview=raw_line_preview[:500],
    )
