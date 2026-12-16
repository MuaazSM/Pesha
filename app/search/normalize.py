"""Query processing (§6.1): NFC, whitespace, length cap, script detection by Unicode range, tokens.

These are string rules, not models.
"""
from __future__ import annotations

import re
import unicodedata

STOP_WORDS = frozenset(
    "a an and are as at be by for from in is it of on or that the to with who which "
    "work works working worker job does do doing i my me am".split()
)

# (name, first code point, last code point); Latin is everything below U+0250 (App. C, §6.1).
SCRIPT_RANGES: tuple[tuple[str, int, int], ...] = (
    ("latin", 0x0000, 0x024F),
    ("devanagari", 0x0900, 0x097F),
    ("bengali", 0x0980, 0x09FF),
    ("gurmukhi", 0x0A00, 0x0A7F),
    ("gujarati", 0x0A80, 0x0AFF),
    ("odia", 0x0B00, 0x0B7F),
    ("tamil", 0x0B80, 0x0BFF),
    ("telugu", 0x0C00, 0x0C7F),
    ("kannada", 0x0C80, 0x0CFF),
    ("malayalam", 0x0D00, 0x0D7F),
    ("arabic", 0x0600, 0x06FF),
)
SCRIPT_NAMES: tuple[str, ...] = tuple(name for name, _, _ in SCRIPT_RANGES) + ("other",)

_WHITESPACE = re.compile(r"\s+")


def normalize(text: str, max_chars: int = 500) -> str:
    """Unicode NFC, collapse whitespace, trim, cap at max_chars."""
    text = unicodedata.normalize("NFC", text or "")
    text = _WHITESPACE.sub(" ", text).strip()
    return text[:max_chars].strip()


def _is_letter_or_mark(ch: str) -> bool:
    return unicodedata.category(ch)[0] in ("L", "M")


def _is_token_char(ch: str) -> bool:
    return unicodedata.category(ch)[0] in ("L", "M", "N")


def query_ok(text: str) -> bool:
    """True if the text holds at least 2 letters or digits."""
    count = 0
    for ch in text or "":
        if unicodedata.category(ch)[0] in ("L", "N"):
            count += 1
            if count >= 2:
                return True
    return False


def _script_of(ch: str) -> str:
    cp = ord(ch)
    for name, low, high in SCRIPT_RANGES:
        if low <= cp <= high:
            return name
    return "other"


def detect_script(text: str) -> str:
    """Majority Unicode block among letters and combining marks; `none` if there are none.

    Ties go to the block listed first in SCRIPT_NAMES.
    """
    counts: dict[str, int] = {}
    for ch in text or "":
        if _is_letter_or_mark(ch):
            name = _script_of(ch)
            counts[name] = counts.get(name, 0) + 1
    if not counts:
        return "none"
    return max(SCRIPT_NAMES, key=lambda name: (counts.get(name, 0), -SCRIPT_NAMES.index(name)))


def tokens(text: str) -> list[str]:
    """Lower-cased runs of letters or digits (combining marks stay inside a run), minus the stop list."""
    out: list[str] = []
    run: list[str] = []
    for ch in (text or "") + " ":
        if _is_token_char(ch):
            run.append(ch)
        elif run:
            word = "".join(run).lower()
            run = []
            if word not in STOP_WORDS:
                out.append(word)
    return out
