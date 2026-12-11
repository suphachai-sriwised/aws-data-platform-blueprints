"""Core detection and zero-loss repair functions for UTF-16LE and CP874 mojibake."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

# Thai Unicode block: U+0E00..U+0E7F. When UTF-16LE bytes are decoded as Latin-1,
# every Thai char becomes (<low_byte>, '\x0e').
_UTF16LE_THAI_MARKER = "\x0e"
_THAI_CHAR_RE = re.compile(r"[\u0E00-\u0E7F]")
_CP874_LATIN1_RE = re.compile(r"[\xA1-\xFB]{2,}")


@dataclass(frozen=True)
class RepairResult:
    value: str
    repaired: bool
    strategy: str  # "none" | "utf16le" | "cp874"


def repair_text_value(value: str) -> RepairResult:
    """Repair a single corrupted string if it matches known mojibake signatures.

    Returns the original string untouched if no safe lossless repair applies.
    """
    if not value:
        return RepairResult(value=value, repaired=False, strategy="none")

    # 1. UTF-16LE bytes mis-decoded as Latin-1 (contains 0x0E high-byte markers)
    if _UTF16LE_THAI_MARKER in value and len(value) % 2 == 0:
        try:
            raw = value.encode("latin-1")
            decoded = raw.decode("utf-16le")
            if _THAI_CHAR_RE.search(decoded) and "\x00" not in decoded:
                return RepairResult(value=decoded, repaired=True, strategy="utf16le")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

    # 2. CP874 (TIS-620) bytes mis-decoded as Latin-1
    if _CP874_LATIN1_RE.search(value) and not _THAI_CHAR_RE.search(value):
        try:
            raw = value.encode("latin-1")
            decoded = raw.decode("cp874")
            if _THAI_CHAR_RE.search(decoded):
                return RepairResult(value=decoded, repaired=True, strategy="cp874")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

    return RepairResult(value=value, repaired=False, strategy="none")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
