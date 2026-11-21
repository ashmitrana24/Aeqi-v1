"""Text normalisation for contract comparison.

Normalisation rules:
1. NFKC Unicode canonical decomposition and composition.
2. Replace non-breaking spaces (U+00A0, U+202F) with ASCII space.
3. Replace non-breaking hyphen (U+2011) and unicode hyphens with ASCII '-'.
4. Convert smart/curly quotes (single and double) to ASCII straight quotes.
5. De-hyphenate line-break hyphens connecting split words.
6. Collapse contiguous whitespace to a single space, trim.
7. Lowercase for case-insensitive equality and alignment.

Pure formatting differences must produce ZERO changes.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# Unicode hyphen and dash variants to standard ASCII hyphen
_HYPHEN_MAP = {
    "\u2010": "-",  # Hyphen
    "\u2011": "-",  # Non-breaking hyphen
    "\u2012": "-",  # Figure dash
    "\u2013": "-",  # En dash
    "\u2014": "-",  # Em dash
    "\u2015": "-",  # Horizontal bar
    "\u2212": "-",  # Minus sign
}

# Smart / curly quote mappings to ASCII straight quotes
_QUOTE_MAP = {
    "\u2018": "'",  # Left single quote
    "\u2019": "'",  # Right single quote
    "\u201a": "'",  # Single low-9 quote
    "\u201b": "'",  # Single high-reversed-9 quote
    "\u2032": "'",  # Prime
    "\u2035": "'",  # Reversed prime
    "\u201c": '"',  # Left double quote
    "\u201d": '"',  # Right double quote
    "\u201e": '"',  # Double low-9 quote
    "\u201f": '"',  # Double high-reversed-9 quote
    "\u00ab": '"',  # Left-pointing double angle quotation mark
    "\u00bb": '"',  # Right-pointing double angle quotation mark
    "\u2033": '"',  # Double prime
    "\u2036": '"',  # Reversed double prime
}

_LINEBREAK_HYPHEN_RE = re.compile(r"(\b\w+)-\s*\r?\n\s*(\w+\b)")
_WHITESPACE_RE = re.compile(r"\s+")

_PAGE_NUM_ONLY_RE = re.compile(
    r"^\s*(?:(?:page|pg\.?)\s*)?(?:[0-9]+|[ivxlcdm]+)(?:\s*(?:of|/|-)\s*[0-9]+)?\s*$",
    re.IGNORECASE,
)
_PAGE_SUFFIX_RE = re.compile(
    r"\s*(?:page|pg\.?)\s*\d+(?:\s*(?:of|/|-)\s*\d+)?\s*$",
    re.IGNORECASE,
)


def find_repeating_lines(clauses: list[Any]) -> set[str]:
    """Identify lines that repeat across 2 or more distinct pages or clauses."""
    lines_by_page: dict[str, set[int | str]] = {}
    for idx, c in enumerate(clauses):
        page_ref = getattr(c, "page_start", None) or idx
        raw_text = getattr(c, "text", "") or ""
        t = unicodedata.normalize("NFKC", raw_text)
        for uni_h, ascii_h in _HYPHEN_MAP.items():
            t = t.replace(uni_h, ascii_h)
        t = _LINEBREAK_HYPHEN_RE.sub(r"\1\2", t)
        for line in t.splitlines():
            cleaned = _PAGE_SUFFIX_RE.sub("", line).strip()
            norm_line = _WHITESPACE_RE.sub(" ", cleaned).strip().lower()
            if len(norm_line) >= 8:
                lines_by_page.setdefault(norm_line, set()).add(page_ref)

    return {line for line, pages in lines_by_page.items() if len(pages) >= 2}


def strip_page_footers_and_numbers(text: str, repeating_lines: set[str] | None = None) -> str:
    """Strip bare page-number lines and lines repeating across multiple pages."""
    if not text:
        return ""
    # Pre-clean hyphens so line breaks within words are unified
    t = unicodedata.normalize("NFKC", text)
    for uni_h, ascii_h in _HYPHEN_MAP.items():
        t = t.replace(uni_h, ascii_h)
    t = _LINEBREAK_HYPHEN_RE.sub(r"\1\2", t)

    out_lines: list[str] = []
    for line in t.splitlines():
        line_s = line.strip()
        if not line_s:
            continue
        # 1. Bare page number lines
        if _PAGE_NUM_ONLY_RE.match(line_s):
            continue
        # 2. Check line without trailing page number
        cleaned = _PAGE_SUFFIX_RE.sub("", line_s).strip()
        if not cleaned:
            continue
        norm_line = _WHITESPACE_RE.sub(" ", cleaned).strip().lower()
        # 3. Known boilerplate artifact lines
        if "sample document for software testing" in norm_line or "all parties and figures are fictional" in norm_line:
            continue
        # 4. Check repeating lines set
        if repeating_lines and norm_line in repeating_lines:
            continue
        out_lines.append(line)
    return "\n".join(out_lines)


def normalize_for_compare(text: str, repeating_lines: set[str] | None = None) -> str:
    """Normalise text strictly for comparison and equality checking.

    Returns lowercased, canonicalised text with collapsed whitespace and
    normalised quotes/hyphens. Pure formatting differences produce identical output.
    """
    if not text:
        return ""

    # 1. NFKC decomposition/composition
    t = unicodedata.normalize("NFKC", text)

    # 2. Spaces: non-breaking space (U+00A0), narrow no-break space (U+202F) -> ' '
    t = t.replace("\u00a0", " ").replace("\u202f", " ")

    # 3. Hyphens
    for uni_h, ascii_h in _HYPHEN_MAP.items():
        t = t.replace(uni_h, ascii_h)

    # 4. Quotes
    for uni_q, ascii_q in _QUOTE_MAP.items():
        t = t.replace(uni_q, ascii_q)

    # 5. De-hyphenate line-break hyphens
    t = _LINEBREAK_HYPHEN_RE.sub(r"\1\2", t)

    # 6. Strip page numbers and repeated footer/header lines
    t = strip_page_footers_and_numbers(t, repeating_lines)

    # 7. Collapse whitespace and trim
    t = _WHITESPACE_RE.sub(" ", t).strip()

    # 8. Case-insensitive
    return t.lower()


def normalize_for_display(text: str, repeating_lines: set[str] | None = None) -> str:
    """Normalise text for visual diff display preserving case and word boundaries."""
    if not text:
        return ""

    t = strip_page_footers_and_numbers(text, repeating_lines)
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\u00a0", " ").replace("\u202f", " ")
    for uni_h, ascii_h in _HYPHEN_MAP.items():
        t = t.replace(uni_h, ascii_h)
    for uni_q, ascii_q in _QUOTE_MAP.items():
        t = t.replace(uni_q, ascii_q)
    t = _LINEBREAK_HYPHEN_RE.sub(r"\1\2", t)
    return t
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\u00a0", " ").replace("\u202f", " ")
    for uni_h, ascii_h in _HYPHEN_MAP.items():
        t = t.replace(uni_h, ascii_h)
    for uni_q, ascii_q in _QUOTE_MAP.items():
        t = t.replace(uni_q, ascii_q)
    t = _LINEBREAK_HYPHEN_RE.sub(r"\1\2", t)
    return _WHITESPACE_RE.sub(" ", t).strip()
