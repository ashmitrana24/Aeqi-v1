"""Deterministic judgment and legal advice request handler for Aeqi Ask."""

from __future__ import annotations

import re

DECLINED_ADVICE_TEXT = (
    "I can't tell you whether a contract is safe to sign, legal or fair. "
    "I can show you what each clause says and point out items flagged for review. "
    "For a decision, ask a qualified lawyer."
)

ABSTENTION_GATE_TEXT = "I couldn't find anything about that in this contract."

# Patterns for judgment, advice, recommendations, enforceability, legality, and safety
JUDGMENT_PATTERNS = [
    r"\bshould\s+(?:i|we)\s+(?:sign|agree|execute|accept|enter\s+into)\b",
    r"\b(?:can|may)\s+(?:i|we)\s+sign\b",
    r"\b(?:is\s+(?:this|the|it|clause\s+\w+)?\s*(?:contract|agreement|clause)?\s*)(?:safe|legal|fair|enforceable|valid|good)\s*(?:to\s*sign|for\s*me)?\b",
    r"\bsafe\s+to\s+sign\b",
    r"\bgood\s+to\s+sign\b",
    r"\bis\s+this\s+a\s+good\s+contract\b",
    r"\b(?:would|do)\s+you\s+recommend\s*(?:signing|this)?\b",
    r"\b(?:recommend|advise)\s+(?:me\s+)?to\s+sign\b",
    r"\blegal\s+advice\b",
    r"\bis\s+clause\s+\d+\s+legal\b",
    r"\bis\s+this\s+(?:enforceable|legal|valid|fair)\b",
    r"\bis\s+it\s+(?:safe|legal|fair|enforceable|valid|good)\b",
]

_COMPILED_JUDGMENT_RE = [re.compile(p, re.IGNORECASE) for p in JUDGMENT_PATTERNS]


def is_judgment_query(question: str) -> bool:
    """Return True if the question requests legal advice, judgment, or signing recommendations."""
    if not question:
        return False
    q_clean = question.strip()
    return any(p.search(q_clean) for p in _COMPILED_JUDGMENT_RE)
