from __future__ import annotations

import csv
from pathlib import Path
from typing import TextIO


class CsvExporter:
    """Grava registros processados em um arquivo CSV."""

    def __init__(
        self,
        destination: Path,
        *,
        fieldnames: list[str],
        delimiter: str,
        encoding: str,
        include_header: bool,
    ) -> None:
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._file: TextIO = destination.open(
            "w",
            encoding=encoding,
            newline="",
            errors="strict",
        )

        self._writer = csv.DictWriter(
            self._file,
            fieldnames=fieldnames,
            delimiter=delimiter,
            quoting=csv.QUOTE_MINIMAL,
            extrasaction="ignore",
            lineterminator="\r\n",
        )

        if include_header:
            self._writer.writeheader()

    def write(
        self,
        row: dict[str, str],
    ) -> None:
        """Grava uma linha no arquivo CSV."""

        self._writer.writerow(row)

    def close(self) -> None:
        """Fecha o arquivo, caso ainda esteja aberto."""

        if not self._file.closed:
            self._file.close()

    def __enter__(self) -> "CsvExporter":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc: object,
        traceback: object,
    ) -> None:
        self.close()