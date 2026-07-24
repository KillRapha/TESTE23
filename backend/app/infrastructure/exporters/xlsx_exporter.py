from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


class XlsxExporter:
    """
    Gera arquivos Excel no formato XLSX.

    O modo write_only permite trabalhar com arquivos grandes
    sem carregar toda a planilha na memória.
    """

    def __init__(
        self,
        destination: Path,
        *,
        fieldnames: list[str],
        include_header: bool = True,
        sheet_name: str = "Dados",
    ) -> None:
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._destination = destination
        self._fieldnames = fieldnames
        self._include_header = include_header
        self._closed = False
        self._row_count = 0

        self._workbook = Workbook(write_only=True)

        self._worksheet = self._workbook.create_sheet(
            title=self._sanitize_sheet_name(sheet_name),
        )

        self._column_widths: dict[int, int] = {
            index: min(max(len(fieldname) + 2, 12), 50)
            for index, fieldname in enumerate(
                fieldnames,
                start=1,
            )
        }

        if include_header:
            self._write_header()

    @property
    def row_count(self) -> int:
        return self._row_count

    def write(
        self,
        row: dict[str, Any],
    ) -> None:
        """
        Grava uma linha seguindo a ordem de fieldnames.
        """

        values: list[Any] = []

        for column_index, fieldname in enumerate(
            self._fieldnames,
            start=1,
        ):
            raw_value = row.get(fieldname)

            value = self._normalize_value(raw_value)

            values.append(value)

            displayed_length = len(
                self._value_as_text(value)
            )

            current_width = self._column_widths.get(
                column_index,
                12,
            )

            self._column_widths[column_index] = min(
                max(current_width, displayed_length + 2),
                60,
            )

        self._worksheet.append(values)
        self._row_count += 1

    def close(self) -> None:
        """
        Finaliza e salva o arquivo XLSX.
        """

        if self._closed:
            return

        self._apply_column_widths()

        self._workbook.save(self._destination)

        self._closed = True

    def __enter__(self) -> "XlsxExporter":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc: object,
        traceback: object,
    ) -> None:
        if exc_type is None:
            self.close()

    def _write_header(self) -> None:
        header_cells: list[WriteOnlyCell] = []

        for fieldname in self._fieldnames:
            cell = WriteOnlyCell(
                self._worksheet,
                value=fieldname,
            )

            cell.font = Font(
                bold=True,
                color="FFFFFF",
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="1F4E78",
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

            header_cells.append(cell)

        self._worksheet.append(header_cells)

    def _apply_column_widths(self) -> None:
        for column_index, width in self._column_widths.items():
            column_letter = get_column_letter(column_index)

            self._worksheet.column_dimensions[
                column_letter
            ].width = width

    @staticmethod
    def _sanitize_sheet_name(
        sheet_name: str,
    ) -> str:
        invalid_characters = {
            "\\",
            "/",
            "*",
            "?",
            ":",
            "[",
            "]",
        }

        cleaned = "".join(
            character
            for character in sheet_name
            if character not in invalid_characters
        ).strip()

        if not cleaned:
            cleaned = "Dados"

        return cleaned[:31]

    @staticmethod
    def _normalize_value(
        value: Any,
    ) -> Any:
        """
        Mantém códigos como texto e converte apenas valores
        que já vierem como tipos numéricos ou datas.
        """

        if value is None:
            return None

        if isinstance(
            value,
            (
                int,
                float,
                Decimal,
                date,
                datetime,
                bool,
            ),
        ):
            return value

        text = str(value).strip()

        if text == "":
            return None

        return text

    @staticmethod
    def decimal_value(
        value: Any,
        *,
        decimal_separator: str = ".",
        thousands_separator: str | None = None,
    ) -> Decimal | None:
        """
        Função auxiliar para converter valores decimais
        quando necessário.
        """

        if value is None:
            return None

        if isinstance(value, Decimal):
            return value

        if isinstance(value, int):
            return Decimal(value)

        if isinstance(value, float):
            return Decimal(str(value))

        text = str(value).strip()

        if not text:
            return None

        if thousands_separator:
            text = text.replace(
                thousands_separator,
                "",
            )

        if decimal_separator != ".":
            text = text.replace(
                decimal_separator,
                ".",
            )

        try:
            return Decimal(text)
        except InvalidOperation:
            return None

    @staticmethod
    def _value_as_text(
        value: Any,
    ) -> str:
        if value is None:
            return ""

        if isinstance(value, datetime):
            return value.strftime(
                "%d/%m/%Y %H:%M:%S",
            )

        if isinstance(value, date):
            return value.strftime(
                "%d/%m/%Y",
            )

        return str(value)