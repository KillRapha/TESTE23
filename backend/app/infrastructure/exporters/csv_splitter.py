from __future__ import annotations

import csv
from pathlib import Path
from typing import TextIO


class CsvSplitter:
    """Divide um CSV em partes menores e independentes."""

    def split(
        self,
        source: Path,
        *,
        rows_per_file: int,
        delimiter: str,
        encoding: str,
        include_header: bool,
    ) -> list[Path]:
        if rows_per_file < 1:
            raise ValueError(
                "rows_per_file deve ser maior que zero"
            )

        generated: list[Path] = []

        part_file: TextIO | None = None
        writer: csv.writer | None = None

        rows_in_part = 0
        part_number = 0

        def open_part() -> csv.writer:
            nonlocal part_file
            nonlocal rows_in_part
            nonlocal part_number

            if part_file is not None:
                part_file.close()

            part_number += 1
            rows_in_part = 0

            path = source.with_name(
                f"{source.stem}-parte-{part_number:03d}"
                f"{source.suffix or '.csv'}"
            )

            part_file = path.open(
                "w",
                encoding=encoding,
                newline="",
                errors="strict",
            )

            generated.append(path)

            return csv.writer(
                part_file,
                delimiter=delimiter,
                quoting=csv.QUOTE_MINIMAL,
                lineterminator="\r\n",
            )

        try:
            with source.open(
                "r",
                encoding=encoding,
                newline="",
                errors="strict",
            ) as source_file:
                reader = csv.reader(
                    source_file,
                    delimiter=delimiter,
                )

                header = (
                    next(reader, None)
                    if include_header
                    else None
                )

                writer = open_part()

                if header is not None:
                    writer.writerow(header)

                for row in reader:
                    if rows_in_part >= rows_per_file:
                        writer = open_part()

                        if header is not None:
                            writer.writerow(header)

                    writer.writerow(row)
                    rows_in_part += 1
        finally:
            if part_file is not None:
                part_file.close()

        source.unlink(missing_ok=True)

        return generated