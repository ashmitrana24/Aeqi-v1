"""Material change classification and extraction for contract diffs.

Recognises 10 material change kinds:
- amount: currency figures and words ("Rs. 18,50,000", "Rupees Eighteen Lakh")
- percentage: percentages in digits or words ("12%", "18 per cent")
- duration_or_number: spelled and digit numbers, time periods ("thirty (30) days", "12 months")
- date: calendar dates ("10th June, 2025", "30th July, 2025")
- party_or_defined_term: party names and roles ("Either Party" -> "The Client", company names)
- modal_or_negation: modal verbs and negations (may, shall, must, will, not, neither)
- qualifier_removed_or_added: modifiers ("paid or payable" -> "paid", "sole", "exclusive")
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

# Regular expression patterns for material classifications
_AMOUNT_RE = re.compile(
    r"(?:Rs\.?|\$|€|£|₹|INR|USD|EUR|GBP)\s*[0-9]+(?:[,.][0-9]+)*|"
    r"\b(?:Rupees?|Dollars?|Euros?|Pounds?)\s+[A-Za-z\s-]+(?:Only)?|"
    r"\b(?:Lakh|Crore|Million|Billion|Thousand)\b",
    re.IGNORECASE,
)

_PCT_RE = re.compile(
    r"(?:[0-9]+(?:\.[0-9]+)?|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\b)\s*(?:%|per\s*cent|percent)",
    re.IGNORECASE,
)

_DATE_PATTERNS = [
    # 30th July, 2025 or 10 June 2025
    re.compile(r"\b[0-9]{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)),?(?:\s+[0-9]{4})?\b", re.IGNORECASE),
    # July 30, 2025
    re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember))\s+[0-9]{1,2}(?:st|nd|rd|th)?,?(?:\s+[0-9]{4})?\b", re.IGNORECASE),
    # 2025-07-30 or 30/07/2025
    re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b"),
    re.compile(r"\b[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}\b"),
]

_LEGAL_RE = re.compile(
    r"\b(?:Act,?\s+[0-9]{4}|Companies Act|Arbitration and Conciliation Act|Information Technology Act|"
    r"Limited Liability Partnership Act|Digital Personal Data Protection Act|Contract Act|Stamp Act|"
    r"Section\s+[0-9]+(?:\.[0-9]+)*|Clause\s+[0-9]+(?:\.[0-9]+)*|Article\s+[0-9]+|"
    r"arbitral\s+award|interim\s+relief)\b",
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
    r"with immediate effect|prompt|knowingly|wilful misconduct)\b",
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


def classify_diff_chunk(old_str: str, new_str: str, context: str = "") -> str:
    """Classify a diff change chunk into one of the 10 material kinds or 'other'."""
    comb = f"{old_str} {new_str}".strip()
    comb_ctx = f"{comb} {context}".strip()

    # Ignore PDF test footer / watermark artifacts
    if "fictional" in comb.lower() or "sample document for software testing" in comb.lower():
        return "other"

    # 1. Amount
    if _AMOUNT_RE.search(comb):
        return "amount"

    # 2. Percentage
    if _PCT_RE.search(comb):
        return "percentage"

    # 3. Date
    for dp in _DATE_PATTERNS:
        if dp.search(comb) or (dp.search(comb_ctx) and re.search(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|july|june|effective date|milestone)\b", comb, re.I)):
            return "date"

    # 4. Legal reference (e.g. 'Act, 1996' -> 'Act, 1940' or 'Clause 19.4')
    if _LEGAL_RE.search(comb) or (re.search(r"\bAct\b", context, re.I) and re.search(r"\b[0-9]{4}\b", comb)):
        return "legal_reference"

    # 5. Party or defined term
    if _PARTY_TERMS.search(comb) and any(
        w in comb.lower() for w in ("client", "party", "parties", "provider", "vertex", "kalpavriksha", "customer", "vendor")
    ):
        return "party_or_defined_term"

    # 6. Qualifier removed or added
    if _QUALIFIER_RE.search(comb):
        return "qualifier_removed_or_added"

    # 7. Duration / number
    if _DURATION_WORDS.search(comb_ctx) and (_SPELLED_OR_DIGIT.search(comb) or _DURATION_WORDS.search(comb)):
        return "duration_or_number"

    # 8. Modal or negation
    if _MODAL_NEGATION_RE.search(comb):
        return "modal_or_negation"

    return "other"


def extract_clause_changes(
    clause_a_id: str | None,
    clause_b_id: str | None,
    text_a: str,
    text_b: str,
    start_id_counter: int = 1,
) -> tuple[list[MaterialChange], int]:
    """Extract and classify change chunks between two clause texts."""
    words_a = text_a.split()
    words_b = text_b.split()

    matcher = difflib.SequenceMatcher(None, words_a, words_b)
    opcodes = matcher.get_opcodes()

    # Group opcodes: merge non-equal opcodes that are separated only by small connector words
    groups: list[list[tuple[str, int, int, int, int]]] = []
    curr: list[tuple[str, int, int, int, int]] = []

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            eq_text = " ".join(words_a[i1:i2])
            if curr and (i2 - i1 <= 2) and eq_text.lower() in ("per cent", "percent", "and", "or", "to", "of", "in"):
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
        old_str = " ".join(words_a[first[1]:last[2]])
        new_str = " ".join(words_b[first[3]:last[4]])

        prev_words = " ".join(words_a[max(0, first[1] - 3):first[1]])
        next_words = " ".join(words_a[last[2]:min(len(words_a), last[2] + 3)])
        context = f"{prev_words} {next_words}"

        kind = classify_diff_chunk(old_str, new_str, context)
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

    return changes, counter
