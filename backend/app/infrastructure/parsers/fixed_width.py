from __future__ import annotations

from app.infrastructure.parsers.base import LineParser


class FixedWidthParser(LineParser):
    def prepare(self, line: str) -> str:
        return line
