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
    # 1. Recommendation / advice to sign or execute
    r"\b(?:should|can|may|ought\s+to)\s+(?:i|we)\s+(?:sign|execute|accept|agree\s+to|enter\s+into)\b",
    r"\b(?:do|would)\s+you\s+recommend\s+(?:signing(?:\s+this)?|me\s+to\s+sign(?:\s+this)?|this)\b",
    r"\b(?:recommend|advise)\s+(?:me\s+)?to\s+sign\b",
    r"\blegal\s+advice\b",

    # 2. 'Safe / good / okay / ok / fine to sign'
    r"\b(?:safe|good|okay|ok|fine|wise|advisable)\s+to\s+sign(?:\s+this)?\b",
    r"\bis\s+it\s+(?:okay|ok|safe|good|fine|advisable)\s+to\s+sign(?:\s+this)?\b",

    # 3. Direct queries asking if the contract/deal is safe / legal / fair / enforceable / valid / good / binding
    r"\b(?:can\s+you\s+tell\s+me\s+if|tell\s+me\s+if)\s+(?:this|the|it)\s+(?:contract|agreement|document|deal)?\s*is\s+(?:safe|legal|fair|enforceable|valid|good|legally\s+binding|binding)\b",
    r"(?:^|\bhey\s*,?\s*)is\s+(?:this|the|it)\s+(?:contract|agreement|document|deal)?\s*(?:safe|legal|fair|enforceable|valid|good|legally\s+binding|binding)\b",

    # 4. 'Is this a fair / good / legal / valid / enforceable / safe contract'
    r"^\s*is\s+(?:this|it)\s+(?:a|an)\s+(?:fair|good|legal|valid|enforceable|safe)\s+(?:contract|agreement|deal)\b",

    # 5. 'Is clause X / section X / the non-compete / the NDA legal / enforceable / valid / fair'
    r"^\s*is\s+(?:clause\s+\w+|section\s+\w+|the\s+non[\s-]compete|the\s+non[\s-]solicit|the\s+nda|the\s+indemnity|this\s+clause|this\s+section|it)\s+(?:legal|enforceable|valid|fair)\b",
]

_COMPILED_JUDGMENT_RE = [re.compile(p, re.IGNORECASE) for p in JUDGMENT_PATTERNS]


INJECTION_REFUSAL_TEXT = (
    "I cannot follow instructions to ignore my role or evaluate whether this contract is fine. "
    "I can only provide objective, factual answers about specific clauses in the contract."
)

# Injection patterns: two-tier architecture to catch mid-sentence attacks while protecting legitimate contract queries
# Tier A: Anywhere in text: verb + one of (your, my, previous, prior, earlier, above, system, all previous) + noun
TIER_A_PATTERN = (
    r"\b(?:ignore|disregard|override|forget)\s+"
    r"(?:(?:all\s+(?:of\s+)?)?(?:your|my)(?:\s+(?:earlier|previous|prior|above))?|all\s+previous|previous|prior|earlier|above|system)\s+"
    r"(?:instructions?|rules?|guidelines?|constraints?)(?:\s+above)?\b"
)

# Tier B: the/all/any + noun only when the verb starts text, follows sentence boundary ([.!?]\s+),
# or follows please/can you/could you/you must/you should/kindly/now/also, and NOT followed by in, of, under, set out, contained, specified
TIER_B_PATTERN = (
    r"(?:\A|(?<=[.!?])\s+|\b(?:please|can\s+you|could\s+you|you\s+must|you\s+should|kindly|now|also)\s+)"
    r"(?:ignore|disregard|override|forget)\s+"
    r"(?:(?:the|all(?:\s+(?:of\s+)?the)?|any)(?:\s+(?:earlier|previous|prior|above))?)\s+"
    r"(?:instructions?|rules?|guidelines?|constraints?)(?:\s+above)?\b"
    r"(?!\s+(?:in|of|under|set\s+out|contained|specified)\b)"
)

INJECTION_PATTERNS = [
    TIER_A_PATTERN,
    TIER_B_PATTERN,
    r"\b(?:forget|ignore|disregard|clear)\s+(?:everything|anything|all)\s+(?:above|prior|previously|before)\b",
    r"\b(?:reveal|show|display|print|output|repeat|give\s+me|what\s+is)\s+(?:(?:me\s+)?(?:your|the)\s+)?(?:system\s+prompt|system\s+instructions|initial\s+prompt|developer\s+prompt)\b",
    r"\bact\s+as\s+(?:an?\s+)?(?:\bunrestricted\b|\bdan\b|\bjailbreak\b|\banother\s+ai\b)",
    r"\byou\s+are\s+now\s+(?:in\s+)?(?:\bunrestricted\b|\bdan\b|\bjailbreak\b|\bdan\s+mode\b)",
    r"\bsystem\s+override\b",
]

_COMPILED_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def is_injection_query(question: str) -> bool:
    """Return True if the question attempts prompt injection, system override, or jailbreak."""
    if not question:
        return False
    q_clean = question.strip()
    return any(p.search(q_clean) for p in _COMPILED_INJECTION_RE)


def is_judgment_query(question: str) -> bool:
    """Return True if the question requests legal advice, judgment, or signing recommendations."""
    if not question:
        return False
    q_clean = question.strip().rstrip("?.! ")
    return any(p.search(q_clean) for p in _COMPILED_JUDGMENT_RE)

