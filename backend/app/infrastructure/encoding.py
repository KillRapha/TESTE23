from __future__ import annotations

from pathlib import Path

from charset_normalizer import from_bytes


_BOMS: tuple[tuple[bytes, str], ...] = (
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe", "utf-16-le"),
    (b"\xfe\xff", "utf-16-be"),
)


def detect_encoding(path: Path, sample_size: int = 256 * 1024) -> str:
    """Detect common business-file encodings with deterministic fallbacks.

    Short Brazilian legacy files are frequently Windows-1252, but statistical
    detectors can classify the same bytes as unrelated code pages. We first
    recognize BOMs and strict UTF-8, then prefer Windows-1252 before asking
    charset-normalizer to handle less common input.
    """

    sample = path.read_bytes()[:sample_size]
    if not sample:
        return "utf-8"

    for bom, encoding in _BOMS:
        if sample.startswith(bom):
            return encoding

    if all(byte < 128 for byte in sample):
        return "utf-8"

    try:
        sample.decode("utf-8", errors="strict")
        return "utf-8"
    except UnicodeDecodeError:
        pass

    try:
        sample.decode("windows-1252", errors="strict")
        return "windows-1252"
    except UnicodeDecodeError:
        pass

    match = from_bytes(sample).best()
    if match and match.encoding:
        encoding = match.encoding.lower().replace("_", "-")
        aliases = {
            "cp1252": "windows-1252",
            "latin-1": "windows-1252",
            "iso-8859-1": "windows-1252",
        }
        return aliases.get(encoding, encoding)

    for fallback in ("latin-1",):
        try:
            sample.decode(fallback, errors="strict")
            return fallback
        except UnicodeDecodeError:
            continue
    return "utf-8"
