"""Material change classification and extraction for contract diffs.

Recognises material change kinds:
- amount: currency figures and words ("Rs. 18,50,000", "Rupees Eighteen Lakh")
- percentage: percentages in digits or words ("12%", "18 per cent")
- duration_or_number: spelled and digit numbers, time periods ("thirty (30) days", "12 months")
- date: calendar dates ("10th June, 2025", "30th July, 2025")
- party_or_defined_term: party names and roles ("Either Party" -> "The Client", company names)
- place_or_name: cities, arbitration seats, venues ("Singapore" -> "Mumbai")
- definition_changed: defined-term meaning changes in definitions clauses
- scope_or_jurisdiction: dispute resolution scope, interim relief, arbitral award
- modal_or_negation: modal verbs and negations (may, shall, must, will, not, neither)
- qualifier_removed_or_added: modifiers ("paid or payable" -> "paid", non-compete covenants)
- clause_added: new clause in version B
- clause_removed: deleted clause from version A
- legal_reference: statutory and clause citations ("Act, 1996" -> "Act, 1940", "Clause 19.4")

Non-material changes (formatting or generic wording) are classified as 'other'.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Any

# Number word definitions for spelled amount and duration parsing
_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}

_SCALE_WORDS = {
    "hundred": 100,
    "thousand": 1_000,
    "lakh": 100_000,
    "lakhs": 100_000,
    "crore": 10_000_000,
    "crores": 10_000_000,
    "million": 1_000_000,
    "billion": 1_000_000_000,
}


def parse_spelled_amount(s: str) -> int | None:
    """Parse spelled Indian or Western numerical amounts into an integer value."""
    if not s:
        return None

    # Replace hyphens and punctuation with spaces so 'Twenty-Five' -> 'twenty five'
    cleaned = re.sub(r"[(),.;:\-\'\"]", " ", s)
    tokens = [
        t.lower()
        for t in cleaned.split()
        if t.lower() not in ("rupees", "rupee", "rs", "inr", "only", "and", "the", "of", "a", "an")
    ]
    if not tokens:
        return None

    # For spelled amounts, require a currency indicator or scale (lakh, crore, thousand, million)
    has_scale = any(t in _SCALE_WORDS for t in tokens)
    has_currency = bool(re.search(r"\b(?:rupees?|rs\.?|inr|\$|usd|eur|gbp)\b", s, re.IGNORECASE))
    if not (has_scale or has_currency):
        return None

    # Reject if duration words like days or weeks appear
    if re.search(r"\b(?:days?|weeks?|hours?)\b", s, re.IGNORECASE):
        return None
    if re.search(r"\b(?:months?|years?)\b", s, re.IGNORECASE) and not (has_scale or has_currency):
        return None

    total = 0
    current = 0
    matched = False
    for t in tokens:
        if t in _NUMBER_WORDS:
            current += _NUMBER_WORDS[t]
            matched = True
        elif t.isdigit():
            current += int(t)
            matched = True
        elif t in _SCALE_WORDS:
            scale = _SCALE_WORDS[t]
            matched = True
            if current == 0:
                current = 1
            if scale >= 100_000:
                total += current * scale
                current = 0
            elif scale == 100:
                current *= 100
            else:
                total += current * scale
                current = 0
    total += current
    return total if (matched and total > 0 and (has_scale or has_currency)) else None


# Regular expression patterns for material classifications
_AMOUNT_RE = re.compile(
    r"(?:Rs\.?|\$|€|£|₹|INR|USD|EUR|GBP)\s*[0-9]+(?:[,.][0-9]+)*|"
    r"\b(?:Rupees?|Dollars?|Euros?|Pounds?)\s+[A-Za-z\s-]+(?:Only)?|"
    r"\b(?:Lakh|Crore|Million|Billion)\b",
    re.IGNORECASE,
)

_SPELLED_AMOUNT_CANDIDATE_RE = re.compile(
    r"\b(?:Rupees?|Rs\.?|INR)?\s*(?:(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|lakh|crore|million)\s+)+(?:Only)?\b",
    re.IGNORECASE,
)

_PCT_RE = re.compile(
    r"(?:[0-9]+(?:\.[0-9]+)?|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\b)\s*(?:%|per\s*cent|percent)",
    re.IGNORECASE,
)

_DATE_PATTERNS = [
    # 30th July, 2025 or 10 June 2025
    re.compile(
        r"\b[0-9]{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)),?(?:\s+[0-9]{4})?\b",
        re.IGNORECASE,
    ),
    # July 30, 2025
    re.compile(
        r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember))\s+[0-9]{1,2}(?:st|nd|rd|th)?,?(?:\s+[0-9]{4})?\b",
        re.IGNORECASE,
    ),
    # 2025-07-30 or 30/07/2025
    re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b"),
    re.compile(r"\b[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}\b"),
]

# Legal reference ONLY when touching Act, Section, Article, or statute year
_LEGAL_RE = re.compile(
    r"\b(?:Act,?\s+[0-9]{4}|Companies Act|Arbitration and Conciliation Act|Information Technology Act|"
    r"Limited Liability Partnership Act|Digital Personal Data Protection Act|Contract Act|Stamp Act|Copyright Act|"
    r"Section\s+[0-9]+(?:\.[0-9]+)*|Clause\s+[0-9]+(?:\.[0-9]+)*|Article\s+[0-9]+)\b|"
    r"(?<=\bAct\s)[0-9]{4}\b|(?<=\bAct,\s)[0-9]{4}\b",
    re.IGNORECASE,
)

_SCOPE_JURISDICTION_RE = re.compile(
    r"\b(?:interim\s+relief|arbitral\s+award|exclusive\s+jurisdiction|enforcement\s+of\s+(?:any\s+)?arbitral\s+award|"
    r"jurisdiction\s+(?:over|for)|courts\s+at|courts\s+of)\b",
    re.IGNORECASE,
)

_PLACES_RE = re.compile(
    r"\b(?:Mumbai|Singapore|Delhi|New Delhi|Bengaluru|Bangalore|London|New York|Paris|Dubai|Hong Kong|"
    r"Maharashtra|Karnataka|England|United Kingdom|India|United States|Delaware|California)\b",
    re.IGNORECASE,
)

_PARTY_TERMS = re.compile(
    r"\b(?:Either\s+Party|The\s+Client|Client|Service\s+Provider|Neither\s+Party|Each\s+Party|Both\s+Parties|"
    r"Customer|Vendor|Supplier|Licensor|Licensee|Disclosing\s+Party|Receiving\s+Party|"
    r"Vertex\s+Ledger[s]?\s+Technologies\s+Private\s+Limited|Kalpavriksha\s+Digital\s+Solutions\s+LLP)\b|"
    r"(?<!third\s)(?<!all\s)\b(?:Party|Parties)\b",
    re.IGNORECASE,
)

_MODAL_NEGATION_RE = re.compile(
    r"\b(?:may|shall|must|will|cannot|may not|shall not|must not|will not|not|neither|no longer)\b",
    re.IGNORECASE,
)

_QUALIFIER_RE = re.compile(
    r"\b(?:or payable|paid or payable|sole|exclusive|reasonable|material|including but not limited to|"
    r"actually paid|unlimited|direct, indirect or consequential|without limitation|without cause|"
    r"with immediate effect|prompt|knowingly|wilful misconduct|competes?|non-compete)\b",
    re.IGNORECASE,
)

_DURATION_WORDS = re.compile(
    r"\b(?:days?|months?|years?|weeks?|hours?|business\s+days?|calendar\s+days?|date of dispatch|dispatch)\b",
    re.IGNORECASE,
)

_SPELLED_OR_DIGIT = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
    r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
    r"ninety|hundred|thousand|lakh|crore|million|twenty-four|[0-9]+)\b",
    re.IGNORECASE,
)


@dataclass
class MaterialChange:
    id: str  # 'c1', 'c2', ...
    kind: str
    clause_a: str | None
    clause_b: str | None
    old: str
    new: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "clause_a": self.clause_a,
            "clause_b": self.clause_b,
            "old": self.old,
            "new": self.new,
        }


def classify_diff_chunk(
    old_str: str,
    new_str: str,
    context: str = "",
    clause_id: str | None = None,
    heading: str | None = None,
) -> str:
    """Classify a diff change chunk into one of the material kinds or 'other'."""
    # 0. Ignore punctuation-only changes (for example "is:" to "is")
    if re.sub(r"[^\w\s]", "", old_str).lower() == re.sub(r"[^\w\s]", "", new_str).lower():
        return "other"

    comb = f"{old_str} {new_str}".strip()
    comb_ctx = f"{comb} {context}".strip()
    norm_heading = (heading or "").lower()

    # Specific value materiality detectors (percentage, duration, modal, amount, date)
    # These must take priority and get their own kinds even inside definitions or clause 1.

    # 1. Percentage (check first so percentages are not misclassified as amounts)
    if _PCT_RE.search(comb):
        return "percentage"

    # 2. Duration / number in diff chunk itself (e.g. "30 days" -> "60 days")
    if _DURATION_WORDS.search(comb) and not _AMOUNT_RE.search(comb):
        return "duration_or_number"

    # 3. Modal or negation (e.g. shall -> may)
    if _MODAL_NEGATION_RE.search(comb):
        return "modal_or_negation"

    # 4. Spelled Indian amounts or currency amounts
    val_old = parse_spelled_amount(old_str)
    val_new = parse_spelled_amount(new_str)
    if (val_old is not None or val_new is not None) and (val_old != val_new):
        return "amount"
    if _AMOUNT_RE.search(comb):
        return "amount"
    if (_SPELLED_AMOUNT_CANDIDATE_RE.search(old_str) or _SPELLED_AMOUNT_CANDIDATE_RE.search(new_str)) and any(
        w in comb.lower() for w in ("lakh", "crore", "thousand", "hundred", "rupees")
    ):
        return "amount"
    if _SPELLED_OR_DIGIT.search(comb) and any(
        w in comb_ctx.lower() for w in ("lakh", "crore", "rupee", "rupees", "rs.", "rs", "$", "inr", "usd", "euro", "pounds")
    ) and not _DURATION_WORDS.search(comb_ctx):
        return "amount"

    # 5. Contextual duration / number (e.g. "30" -> "60" where "days" is in context, without currency symbol)
    if _DURATION_WORDS.search(comb_ctx) and (
        _SPELLED_OR_DIGIT.search(comb) or _DURATION_WORDS.search(comb)
    ):
        return "duration_or_number"

    # 5. Date
    for dp in _DATE_PATTERNS:
        if dp.search(comb) or (
            dp.search(comb_ctx)
            and re.search(
                r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|july|june|effective date|milestone)\b",
                comb,
                re.I,
            )
        ):
            return "date"

    # 6. Definition changed in definitions clause:
    # ONLY when the clause is identified as a definitions clause by its heading text
    # AND the diff touches a quoted defined term or the phrase after "means".
    is_def_heading = bool(re.search(r"\bdefinitions?\b", norm_heading, re.IGNORECASE))
    touches_quoted_term = bool(
        re.search(r'["\'“”‘’]', comb)
        or (re.search(r'["\'“”‘’]', context) and any(q in context for q in ('"', "'", '“', '”', '‘', '’')))
    )
    touches_means = bool(
        re.search(r"\b(?:means|shall\s+mean|has\s+the\s+meaning|have\s+the\s+meaning)\b", comb_ctx, re.IGNORECASE)
    )
    if is_def_heading and (touches_quoted_term or touches_means):
        return "definition_changed"

    # 7. Scope or Jurisdiction (check before legal_reference to avoid misclassifying interim relief/arbitral award)
    if _SCOPE_JURISDICTION_RE.search(comb) or (
        _SCOPE_JURISDICTION_RE.search(comb_ctx)
        and any(w in comb.lower() for w in ("interim", "relief", "arbitral", "award", "jurisdiction", "exclusive"))
    ):
        return "scope_or_jurisdiction"

    # 8. Legal reference (statutes, acts, sections, articles, or statute years)
    if _LEGAL_RE.search(comb):
        return "legal_reference"
    if re.search(r"\bAct\b", context, re.I) and re.search(r"\b[0-9]{4}\b", comb):
        return "legal_reference"

    # 9. Place or Proper Name (cities, arbitration seats, venues)
    if _PLACES_RE.search(comb):
        return "place_or_name"
    if any(k in comb_ctx.lower() for k in ("seat", "venue", "arbitration", "courts at", "laws of")) and (
        _PLACES_RE.search(comb_ctx)
    ):
        return "place_or_name"

    # 10. Qualifier removed or added (e.g. 'paid or payable' -> 'paid', non-compete covenants)
    if _QUALIFIER_RE.search(comb):
        return "qualifier_removed_or_added"

    # 11. Party or defined term
    if _PARTY_TERMS.search(comb) and any(
        w in comb.lower()
        for w in (
            "client", "party", "parties", "provider", "vertex", "kalpavriksha", "customer", "vendor"
        )
    ):
        return "party_or_defined_term"

    # 12. Contextual duration / number
    if _DURATION_WORDS.search(comb_ctx) and (
        _SPELLED_OR_DIGIT.search(comb) or _DURATION_WORDS.search(comb)
    ):
        return "duration_or_number"

    return "other"


def extract_clause_changes(
    clause_a_id: str | None,
    clause_b_id: str | None,
    text_a: str,
    text_b: str,
    start_id_counter: int = 1,
    heading_a: str | None = None,
    heading_b: str | None = None,
) -> tuple[list[MaterialChange], int]:
    """Extract and classify change chunks between two clause texts."""
    words_a = text_a.split()
    words_b = text_b.split()

    matcher = difflib.SequenceMatcher(None, words_a, words_b)
    opcodes = matcher.get_opcodes()

    # Group opcodes: merge non-equal opcodes that are separated by small connector words
    groups: list[list[tuple[str, int, int, int, int]]] = []
    curr: list[tuple[str, int, int, int, int]] = []

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            eq_text = " ".join(words_a[i1:i2])
            # Only merge connector words between parts of the same entity (e.g. "per cent", or within spelled amounts/dates)
            if curr and (
                eq_text.lower() in ("per cent", "percent", "and", "or", "to", "of", "in", "any", "shall be", "-", "/", "–", "—")
                or any(w in eq_text.lower() for w in ("lakh", "crore", "thousand", "hundred"))
            ):
                curr.append((tag, i1, i2, j1, j2))
            else:
                if curr:
                    groups.append(curr)
                    curr = []
        else:
            curr.append((tag, i1, i2, j1, j2))
    if curr:
        groups.append(curr)

    changes: list[MaterialChange] = []
    counter = start_id_counter

    for grp in groups:
        first = grp[0]
        last = grp[-1]
        raw_old = " ".join(words_a[first[1]:last[2]])
        raw_new = " ".join(words_b[first[3]:last[4]])

        # Split at sentence boundaries if a group accidentally fused sentence end and next sentence start
        # e.g. "addition. An advance of" -> split at sentence boundary so no change reads like "addition. An advance of"
        sent_split_re = re.compile(r"(?:[a-zA-Z]{3,}|\))\.\s+([A-Z])")
        m_old = sent_split_re.search(raw_old)
        m_new = sent_split_re.search(raw_new)

        sub_pairs: list[tuple[str, str, int, int, int, int]]
        if m_old and m_new:
            p_old = m_old.start(1)
            p_new = m_new.start(1)
            sub_pairs = [
                (raw_old[:p_old].strip(), raw_new[:p_new].strip(), first[1], first[1], first[3], first[3]),
                (raw_old[p_old:].strip(), raw_new[p_new:].strip(), last[2], last[2], last[4], last[4]),
            ]
        else:
            sub_pairs = [(raw_old, raw_new, first[1], last[2], first[3], last[4])]

        for old_str, new_str, i_start, i_end, _j_start, _j_end in sub_pairs:
            # Strip leading orphan word before a period (e.g. "addition. An advance of" -> "An advance of")
            if re.match(r"^[a-zA-Z0-9]+\.\s+[A-Z]", old_str):
                old_str = re.sub(r"^[a-zA-Z0-9]+\.\s+", "", old_str)

            prev_words = " ".join(words_a[max(0, i_start - 15):i_start])
            next_words = " ".join(words_a[i_end:min(len(words_a), i_end + 5)])
            context = f"{prev_words} {next_words}"

            # Expand context for spelled amounts if adjacent to currency/scale words
            if any(w in prev_words.lower() for w in ("rupees", "rs.", "is:")) or any(
                w in next_words.lower() for w in ("lakh", "crore", "thousand")
            ):
                context = f"{context} rupees lakh"

            kind = classify_diff_chunk(
                old_str, new_str, context, clause_id=clause_a_id or clause_b_id, heading=heading_a or heading_b
            )
            if kind != "other":
                changes.append(
                    MaterialChange(
                        id=f"c{counter}",
                        kind=kind,
                        clause_a=clause_a_id,
                        clause_b=clause_b_id,
                        old=old_str,
                        new=new_str,
                    )
                )
                counter += 1

    # Merge adjacent changes of identical kind within the same clause
    merged_changes: list[MaterialChange] = []
    for c in changes:
        if merged_changes and merged_changes[-1].kind == c.kind:
            merged_changes[-1].old = f"{merged_changes[-1].old} {c.old}".strip()
            merged_changes[-1].new = f"{merged_changes[-1].new} {c.new}".strip()
        else:
            merged_changes.append(c)

    return merged_changes, counter


def extract_rewritten_clause_changes(
    clause_a_id: str | None,
    clause_b_id: str | None,
    text_a: str,
    text_b: str,
    start_id_counter: int = 1,
    heading_a: str | None = None,
    heading_b: str | None = None,
) -> tuple[list[MaterialChange], int]:
    """Compute material kinds on whole clause for heavily rewritten clauses.

    Detects differences in:
    - dates
    - amounts
    - durations / numbers
    - percentages
    - modals / negations
    - names / places / parties
    - legal references
    - qualifiers / covenants (including non-compete removal)
    - definitions
    """
    changes: list[MaterialChange] = []
    counter = start_id_counter
    norm_ha = (heading_a or "").lower()
    norm_hb = (heading_b or "").lower()
    is_def_heading = bool(re.search(r"\bdefinitions?\b", norm_ha, re.I) or re.search(r"\bdefinitions?\b", norm_hb, re.I))

    # 0. Definitions clause changes: only when identified by definitions heading
    # AND diff touches a quoted defined term or phrase after "means".
    if is_def_heading:
        has_means = bool(
            re.search(r"\b(?:means|shall\s+mean|has\s+the\s+meaning)\b", text_a, re.I)
            or re.search(r"\b(?:means|shall\s+mean|has\s+the\s+meaning)\b", text_b, re.I)
        )
        has_quotes = bool(re.search(r'["\'“”‘’]', text_a) or re.search(r'["\'“”‘’]', text_b))
        if has_means or has_quotes:
            changes.append(
                MaterialChange(
                    id=f"c{counter}",
                    kind="definition_changed",
                    clause_a=clause_a_id,
                    clause_b=clause_b_id,
                    old=text_a.strip(),
                    new=text_b.strip(),
                )
            )
            counter += 1

    # 1. Non-compete covenant removal (specifically in non-compete / solicitation clauses)
    has_compete_a = bool(re.search(r"\b(?:competes?|non-compete|business that competes)\b", text_a, re.I))
    has_compete_b = bool(re.search(r"\b(?:competes?|non-compete|business that competes)\b", text_b, re.I))
    if has_compete_a and not has_compete_b:
        m = re.search(r"(?:shall\s+not\s+)?carry\s+on[^\.]*competes[^\.]*", text_a, re.I)
        old_compete = m.group(0).strip() if m else "non-compete covenant"
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="qualifier_removed_or_added",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=old_compete,
                new="",
            )
        )
        counter += 1

    # 2. Extract dates
    dates_a: list[str] = []
    for dp in _DATE_PATTERNS:
        for m in dp.finditer(text_a):
            dates_a.append(m.group(0))
    dates_b: list[str] = []
    for dp in _DATE_PATTERNS:
        for m in dp.finditer(text_b):
            dates_b.append(m.group(0))

    if dates_a or dates_b:
        if dates_a != dates_b:
            old_d = ", ".join(dates_a) if dates_a else ""
            new_d = ", ".join(dates_b) if dates_b else ""
            changes.append(
                MaterialChange(
                    id=f"c{counter}",
                    kind="date",
                    clause_a=clause_a_id,
                    clause_b=clause_b_id,
                    old=old_d,
                    new=new_d,
                )
            )
            counter += 1

    # 3. Extract durations / numbers
    dur_re = re.compile(
        r"\b(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
        r"fifteen|thirty|sixty|ninety|one hundred and twenty|one hundred and eighty|[0-9]+)\s*"
        r"(?:\([0-9]+\)\s*)?(?:days?|months?|years?|weeks?|hours?))\b",
        re.IGNORECASE,
    )
    durs_a = [m.group(0) for m in dur_re.finditer(text_a)]
    durs_b = [m.group(0) for m in dur_re.finditer(text_b)]

    if durs_a != durs_b and (durs_a or durs_b):
        old_dur = ", ".join(durs_a) if durs_a else ""
        new_dur = ", ".join(durs_b) if durs_b else ""
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="duration_or_number",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=old_dur,
                new=new_dur,
            )
        )
        counter += 1

    # 4. Extract amounts
    amts_a = [m.group(0) for m in _AMOUNT_RE.finditer(text_a)]
    amts_b = [m.group(0) for m in _AMOUNT_RE.finditer(text_b)]
    if amts_a != amts_b and (amts_a or amts_b):
        old_amt = ", ".join(amts_a) if amts_a else ""
        new_amt = ", ".join(amts_b) if amts_b else ""
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="amount",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=old_amt,
                new=new_amt,
            )
        )
        counter += 1

    # 5. Extract percentages
    pcts_a = [m.group(0) for m in _PCT_RE.finditer(text_a)]
    pcts_b = [m.group(0) for m in _PCT_RE.finditer(text_b)]
    if pcts_a != pcts_b and (pcts_a or pcts_b):
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="percentage",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=", ".join(pcts_a) if pcts_a else "",
                new=", ".join(pcts_b) if pcts_b else "",
            )
        )
        counter += 1

    # 6. Extract legal references
    refs_a = [m.group(0) for m in _LEGAL_RE.finditer(text_a)]
    refs_b = [m.group(0) for m in _LEGAL_RE.finditer(text_b)]
    if refs_a != refs_b and (refs_a or refs_b):
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="legal_reference",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=", ".join(refs_a) if refs_a else "",
                new=", ".join(refs_b) if refs_b else "",
            )
        )
        counter += 1

    # 7. Extract party / defined terms / places
    places_a = [m.group(0) for m in _PLACES_RE.finditer(text_a)]
    places_b = [m.group(0) for m in _PLACES_RE.finditer(text_b)]
    if places_a != places_b and (places_a or places_b):
        changes.append(
            MaterialChange(
                id=f"c{counter}",
                kind="place_or_name",
                clause_a=clause_a_id,
                clause_b=clause_b_id,
                old=", ".join(places_a) if places_a else "",
                new=", ".join(places_b) if places_b else "",
            )
        )
        counter += 1

    # 8. Modals or Negations
    mod_a = [m.group(0) for m in _MODAL_NEGATION_RE.finditer(text_a)]
    mod_b = [m.group(0) for m in _MODAL_NEGATION_RE.finditer(text_b)]
    if set(mod_a) != set(mod_b):
        # Report salient modal flip
        diff_a = [w for w in mod_a if w not in set(mod_b)]
        diff_b = [w for w in mod_b if w not in set(mod_a)]
        if diff_a or diff_b:
            changes.append(
                MaterialChange(
                    id=f"c{counter}",
                    kind="modal_or_negation",
                    clause_a=clause_a_id,
                    clause_b=clause_b_id,
                    old=", ".join(diff_a) if diff_a else "",
                    new=", ".join(diff_b) if diff_b else "",
                )
            )
            counter += 1

    # 9. Party terms
    parties_a = [m.group(0) for m in _PARTY_TERMS.finditer(text_a)]
    parties_b = [m.group(0) for m in _PARTY_TERMS.finditer(text_b)]
    if set(parties_a) != set(parties_b) and (parties_a or parties_b):
        p_diff_a = [p for p in parties_a if p not in set(parties_b)]
        p_diff_b = [p for p in parties_b if p not in set(parties_a)]
        if p_diff_a or p_diff_b:
            changes.append(
                MaterialChange(
                    id=f"c{counter}",
                    kind="party_or_defined_term",
                    clause_a=clause_a_id,
                    clause_b=clause_b_id,
                    old=", ".join(p_diff_a) if p_diff_a else "",
                    new=", ".join(p_diff_b) if p_diff_b else "",
                )
            )
            counter += 1

    # If no changes were captured above for this rewritten clause, fall back to extract_clause_changes
    if not changes:
        return extract_clause_changes(
            clause_a_id,
            clause_b_id,
            text_a,
            text_b,
            start_id_counter=start_id_counter,
            heading_a=heading_a,
            heading_b=heading_b,
        )

    return changes, counter
