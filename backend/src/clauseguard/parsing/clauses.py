"""Heuristic clause segmenter.

Segments the text of a document (lines across all pages) into numbered clauses.

Recognised heading patterns (at LINE START, after stripping leading whitespace):
  - Numeric:   "1."   "1.1"   "4.2.3"
  - Keyword:   "Section 4"  "Clause 4.2"  "Article IV"
  - The heading text may follow on the same line, or appear on the next line
    starting with a capital letter.

NOT treated as clause starts:
  - Numbers embedded in sentences ("pay 2.5 percent")
  - Dates ("1.1.2026")
  - Page numbers (a lone digit at the end of a line or by itself)
  - Lettered sub-items "(a)" "(i)" — accumulated into parent clause body

Special cases:
  - Text before the first clause becomes a preamble (clause_id "0")
  - If fewer than 2 headings found: one "unsegmented" clause for the whole doc
  - Repeated page headers/footers (lines appearing on ≥70% of pages) are stripped
  - level is nesting depth: "1" → 1, "1.1" → 2, "1.1.1" → 3
  - parent_clause_id is the id of the enclosing higher-level clause

The function is pure: takes list[PageModel], returns list[ClauseModel].
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import NamedTuple

from clauseguard.schemas.parsed import ClauseModel, PageModel

# ---------------------------------------------------------------------------
# Heading detection patterns
# ---------------------------------------------------------------------------

# Numeric patterns: "1."  "1.1"  "4.2.3"  — must start the stripped line
# Followed optionally by a space then the heading text.
# A trailing date like "1.1.2026" is excluded by requiring no more than 2
# numeric segments AFTER the first dot when the pattern is purely numeric.
# We use a lookahead to reject 3+ numeric segments (dates have year).
_NUMERIC_RE = re.compile(
    r"""
    ^(?P<id>
        \d{1,3}             # section: 1..999
        (?:\.\d{1,3}){0,2}  # up to 2 sub-levels: .1 .2
    )
    \.                      # trailing dot is required for top-level "1."
                            # (sub-levels: "1.1" includes the dot in the id)
    (?=\s|$)                # must be followed by space or end-of-line
    """,
    re.VERBOSE,
)

# Like the numeric pattern but for sub-levels that already contain a dot:
# "1.1" "4.2.3" — no trailing dot required since the dot is part of the id
_SUBLEVEL_RE = re.compile(
    r"""
    ^(?P<id>
        \d{1,3}
        \.\d{1,3}
        (?:\.\d{1,3})?
    )
    (?=\s|$)
    """,
    re.VERBOSE,
)

# Keyword patterns: "Section 4", "Clause 4.2", "Article IV"
# (Exhibits and Schedules are handled separately by _SCHEDULE_RE)
_KEYWORD_RE = re.compile(
    r"""
    ^(?:Section|Clause|Article|Part)\s+
    (?P<id>[IVXLCDM]+|\d+(?:\.\d+)*)
    (?=\s|$|[.:]?)
    """,
    re.VERBOSE | re.IGNORECASE,
)

# SEC filing headers: "EX-10.3", "Exhibit 10.16", "EXHIBIT 10.1", "EX-4"
_SEC_FILING_RE = re.compile(
    r"^(?:\d+\s+)?(?:EX-\d+(?:\.\d+)?|EXHIBIT\s+\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)

# Schedule / Exhibit / Annex / Appendix headers:
# "Schedule A", "Exhibit B", "Schedule 1", "Annex I", "Appendix A"
_SCHEDULE_RE = re.compile(
    r"""
    ^(?P<type>Schedule|Exhibit|Annex|Appendix)\s+
    (?P<id>[A-Z]|\d+|[IVXLCDM]+)
    (?:\s*[-:—–.]\s*|\s+|$)
    (?P<title>.*)
    """,
    re.VERBOSE | re.IGNORECASE,
)

# Table of Contents lines with dot leaders: "24. ACKNOWLEDGMENTS..............70"
# Dot leaders, with or without the page number on the same line (PDF extraction often
# moves it to its own line): "Term ....... 4", "Term ..........", "Term . . . . ."
_TOC_LINE_RE = re.compile(r"(?:\.{3,}\s*\d+|\.{5,}|(?:\.\s){4,}\.?|\u2026{2,}\s*\d*)\s*$")

# Lettered sub-items: "(a)" "(i)" "(ii)" "(1)" at line start
_LETTER_ITEM_RE = re.compile(r"^\([a-z]{1,4}\)\s", re.IGNORECASE)

# A standalone integer (page number in footer): entire line is a small integer
_PAGE_NUMBER_RE = re.compile(r"^\d{1,4}$")

# Page number and suffix patterns matching compare normalizer
_PAGE_NUM_ONLY_RE = re.compile(
    r"^\s*(?:(?:page|pg\.?)\s*)?(?:-?\s*[0-9]+\s*-?|[ivxlcdm]+)(?:\s*(?:of|/|-)\s*[0-9]+)?\s*$",
    re.IGNORECASE,
)
_PAGE_SUFFIX_RE = re.compile(
    r"\s*(?:page|pg\.?)\s*-?\s*\d+\s*-?(?:\s*(?:of|/|-)\s*\d+)?\s*$",
    re.IGNORECASE,
)

# Signature block patterns
_SIGNATURE_START_RE = re.compile(
    r"^\s*(?:IN\s+WITNESS\s+WHEREOF|AS\s+WITNESS\s+WHEREOF|EXECUTED\s+(?:by|as)\s+an?\s+agreement)\b",
    re.IGNORECASE,
)

_HYPHEN_MAP = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
}
_WHITESPACE_RE = re.compile(r"\s+")

# Capitalized heading words (first letter uppercase, not all caps which may be body)
_CAP_RE = re.compile(r"^[A-Z]")


# ---------------------------------------------------------------------------
# Internal line data
# ---------------------------------------------------------------------------


class _Line(NamedTuple):
    page_no: int  # 1-based
    text: str  # stripped text
    char_start: int = 0
    char_end: int = 0
    is_band: bool = False


@dataclass
class _ClauseDraft:
    clause_id: str
    heading: str
    lines: list[str] = field(default_factory=list)
    page_start: int = 1
    page_end: int = 1
    level: int = 1
    parent_clause_id: str | None = None
    kind: str = "clause"
    char_start: int = 0
    char_end: int = 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


DUPLICATE_ID_SEP = "_"
_UNSUFFIXED_IDS = frozenset({"0", "U", "SIG"})


def raw_clause_number(clause_id: str) -> str:
    """The number as printed in the contract: "1_2" (second clause 1) gives "1"."""
    return clause_id.split(DUPLICATE_ID_SEP, 1)[0]


def _id_level(clause_id: str) -> int:
    """Return the nesting level of a clause id.

    "1" → 1, "1.1" → 2, "1.2.3" → 3.
    Roman numerals (from keyword patterns) → 1.
    """
    if not clause_id:
        return 1
    parts = clause_id.split(".")
    return len(parts)


def _parent_id(clause_id: str) -> str | None:
    """Return the parent clause id for a given clause id.

    "1.2" → "1", "1.2.3" → "1.2", "1" → None.
    """
    parts = clause_id.split(".")
    if len(parts) <= 1:
        return None
    return ".".join(parts[:-1])


def _roman_to_int(s: str) -> int:
    """Convert a Roman numeral string to int for ordering purposes."""
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    result = 0
    prev = 0
    for ch in reversed(s.upper()):
        v = vals.get(ch, 0)
        if v < prev:
            result -= v
        else:
            result += v
        prev = v
    return result


def _normalise_keyword_id(raw_id: str) -> str:
    """Convert keyword match id to a normalised clause_id string."""
    # Roman numeral → decimal integer for consistency
    if re.fullmatch(r"[IVXLCDM]+", raw_id, re.IGNORECASE):
        return str(_roman_to_int(raw_id))
    return raw_id


def _is_date_like(num_str: str) -> bool:
    """Return True if num_str looks like a date (e.g. '1.1.2026')."""
    parts = num_str.split(".")
    if len(parts) == 3:
        # Middle or last part looks like a year
        try:
            if int(parts[2]) > 1900 or int(parts[1]) > 31:
                return True
        except ValueError:
            pass
    return False


def _detect_heading(line: str) -> tuple[str, str, bool] | None:
    """Return (clause_id, remainder_heading, is_schedule) if line is a clause heading, else None.

    Remainder heading is the text after the clause number on the same line
    (may be empty if heading is on the next line).
    is_schedule indicates whether this heading introduces an exhibit, schedule, or appendix.
    """
    stripped = line.strip()
    if not stripped:
        return None

    # Skip SEC exhibit and filing headers like "EX-10.3", "Exhibit 10.16", "EX-4"
    if _SEC_FILING_RE.match(stripped):
        return None

    # Skip Table of Contents entries with dot leaders
    if _TOC_LINE_RE.search(stripped):
        return None

    # Skip lettered sub-items
    if _LETTER_ITEM_RE.match(stripped):
        return None

    # Skip standalone page numbers
    if _PAGE_NUMBER_RE.match(stripped):
        return None

    # --- Schedule / Exhibit / Annex / Appendix headers ---
    m_sch = _SCHEDULE_RE.match(stripped)
    if m_sch:
        title = m_sch.group("title").strip().lstrip("-:—–. ")
        if title:
            if not _CAP_RE.match(title):
                return None
            if title.endswith((";", "; and", "; or", ", and", ", or", ",")):
                return None
            if title.lower().startswith((
                "attached", "hereto", "herein", "hereunder", "hereof", "referenced", "set forth", "incorporated",
            )):
                return None
        stype = m_sch.group("type").title()
        sid = m_sch.group("id").upper()
        sch_id = f"{stype} {sid}"
        return sch_id, title, True

    # --- Numeric with trailing dot: "1." "1.1." "4.2." ---
    m = _NUMERIC_RE.match(stripped)
    if m:
        num_id = m.group("id")
        if _is_date_like(num_id):
            return None
        remainder = stripped[m.end():].strip()
        # If remainder is an SEC filing header like "Exhibit 10.17", ignore
        if _SEC_FILING_RE.match(remainder):
            return None
        # If remainder is a multi-item Table of Contents line (e.g. "Interpretation 3 2. Commencement 4"), ignore
        # If remainder is a list item ending with a semicolon/conjunction or party definition, ignore
        if remainder.endswith((";", "; and", "; or", ", and", ", or")):
            return None
        if re.search(r'\(\s*(?:the\s+)?["\u201c\u2018][^"\u201d\u2019]+["\u201d\u2019]\s*\)\s*$', remainder):
            return None
        return num_id, remainder, False

    # --- Sub-level without trailing dot: "1.1" "4.2.3" ---
    m2 = _SUBLEVEL_RE.match(stripped)
    if m2:
        num_id = m2.group("id")
        if _is_date_like(num_id):
            return None
        remainder = stripped[m2.end():].strip()
        # Require that remainder starts with capital or is empty
        # (to avoid matching decimal numbers inside sentences)
        if remainder and not _CAP_RE.match(remainder):
            return None
        return num_id, remainder, False

    # --- Keyword: "Section 4", "Clause 1.2" ---
    m3 = _KEYWORD_RE.match(stripped)
    if m3:
        raw_id = m3.group("id")
        clause_id = _normalise_keyword_id(raw_id)
        remainder = stripped[m3.end():].strip()
        if remainder:
            if remainder.startswith((",", ";", ")", "]")):
                return None
            clean_rem = remainder.lstrip("-:—–. ")
            if clean_rem and not _CAP_RE.match(clean_rem):
                return None
        return clause_id, remainder.lstrip(".:-—– "), False

    return None


_RUN_IN_RE = re.compile(r"^(?P<title>[^.:;]{1,60}?)\s*[.:]\s+(?P<body>[A-Z0-9\"'(\u201c\u2018].*)$", re.DOTALL)
_TITLE_MINOR_WORDS = {"a", "an", "and", "as", "by", "for", "in", "of", "on", "or", "the", "to", "with", "&"}


def _split_run_in_heading(remainder: str) -> tuple[str, str]:
    """Split "Term. The term is two years." into ("Term", "The term is two years.").

    Only splits when the text before the first full stop or colon reads as a
    short title (at most 8 words, each capitalised or a minor word). A remainder
    that is a sentence ("Client engages Developer to perform the Project.") is
    clause body with no heading: returns ("", remainder). Otherwise returns
    (remainder, "") unchanged.
    """
    fallback = ("", remainder) if _is_sentence(remainder) else (remainder, "")
    m = _RUN_IN_RE.match(remainder)
    if not m:
        return fallback
    title = m.group("title").strip()
    words = title.split()
    if not words or len(words) > 8 or not words[0][:1].isupper():
        return fallback
    if not all(w[:1].isupper() or w.lower() in _TITLE_MINOR_WORDS for w in words):
        return fallback
    return title, m.group("body").strip()


def _is_sentence(text: str) -> bool:
    """Prose rather than a title: 6+ words with a lowercase non-minor word, ending like a sentence."""
    words = text.split()
    if len(words) < 6 or (not text.rstrip().endswith((".", ";", ":")) and len(words) < 12):
        return False
    return any(w[:1].islower() and w.lower() not in _TITLE_MINOR_WORDS for w in words[1:])


# ---------------------------------------------------------------------------
# Header/footer stripping
# ---------------------------------------------------------------------------


def _find_repeating_normalized_lines(all_lines: list[_Line]) -> set[str]:
    """Identify line bodies in top/bottom bands that repeat on 2 or more distinct pages.

    Generic rule: any normalized line that appears in the top or bottom band of a page
    on 2 or more distinct pages is classified as a repeated header/footer and stripped.
    Lines outside top/bottom bands (middle of page body) and clause headings are preserved.
    """
    lines_by_page: dict[str, set[int]] = {}
    for ln in all_lines:
        if not ln.is_band:
            continue
        if _detect_heading(ln.text) is not None:
            continue
        t = unicodedata.normalize("NFKC", ln.text)
        for uni_h, ascii_h in _HYPHEN_MAP.items():
            t = t.replace(uni_h, ascii_h)
        cleaned = _PAGE_SUFFIX_RE.sub("", t).strip()
        norm = _WHITESPACE_RE.sub(" ", cleaned).strip().lower()
        if len(norm) >= 8:
            lines_by_page.setdefault(norm, set()).add(ln.page_no)

    return {norm for norm, pages in lines_by_page.items() if len(pages) >= 2}


def _collect_repeated_lines_v2_1(all_lines: list[_Line], n_pages: int, threshold: float = 0.7) -> set[str]:
    """v2.1.0 threshold-based header/footer collection."""
    if n_pages < 3:
        return set()

    from collections import Counter, defaultdict

    page_line_sets: dict[int, set[str]] = defaultdict(set)
    for ln in all_lines:
        t = ln.text.strip()
        if t:
            page_line_sets[ln.page_no].add(t)

    counts: Counter[str] = Counter()
    for lines_set in page_line_sets.values():
        for t in lines_set:
            counts[t] += 1

    min_pages = max(2, int(threshold * n_pages))
    return {t for t, c in counts.items() if c >= min_pages}


def _collect_repeated_lines(all_lines: list[_Line], n_pages: int, threshold: float = 0.7) -> set[str]:
    """Deprecated compatibility wrapper: delegates to _find_repeating_normalized_lines."""
    return _find_repeating_normalized_lines(all_lines)


def _split_embedded_headings(text: str) -> list[str]:
    """Split lines that have embedded Article or Section headings within body text.

    Handles contracts where headings are not on their own line:
    1. Sentences ending with period/parenthesis followed by an Article or Section heading:
       "...end of term. ARTICLE V TERMINATION..." -> "...end of term.\\nARTICLE V TERMINATION..."
    2. Article headings immediately followed by a nested section on the same line:
       "ARTICLE VI REGISTRATION RIGHTS Section 6.1 Demand Registration" ->
       "ARTICLE VI REGISTRATION RIGHTS\\nSection 6.1 Demand Registration"
       "ARTICLE 3 - RELATIONSHIP OF PARTIES 3.1 The Company" ->
       "ARTICLE 3 - RELATIONSHIP OF PARTIES\\n3.1 The Company"
    3. Inline Section definitions:
       "...shall survive. Section 8.12 Severability..." ->
       "...shall survive.\\nSection 8.12 Severability..."
    """
    if not text.strip():
        return [text]

    # Break after period/paren/quote before ARTICLE or Section heading
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=(?:ARTICLE\s+[IVXLCDM\d]+|Section\s+\d+(?:\.\d+)*)\b)',
        r"\1\n",
        text,
        flags=re.IGNORECASE,
    )
    # Break between ARTICLE ... and nested Section / dotted number
    t = re.sub(
        r"(\bARTICLE\s+[IVXLCDM\d]+[^\n.;]{0,60}?)\s+(?=(?:Section\s+\d+|\d+\.\d+\s+[A-Z]))",
        r"\1\n",
        t,
        flags=re.IGNORECASE,
    )
    # Break before inline Section N.N
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=Section\s+\d+(?:\.\d+)*\b)',
        r"\1\n",
        t,
        flags=re.IGNORECASE,
    )
    # Break after period/paren/quote before standalone numbered section heading (e.g. "...herein. 7. Termination")
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=\d{1,3}\.\s+[A-Z])',
        r"\1\n",
        t,
    )
    # Break after period/paren/quote before dotted subsection heading separated by 4+ spaces (e.g. Intricon "...herein.     12.8 This Agreement...")
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s{4,}(?=\d{1,3}\.\d{1,3}\s+[A-Z])',
        r"\1\n",
        t,
    )
    # Break before IN WITNESS WHEREOF / AS WITNESS WHEREOF / EXECUTED as an agreement
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=(?:IN\s+WITNESS\s+WHEREOF|AS\s+WITNESS\s+WHEREOF|EXECUTED\s+(?:by|as)\s+an?\s+agreement)\b)',
        r"\1\n",
        t,
        flags=re.IGNORECASE,
    )
    # Break before By: /s/ or /s/ signature indicator
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=(?:By:\s*/s/|/s/)\b)',
        r"\1\n",
        t,
    )
    return [ln for ln in t.split("\n") if ln.strip()]


def _drop_toc_entries(drafts: list[_ClauseDraft], preamble_lines: list[str]) -> list[_ClauseDraft]:
    """Drop table-of-contents entries: empty clauses whose id reappears later with a body.

    Entries before the first real clause are kept as preamble text. A parent
    heading followed by its own sub-clauses is not affected: its id does not
    reappear.
    """
    with_body: dict[str, int] = {}
    for idx, d in enumerate(drafts):
        if any(ln.strip() for ln in d.lines):
            with_body[d.clause_id] = idx
    kept: list[_ClauseDraft] = []
    for idx, d in enumerate(drafts):
        is_toc = not any(ln.strip() for ln in d.lines) and with_body.get(d.clause_id, -1) > idx
        if not is_toc:
            kept.append(d)
        elif not kept:
            preamble_lines.append(f"{d.clause_id} {d.heading}".strip())
    return kept


# ---------------------------------------------------------------------------
# Main segmentation function
# ---------------------------------------------------------------------------


def segment_clauses(
    pages: list[PageModel],
    metadata: dict[str, str] | None = None,
    legacy_mode: bool = False,
) -> list[ClauseModel]:
    """Segment a list of pages into clauses with start/end character offsets.

    Returns list of ClauseModel sorted by order_idx.
    """
    if not pages:
        return [
            ClauseModel(
                order_idx=0,
                clause_id="U",
                heading="",
                text="",
                level=1,
                parent_clause_id=None,
                page_start=1,
                page_end=1,
                kind="unsegmented",
                char_start=0,
                char_end=0,
            )
        ]

    n_pages = len(pages)
    doc_text = "".join(p.text for p in pages)
    total_len = len(doc_text)

    # Collect all lines with page number and character offsets
    all_lines: list[_Line] = []
    page_base_offset = 0

    for page in pages:
        p_text = page.text
        line_cursor = page_base_offset
        raw_lines = p_text.splitlines(keepends=True)

        # Top/bottom band calculation for this page.
        # Note on vertical coordinates:
        # Physical line-level bounding boxes (y-coordinates) are not stored at line granularity
        # on PageModel (PageModel stores normalized full-page text, and synthetic, CUAD, and test
        # PageModels have empty spans).
        # Alternative: We use the line's sequential position in reading order within the page.
        # Non-empty lines within the top k lines (first ~12-15%) are in the top band;
        # non-empty lines within the bottom k lines (last ~12-15%) are in the bottom band.
        non_empty_indices = [idx for idx, r in enumerate(raw_lines) if r.strip()]
        m_lines = len(non_empty_indices)
        if m_lines <= 2:
            band_k = 1
        else:
            band_k = max(1, min(3, int(m_lines * 0.12) + 1))

        band_raw_indices: set[int] = set()
        if m_lines > 0:
            for pos in range(min(band_k, m_lines)):
                band_raw_indices.add(non_empty_indices[pos])
            for pos in range(max(0, m_lines - band_k), m_lines):
                band_raw_indices.add(non_empty_indices[pos])

        for raw_line_idx, raw_line in enumerate(raw_lines):
            raw_start = line_cursor
            raw_end = raw_start + len(raw_line)
            line_cursor = raw_end
            in_band = raw_line_idx in band_raw_indices

            sub_lines = _split_embedded_headings(raw_line)
            if len(sub_lines) <= 1:
                all_lines.append(
                    _Line(
                        page_no=page.page_no,
                        text=raw_line.rstrip("\r\n"),
                        char_start=raw_start,
                        char_end=raw_end,
                        is_band=in_band,
                    )
                )
            else:
                sub_cursor = 0
                for sub in sub_lines:
                    pos = raw_line.find(sub, sub_cursor)
                    if pos != -1:
                        s_start = raw_start + pos
                        s_end = s_start + len(sub)
                        sub_cursor = pos + len(sub)
                    else:
                        s_start = raw_start
                        s_end = raw_end
                    all_lines.append(
                        _Line(
                            page_no=page.page_no,
                            text=sub,
                            char_start=s_start,
                            char_end=s_end,
                            is_band=in_band,
                        )
                    )
        page_base_offset += len(p_text)

    if legacy_mode:
        repeated = _collect_repeated_lines_v2_1(all_lines, n_pages)
        filtered_lines = [ln for ln in all_lines if ln.text.strip() not in repeated]
    else:
        # Filter out bare page-number lines and lines repeating across 2+ pages in top/bottom bands
        repeating_norms = _find_repeating_normalized_lines(all_lines)
        filtered_lines = []
        stripped_count = 0
        for ln in all_lines:
            stripped_raw = ln.text.strip()
            if not stripped_raw:
                filtered_lines.append(ln)
                continue

            # 1. Bare page number lines (e.g. "1", "Page 2", "- 14 -", "3 of 10")
            if _PAGE_NUM_ONLY_RE.match(stripped_raw):
                stripped_count += 1
                continue

            # Do not strip detected clause headings
            if _detect_heading(stripped_raw) is not None:
                filtered_lines.append(ln)
                continue

            # 2. Repeated header/footer lines: restricted to top or bottom band of the page
            if ln.is_band:
                t = unicodedata.normalize("NFKC", ln.text)
                for uni_h, ascii_h in _HYPHEN_MAP.items():
                    t = t.replace(uni_h, ascii_h)
                cleaned = _PAGE_SUFFIX_RE.sub("", t).strip()
                norm = _WHITESPACE_RE.sub(" ", cleaned).strip().lower()
                if norm in repeating_norms:
                    stripped_count += 1
                    continue

            filtered_lines.append(ln)

        if metadata is not None:
            metadata["stripped_lines_count"] = str(stripped_count)

    # ---------------------------------------------------------------------------
    # Pass 1: detect clause boundaries
    # ---------------------------------------------------------------------------
    drafts: list[_ClauseDraft] = []
    preamble_lines: list[str] = []
    in_preamble = True
    current: _ClauseDraft | None = None
    # pending_heading: (effective_id, partial_heading, parent_id, level, char_start)
    pending_heading: tuple[str, str, str | None, int, int] | None = None
    current_schedule: str | None = None

    for i, ln in enumerate(filtered_lines):
        text = ln.text
        stripped = text.strip()

        # Preserve pending heading across blank lines
        if not stripped:
            if pending_heading is None and current is not None:
                current.lines.append("")
            continue

        # Check if this line is an operative transition / recitals marker
        # e.g. "NOW, THEREFORE, the parties agree:", "IT IS HEREBY AGREED"
        # Only active near the start of the document (page 1 or 2, line < 80)
        # to clear preamble lists (e.g. numbered parties/recitals) without wiping body clauses.
        if (
            ln.page_no <= 2
            and i < 80
            and re.match(r"^\s*(?:NOW,?\s+THEREFORE|IT\s+IS\s+(?:HEREBY\s+)?AGREED)\b", stripped, re.IGNORECASE)
        ):
            if drafts or current is not None:
                if current is not None:
                    drafts.append(current)
                    current = None
                for d in drafts:
                    preamble_lines.append(f"{d.clause_id}. {d.heading}")
                    preamble_lines.extend(d.lines)
                drafts.clear()
            preamble_lines.append(text)
            in_preamble = True
            pending_heading = None
            continue

        # Check for signature block start ("IN WITNESS WHEREOF" onward, or blocks of "/s/" and "By:" lines)
        if not legacy_mode:
            is_sig_formula = bool(_SIGNATURE_START_RE.search(stripped))
            is_sig_line = bool(
                "/s/" in stripped
                or stripped.startswith("By:")
                or stripped.startswith("Signed:")
                or stripped.startswith("Witness ")
            ) and (
                "/s/" in stripped
                or (i + 1 < len(filtered_lines) and "/s/" in filtered_lines[i + 1].text)
                or (i > 0 and "/s/" in filtered_lines[i - 1].text)
            )

            if (is_sig_formula or is_sig_line) and (current is not None or drafts) and not in_preamble:
                # If we're not already inside a signature segment, start a new one
                if current is None or current.kind != "signatures":
                    if pending_heading is not None:
                        pid, _, _, _, _ = pending_heading
                        if current is not None:
                            current.lines.append(f"{pid}.")
                        pending_heading = None

                    if current is not None:
                        drafts.append(current)
                        current = None

                    current = _ClauseDraft(
                        clause_id="SIG",
                        heading="Signatures",
                        page_start=ln.page_no,
                        page_end=ln.page_no,
                        level=1,
                        parent_clause_id=None,
                        kind="signatures",
                        char_start=ln.char_start,
                        char_end=total_len,
                    )
                current.lines.append(text)
                current.page_end = ln.page_no
                continue

            # If currently inside a signature block, check if a new schedule / exhibit or numbered heading starts
            if current is not None and current.kind == "signatures":
                result = _detect_heading(text)
                if result is not None:
                    # A new heading (e.g. Exhibit A or new Section) starts after signatures
                    drafts.append(current)
                    current = None
                    # Fall through to heading handling below
                else:
                    # Normal continuation of signature block
                    current.lines.append(text)
                    current.page_end = ln.page_no
                    continue

        # Check if this line is a clause heading
        result = _detect_heading(text)

        if result is None:
            # Not a heading line.
            if pending_heading is not None:
                # We had a number-only line before; this line might be the heading
                pid, _, pparent, plevel, p_char_start = pending_heading
                # Accept as heading if starts with capital or is substantial
                if stripped and (_CAP_RE.match(stripped) or len(stripped) > 3):
                    heading_text, run_in_body = _split_run_in_heading(stripped)
                    pending_heading = None
                    # Start new clause
                    if current is not None:
                        drafts.append(current)
                    current = _ClauseDraft(
                        clause_id=pid,
                        heading=heading_text,
                        page_start=ln.page_no,
                        page_end=ln.page_no,
                        level=plevel,
                        parent_clause_id=pparent,
                        kind="clause",
                        char_start=p_char_start,
                        char_end=total_len,
                    )
                    if run_in_body:
                        current.lines.append(run_in_body)
                    in_preamble = False
                    continue
                else:
                    # Discard the pending heading (was probably a number in text)
                    if current is not None:
                        current.lines.append(filtered_lines[i - 1].text)
                    elif in_preamble:
                        preamble_lines.append(filtered_lines[i - 1].text)
                    pending_heading = None

            # Normal body line
            if current is not None:
                current.lines.append(text)
                current.page_end = ln.page_no
            elif in_preamble:
                preamble_lines.append(text)
        else:
            # It IS a heading line.
            clause_id, remainder, is_schedule = result

            seen_ids = {d.clause_id for d in drafts} | ({current.clause_id} if current else set())
            if is_schedule:
                current_schedule = clause_id
                effective_id = clause_id
                parent_id = None
                level = 1
            elif current_schedule is not None and clause_id in seen_ids:
                effective_id = f"{current_schedule}.{clause_id}"
                parent_id = current_schedule
                level = _id_level(clause_id) + 1
            else:
                effective_id = clause_id
                parent_id = _parent_id(clause_id)
                level = _id_level(clause_id)

            if pending_heading is not None:
                # Discard previous pending (was a false positive)
                prev_ln = filtered_lines[i - 1] if i > 0 else ln
                if current is not None:
                    current.lines.append(prev_ln.text)
                elif in_preamble:
                    preamble_lines.append(prev_ln.text)
                pending_heading = None

            if remainder or is_schedule:
                # Heading is on the same line (or schedule starts): start clause immediately
                if current is not None:
                    drafts.append(current)
                run_in_body = ""
                if not is_schedule:
                    remainder, run_in_body = _split_run_in_heading(remainder)
                current = _ClauseDraft(
                    clause_id=effective_id,
                    heading=remainder,
                    page_start=ln.page_no,
                    page_end=ln.page_no,
                    level=level,
                    parent_clause_id=parent_id,
                    kind="clause",
                    char_start=ln.char_start,
                    char_end=total_len,
                )
                if run_in_body:
                    current.lines.append(run_in_body)
                in_preamble = False
            else:
                # Number-only line; defer until we see the heading on the next line
                pending_heading = (effective_id, "", parent_id, level, ln.char_start)

    # Flush pending
    if pending_heading is not None:
        pid, _, _, _, _p_start = pending_heading
        if current is not None:
            current.lines.append(f"{pid}.")
        elif in_preamble:
            preamble_lines.append(f"{pid}.")
    if current is not None:
        drafts.append(current)

    drafts = _drop_toc_entries(drafts, preamble_lines)

    # ---------------------------------------------------------------------------
    # Check: if fewer than 2 clause headings, return unsegmented
    # ---------------------------------------------------------------------------
    if len(drafts) < 2:
        full_text = "\n".join(ln.text for ln in filtered_lines).strip()
        return [
            ClauseModel(
                order_idx=0,
                clause_id="U",
                heading="",
                text=full_text,
                level=1,
                parent_clause_id=None,
                page_start=pages[0].page_no,
                page_end=pages[-1].page_no,
                kind="unsegmented",
                char_start=0,
                char_end=total_len,
            )
        ]

    # ---------------------------------------------------------------------------
    # Build final ClauseModel list with contiguous, exact character offsets
    # ---------------------------------------------------------------------------
    result: list[ClauseModel] = []
    order = 0

    first_clause_start = drafts[0].char_start if drafts else total_len
    preamble_text = "\n".join(preamble_lines).strip()
    if preamble_text or first_clause_start > 0:
        result.append(
            ClauseModel(
                order_idx=order,
                clause_id="0",
                heading="Preamble",
                text=preamble_text,
                level=1,
                parent_clause_id=None,
                page_start=pages[0].page_no,
                page_end=drafts[0].page_start if drafts else pages[0].page_no,
                kind="preamble",
                char_start=0,
                char_end=first_clause_start,
            )
        )
        order += 1

    # A number that repeats outside a schedule (e.g. restarted numbering) gets a
    # suffix, "1" then "1_2", so every clause_id is unique and Ask citations are
    # unambiguous. Children follow their latest parent. raw_clause_number() undoes it.
    seen: dict[str, int] = {}
    latest: dict[str, str] = {}
    for i, draft in enumerate(drafts):
        body = "\n".join(draft.lines).strip()
        clause_id = draft.clause_id
        if clause_id not in _UNSUFFIXED_IDS:
            seen[clause_id] = seen.get(clause_id, 0) + 1
            if seen[clause_id] > 1:
                clause_id = f"{clause_id}{DUPLICATE_ID_SEP}{seen[clause_id]}"
            latest[draft.clause_id] = clause_id
        parent = draft.parent_clause_id
        parent = latest.get(parent, parent) if parent else None
        # Set char_end to next clause's char_start, or end of document
        c_end = drafts[i + 1].char_start if i + 1 < len(drafts) else total_len
        result.append(
            ClauseModel(
                order_idx=order,
                clause_id=clause_id,
                heading=draft.heading,
                text=body,
                level=draft.level,
                parent_clause_id=parent,
                page_start=draft.page_start,
                page_end=draft.page_end,
                kind=draft.kind,
                char_start=draft.char_start,
                char_end=c_end,
            )
        )
        order += 1

    return result
