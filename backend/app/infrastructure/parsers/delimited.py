from __future__ import annotations

import csv
from io import StringIO

from app.infrastructure.parsers.base import LineParser, ParserError


class DelimitedParser(LineParser):
    def __init__(
        self,
        delimiter: str,
        *,
        quotechar: str = '"',
        escapechar: str | None = None,
    ) -> None:
        if not delimiter:
            raise ValueError("delimiter is required")
        self._delimiter = delimiter
        self._quotechar = quotechar
        self._escapechar = escapechar

    def prepare(self, line: str) -> list[str]:
        try:
            reader = csv.reader(
                StringIO(line),
                delimiter=self._delimiter,
                quotechar=self._quotechar,
                escapechar=self._escapechar,
                strict=True,
            )
            return next(reader)
        except (csv.Error, StopIteration) as exc:
            raise ParserError(f"Linha delimitada inválida: {exc}") from exc
