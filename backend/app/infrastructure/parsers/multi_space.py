from __future__ import annotations

import re

from app.infrastructure.parsers.base import LineParser


class MultiSpaceParser(LineParser):
    def __init__(self, min_spaces: int = 2) -> None:
        if min_spaces < 1:
            raise ValueError("min_spaces must be at least 1")
        self._pattern = re.compile(rf"\s{{{min_spaces},}}")

    def prepare(self, line: str) -> list[str]:
        return self._pattern.split(line.strip()) if line.strip() else []
