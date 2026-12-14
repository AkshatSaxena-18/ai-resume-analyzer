"""Conservative text normalization for extracted documents."""

import re
import unicodedata

_BULLET_RE = re.compile(r"^[\s]*[•●▪◦‣·]\s*")
_SPACE_RE = re.compile(r"[ \t]+")


def normalize_text(text: str) -> str:
    """Normalize Unicode, whitespace, and common PDF bullet characters."""

    normalized = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines: list[str] = []
    for raw_line in normalized.split("\n"):
        line = _BULLET_RE.sub("- ", raw_line)
        line = _SPACE_RE.sub(" ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)

