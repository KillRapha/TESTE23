from __future__ import annotations

import shutil
from pathlib import Path
from typing import BinaryIO


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def save_file(self, key: str, source: Path | BinaryIO) -> str:
        destination = self._resolve(key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, Path):
            shutil.copyfile(source, destination)
        else:
            source.seek(0)
            with destination.open("wb") as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)
        return key

    def read_bytes(self, key: str) -> bytes:
        return self._resolve(key).read_bytes()

    def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            path.unlink()

    def exists(self, key: str) -> bool:
        return self._resolve(key).exists()

    def _resolve(self, key: str) -> Path:
        normalized = key.replace("\\", "/").lstrip("/")
        candidate = (self._root / normalized).resolve()
        if self._root != candidate and self._root not in candidate.parents:
            raise ValueError("Invalid storage key")
        return candidate
