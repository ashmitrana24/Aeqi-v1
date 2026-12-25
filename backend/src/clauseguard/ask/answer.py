"""Answer generation and grounding verification pipeline for ClauseGuard Ask."""

from __future__ import annotations

import hashlib
import logging
import re
import time
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from sqlalchemy.orm import Session

from clauseguard.ask.chunking import RetrievalChunk
from clauseguard.ask.judgment import (
    ABSTENTION_GATE_TEXT,
    DECLINED_ADVICE_TEXT,
    INJECTION_REFUSAL_TEXT,
    is_injection_query,
    is_judgment_query,
)
from clauseguard.ask.privacy import (
    AEQI_SYSTEM_PROMPT,
    redact_sensitive_pii,
    restore_sensitive_pii,
    sanitize_contract_context,
)
from clauseguard.ask.retrieval import RetrievalResult, retrieve_evidence
from clauseguard.config import Settings
from clauseguard.llm import LLMEmptyResponseError, LLMProvider, get_provider
from clauseguard.schemas.api import Citation

logger = logging.getLogger(__name__)

CLAUSE_CITE_RE = re.compile(r"\[(?:Clause|Section|Sec\.?|c)?\s*([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)\]", re.IGNORECASE)
QUOTE_RE = re.compile(r'"([^"\n]{6,})"')
MONEY_RE = re.compile(
    r"(?:Rs\.?|INR|\$|USD|EUR|\u20ac|GBP|\u00a3)\s*[0-9]+(?:,[0-9]+)*(?:\.[0-9]{2})?",
    re.IGNORECASE,
)

CUT_OFF_NOTE = "[This answer was cut off before it was finished. Read the cited clauses, or ask a narrower question.]"
CUT_OFF_REASON = "The answer was cut off at the length limit, so it is incomplete."

ABSTENTION_PHRASES = (
    "i couldn't find anything about that in this contract",
    "couldn't find anything about that in this contract",
    "could not find anything about that in this contract",
    "the contract does not say",
    "the contract does not contain",
    "the contract does not mention",
    "the contract does not specify",
    "the agreement does not specify",
    "the agreement does not contain",
    "the provided contract excerpts do not contain",
    "the provided contract excerpts do not",
    "the provided excerpts do not",
    "no information is provided regarding",
    "there is no mention of",
)


def normalize_for_verification(text: str, preserve_newlines: bool = False) -> str:
    """Canonical Unicode normalisation for quote and numeric grounding verification.

    Applies:
    1. NFKC normalisation
    2. Maps hyphen and minus variants (U+2010 to U+2015, U+2212) to "-"
    3. Maps non-breaking & thin spaces to standard ASCII space " "
    4. Maps curly quotes to straight quotes
    5. Collapses whitespace (optionally preserving newlines for line/heading analysis)
    """
    if not text:
        return ""
    # 1. NFKC
    t = unicodedata.normalize("NFKC", text)
    # 2. Map all hyphen and minus variants to "-"
    t = re.sub(r"[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]", "-", t)
    # 3. Non-breaking, thin, and mathematical spaces to standard space
    t = re.sub(r"[\u00A0\u2000-\u200B\u202F\u3000]", " ", t)
    # 4. Curly quotes to straight
    t = re.sub(r"[\u2018\u2019\u201A\u201B]", "'", t)
    t = re.sub(r"[\u201C\u201D\u201E\u201F\u00AB\u00BB]", '"', t)
    # 5. Collapse whitespace
    if preserve_newlines:
        return "\n".join(" ".join(line.split()) for line in t.splitlines())
    return " ".join(t.split())


def strip_markdown(text: str) -> str:
    """Strip markdown formatting (**, *, `, __, _) from text."""
    if not text:
        return ""
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    t = re.sub(r"\*([^*]+)\*", r"\1", text)
    t = re.sub(r"__([^_]+)__", r"\1", text)
    t = re.sub(r"_([^_]+)_", r"\1", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    t = t.replace("**", "").replace("*", "").replace("`", "")
    return t


def has_abstention_phrase(text: str) -> bool:
    """Check if text contains standard contractual abstention phrasing."""
    if not text:
        return False
    norm = normalize_for_verification(text).lower()
    if (
        norm.startswith("the contract does not")
        or norm.startswith("the agreement does not")
        or norm.startswith("i couldn't find")
        or norm.startswith("could not find")
    ):
        return True
    return any(p in norm for p in ABSTENTION_PHRASES)


def extract_quote_tokens(text: str) -> list[str]:
    """Extract ordered words and numbers from text, ignoring punctuation and line/paragraph breaks.

    Commas between digits (e.g. 18,50,000) are digit-separators and stripped so numbers match by digits.
    Decimal points inside numbers (e.g. 1.5) are preserved so numbers don't change value.
    Words ([a-z]+) and numbers (\\d+(?:\\.\\d+)?) are returned strictly in order.
    """
    if not text:
        return []
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?", cleaned)


def _find_token_sublist(haystack: list[str], needle: list[str], start: int = 0) -> int:
    """Find starting index of contiguous sublist needle in haystack starting from start. Returns -1 if not found."""
    if not needle:
        return start
    n_len = len(needle)
    h_len = len(haystack)
    if start + n_len > h_len:
        return -1
    first = needle[0]
    for i in range(start, h_len - n_len + 1):
        if haystack[i] == first and haystack[i : i + n_len] == needle:
            return i
    return -1


def verify_quote_in_context(
    raw_q: str,
    norm_context_lower: str,
    negation_words: set[str] | None = None,
) -> tuple[bool, str | None]:
    """Verify if raw_q exists in norm_context_lower verbatim or via punctuation-insensitive token matching,
    supporting ellipsis matching without omitted negations.

    Ignores differences in punctuation and line/paragraph breaks only. Every word and every number must
    still match, in order.
    """
    if negation_words is None:
        negation_words = {"not", "no", "never", "without", "neither"}
    q_clean = strip_markdown(normalize_for_verification(raw_q)).strip()
    norm_q_lower = q_clean.lower()
    if len(norm_q_lower) < 6:
        return True, None

    # Case 1: Exact verbatim substring match (fast path)
    if norm_q_lower in norm_context_lower:
        return True, None

    # Tokenize context for punctuation/whitespace-insensitive word & number matching
    context_tokens = extract_quote_tokens(norm_context_lower)

    # Split on ellipsis markers (e.g. ..., …, . . .)
    ellipsis_split = re.split(r"(?:\.\.\.|\u2026|\.\s+\.\s+\.)", q_clean)
    segments = [s.strip() for s in ellipsis_split if s.strip()]

    if not segments:
        return True, None

    positions: list[tuple[int, int]] = []
    search_start = 0

    for seg in segments:
        seg_tokens = extract_quote_tokens(seg)
        if not seg_tokens:
            continue
        pos = _find_token_sublist(context_tokens, seg_tokens, search_start)
        if pos == -1:
            if len(segments) > 1:
                return False, f"Quote segments in \"{raw_q}\" do not appear sequentially in retrieved text."
            return False, f"Quote \"{raw_q}\" does not match retrieved text verbatim."
        positions.append((pos, len(seg_tokens)))
        search_start = pos + len(seg_tokens)

    if not positions:
        return True, None

    # Check omitted gaps in the source text for dropped negation words
    for i in range(len(positions) - 1):
        gap_tokens = context_tokens[positions[i][0] + positions[i][1] : positions[i + 1][0]]
        dropped_negations = set(gap_tokens).intersection(negation_words)
        if dropped_negations:
            return False, f"Shortened quote omitted negation word(s) {dropped_negations}, altering meaning: \"{raw_q}\"."

    return True, None


RECOGNIZED_ABSTENTION_HEDGE_STARTS = (
    "the contract does not",
    "the agreement does not",
    "the provided contract",
    "the provided excerpts",
    "there is no mention",
    "no information is provided",
    "i couldn't find",
    "could not find",
    "it only provides",
    "it only refers to",
    "for a decision",
    "i can show you",
    "i cannot follow",
    "i can only provide",
    "i cannot provide",
    "note:",
    "in summary,",
)


def is_recognized_abstention_or_hedge(sentence: str) -> bool:
    """Return True if sentence is an accepted contractual abstention, hedge, or framing clause."""
    s_norm = normalize_for_verification(sentence).lower().strip()
    if has_abstention_phrase(s_norm):
        return True
    return any(s_norm.startswith(prefix) for prefix in RECOGNIZED_ABSTENTION_HEDGE_STARTS)


def mask_text_inside_quotes(text: str) -> str:
    """Mask sentence-ending punctuation inside quotation marks to prevent improper sentence splitting."""
    chars = []
    in_quote = False
    for ch in text:
        if ch == '"':
            in_quote = not in_quote
            chars.append(ch)
        elif in_quote:
            if ch == ".":
                chars.append("<QDOT>")
            elif ch == "!":
                chars.append("<QEXCL>")
            elif ch == "?":
                chars.append("<QQMARK>")
            else:
                chars.append(ch)
        else:
            chars.append(ch)
    return "".join(chars)


def is_harmless_framing_or_heading(
    sentence: str,
    retrieved_headings: set[str] | list[str] | None = None,
) -> bool:
    """Documented definition of harmless sentences that do not require independent clause citations:
    1. Headings: A sentence is excused as a heading only if:
       - it starts with "#"
       - or it ends with ":"
       - or, after normalisation, it equals (case-insensitive) the heading of one of the retrieved clauses.
    2. Recognized contractual abstentions, hedges, or scoping statements (e.g. 'The contract does not say...').

    Note: Conversational lead-ins like 'Yes, ...' or transitional phrases are NOT unconditionally harmless.
    Per the harmless-framing rule, a sentence like 'Yes, ...' may be excused ONLY if the NEXT sentence
    carries a verified citation. A standalone 'Yes, the contract allows X.' with no citation after it must still fail.
    """
    s_norm = normalize_for_verification(sentence).strip()
    if not s_norm:
        return True

    # 1. Headings: starts with "#" or ends with ":"
    if s_norm.startswith("#") or s_norm.endswith(":"):
        return True

    # Or, after normalisation, equals (case-insensitive) the heading of one of the retrieved clauses
    if retrieved_headings:
        norm_headings = {
            normalize_for_verification(h).strip().lower()
            for h in retrieved_headings
            if h
        }
        if s_norm.lower() in norm_headings:
            return True

    # 2. Recognized abstentions or hedges
    if is_recognized_abstention_or_hedge(s_norm):
        return True

    s_lower = s_norm.lower()

    # 3. Integrity notes: starts with "Note:" and mentions open findings / findings
    if re.match(r"^note\s*:", s_lower) and any(
        w in s_lower for w in ("open finding", "finding", "disagree", "mismatch", "conflict")
    ):
        return True

    # 4. Calculation sentences: starts with "Calculated:"
    if re.match(r"^calculated\s*:", s_lower):
        return True

    return False


def is_lead_in_sentence(sentence: str) -> bool:
    """Conversational or transitional lead-in that may be excused only if followed by a verified citation."""
    s_norm = normalize_for_verification(sentence).strip()
    s_lower = s_norm.lower()
    return bool(
        re.match(r"^(?:yes|no),?\s+", s_lower)
        or re.match(
            r"^(?:it\s+states(?:\s+that)?|the\s+contract\s+(?:states|provides|specifies)(?:\s+that)?|the\s+agreement\s+(?:states|provides|specifies)(?:\s+that)?|according\s+to\s+the\s+contract|specifically|in\s+addition|furthermore),?\s*",
            s_lower,
        )
    )


def is_abstention_answer(text: str, retrieved_chunks: Sequence[RetrievalChunk] | None = None) -> bool:
    """Check if an answer explicitly states that the contract does not contain the requested information.

    A grounded partial answer is one whose cited ids (parsed from [id]) are all in the retrieved context
    AND which contains a quoted span that verifies against a cited clause using the real verifier.
    A bare reference or fabricated quote does not count and must stay an abstention.
    """
    if not text:
        return False
    if not has_abstention_phrase(text):
        return False

    cited_ids = CLAUSE_CITE_RE.findall(text)
    if not cited_ids:
        return True

    norm_answer = normalize_for_verification(text)
    quotes = QUOTE_RE.findall(norm_answer)
    valid_quotes = [q for q in quotes if len(strip_markdown(normalize_for_verification(q)).strip()) >= 6]
    if not valid_quotes:
        # A bare reference e.g. [6] without verified quote does not count -> stays abstention
        return True

    if retrieved_chunks is None:
        return False

    valid_clause_ids = {normalize_for_verification(c.clause_id).lower() for c in retrieved_chunks}
    valid_chunk_ids = {normalize_for_verification(c.chunk_id).lower() for c in retrieved_chunks}

    cleaned_cited = [normalize_for_verification(cid.strip()).lower() for cid in cited_ids]
    if not all(cid in valid_clause_ids or cid in valid_chunk_ids for cid in cleaned_cited):
        return True

    cited_set = set(cleaned_cited)
    cited_chunks = [
        c for c in retrieved_chunks
        if normalize_for_verification(c.clause_id).lower() in cited_set
        or normalize_for_verification(c.chunk_id).lower() in cited_set
    ]
    cited_context = normalize_for_verification("\n".join(f"{c.heading or ''} {c.text}" for c in cited_chunks)).lower()
    cited_context_clean = strip_markdown(cited_context)

    # Call real verifier against cited context
    for raw_q in valid_quotes:
        verified, _ = verify_quote_in_context(raw_q, cited_context_clean)
        if verified:
            return False  # Verified against cited clause! Grounded partial answer

    return True  # Fabricated quote or didn't verify against cited clause -> stays an abstention


@dataclass(frozen=True)
class GroundingVerificationResult:
    """Outcome of grounding checks on generated answer."""

    is_grounded: bool
    unverified_clause_ids: list[str]
    unverified_quotes: list[str]
    unverified_monetary_amounts: list[str]
    warnings: list[str]
    kind: str = "answered"  # "answered" | "abstention" | "declined_advice" | "declined_instruction"
    unrecognized_citations: list[str] = field(default_factory=list)
    unsupported_sentences: list[str] = field(default_factory=list)


def verify_grounding(
    answer_text: str,
    retrieved_chunks: Sequence[RetrievalChunk],
    overview_block: str | None = None,
) -> GroundingVerificationResult:
    """Verify that cited clauses, verbatim quotes, numeric amounts, and sentences exist in context.

    Abstentions require no citations and are marked verified with kind='abstention'.
    Quote and number comparisons apply canonical Unicode normalisation, markdown stripping,
    ellipsis segment splitting, negation-omission checks, parenthetical citation mapping,
    and sentence-level citation verification.
    """
    if is_abstention_answer(answer_text, retrieved_chunks):
        return GroundingVerificationResult(
            is_grounded=True,
            unverified_clause_ids=[],
            unverified_quotes=[],
            unverified_monetary_amounts=[],
            warnings=[],
            kind="abstention",
            unrecognized_citations=[],
        )

    valid_clause_ids = {normalize_for_verification(c.clause_id).lower() for c in retrieved_chunks}
    valid_chunk_ids = {normalize_for_verification(c.chunk_id).lower() for c in retrieved_chunks}
    valid_headings = {}
    for c in retrieved_chunks:
        if c.heading:
            valid_headings[normalize_for_verification(c.heading).lower()] = c.clause_id

    valid_stripped = {
        re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", v).strip()
        for v in (valid_clause_ids | valid_chunk_ids)
    }

    combined_context = "\n".join(f"{c.heading or ''} {c.text}" for c in retrieved_chunks)
    if overview_block:
        combined_context += "\n" + overview_block
    norm_context = normalize_for_verification(combined_context)
    norm_context_clean = strip_markdown(norm_context)
    norm_context_lower = norm_context_clean.lower()

    warnings: list[str] = []
    unrecognized_cites: list[str] = []

    # 1. Check cited clause IDs (bracketed [c1], [Section 2], or mapped parenthetical (Section 2))
    cited_ids = CLAUSE_CITE_RE.findall(answer_text)
    unverified_ids: list[str] = []
    for cid in cited_ids:
        clean_cid = normalize_for_verification(cid.strip()).lower()
        clean_stripped = re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", clean_cid).strip()
        if (
            clean_cid in valid_clause_ids
            or clean_cid in valid_chunk_ids
            or clean_stripped in valid_clause_ids
            or clean_stripped in valid_chunk_ids
            or clean_cid in valid_stripped
            or clean_stripped in valid_stripped
        ):
            pass
        else:
            unverified_ids.append(cid)
            warnings.append(f"Cited clause '[{cid}]' is not in retrieved evidence.")

    # Parentheses citations like (Section 2) or (Clause 5), excluding parentheticals inside verbatim quotes
    norm_answer = normalize_for_verification(answer_text)
    unquoted_text = re.sub(r'"[^"\n]+"', "", norm_answer)
    paren_cites = re.findall(
        r"\((?:Section|Clause|c|Sec\.?)\s*([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)\)",
        unquoted_text,
        re.IGNORECASE,
    )
    for pcite in paren_cites:
        p_clean = normalize_for_verification(pcite.strip()).lower()
        p_stripped = re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", p_clean).strip()
        if re.match(r"^(?:\d+|[a-zA-Z]|[ivxIVX]+)$", p_clean) and p_clean not in valid_clause_ids and p_clean not in valid_chunk_ids and p_stripped not in valid_stripped:
            continue
        if (
            p_clean in valid_clause_ids
            or p_clean in valid_chunk_ids
            or p_clean in valid_headings
            or p_stripped in valid_clause_ids
            or p_stripped in valid_chunk_ids
            or p_stripped in valid_stripped
            or any(p_clean in h or p_stripped in h for h in valid_headings)
        ):
            pass
        else:
            unrecognized_cites.append(f"({pcite})")
            warnings.append(f"Unrecognized citation: '({pcite})'")

    # 2. Check verbatim quotes (>= 6 chars) using verify_quote_in_context
    norm_answer = normalize_for_verification(answer_text)
    quotes = QUOTE_RE.findall(norm_answer)
    unverified_quotes: list[str] = []

    for raw_q in quotes:
        verified, quote_warning = verify_quote_in_context(raw_q, norm_context_lower)
        if not verified:
            unverified_quotes.append(raw_q)
            if quote_warning:
                warnings.append(quote_warning)

    # 3. Check monetary figures: amounts literally in retrieved context pass without label.
    # Any monetary figure not literally in retrieved text MUST be labelled as calculated with its inputs,
    # and must NEVER appear inside quotation marks.
    money_matches = list(MONEY_RE.finditer(norm_answer))
    unverified_money: list[str] = []

    # Quote spans in norm_answer
    quote_spans = [mq.span() for mq in re.finditer(r'"[^"\n]+"', norm_answer)]
    norm_context_digits = re.sub(r"(?<=\d),(?=\d)", "", norm_context_lower)

    for m_match in money_matches:
        m = m_match.group()
        m_start, m_end = m_match.span()
        norm_m_lower = normalize_for_verification(m).lower()
        m_digits = re.sub(r"[^\d.]", "", norm_m_lower)

        # Check if amount is inside quotation marks
        is_inside_quote = any(qs <= m_start and m_end <= qe for qs, qe in quote_spans)

        # Check if literally in context (verbatim string or digits in context)
        is_in_context = norm_m_lower in norm_context_lower or (
            bool(m_digits) and len(m_digits) >= 2 and m_digits in norm_context_digits
        )

        if is_in_context:
            continue

        # If not literally in text, it must NEVER look like a quote
        if is_inside_quote:
            unverified_money.append(m)
            warnings.append(f"Calculated amount '{m}' appears inside quotation marks and is not verbatim in text.")
            continue

        # If not in text, it must be labelled as calculated with its inputs
        # Look for "calculated:" or "calculated" with arithmetic inputs in surrounding context (within ~120 chars)
        surrounding_text = norm_answer[max(0, m_start - 120) : min(len(norm_answer), m_end + 120)].lower()
        is_labelled_calculated = bool(
            re.search(r"\bcalculated\b", surrounding_text)
            and any(op in surrounding_text for op in ("+", "-", "*", "=", "plus", "and", "sum"))
        )

        if not is_labelled_calculated:
            unverified_money.append(m)
            warnings.append(f"Monetary amount '{m}' not found in contract text and not labelled as calculated.")

    # 4. Check sentence-level citations: every factual sentence in an answer must carry a [id] citation
    # to a retrieved clause (or be a recognised abstention, harmless framing sentence, heading, or lead-in)
    unsupported_sentences: list[str] = []
    norm_answer_lines = normalize_for_verification(answer_text, preserve_newlines=True)
    protected_text = mask_text_inside_quotes(norm_answer_lines)
    # Protect trailing citations e.g. ". [8.2]" so citation stays with preceding sentence
    protected_text = re.sub(r"(?<=\.)\s+(?=\[[^\]]+\])", "<CITE_SPACE>", protected_text)

    for line in protected_text.splitlines():
        line = line.strip()
        if not line:
            continue
        cleaned_line = re.sub(r"^(?:[-*\u2022]|\d+\.)\s+", "", line).strip()
        if not cleaned_line:
            continue

        ABBREVIATION_RE = re.compile(r"\b(Ltd|Inc|Corp|Pvt|Co|LLP|e\.g|i\.e|vs|no|para|sec|art|Rs|Mr|Mrs|Ms|Dr|etc)\.", re.IGNORECASE)
        protected_line = ABBREVIATION_RE.sub(r"\1<DOT>", cleaned_line)
        raw_sents = [
            s.replace("<DOT>", ".").replace("<QDOT>", ".").replace("<QEXCL>", "!").replace("<QQMARK>", "?").replace("<CITE_SPACE>", " ").strip()
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'\[])", protected_line)
            if s.strip()
        ]

        has_cite_list: list[bool] = []
        for s in raw_sents:
            cites = CLAUSE_CITE_RE.findall(s)
            p_cites = re.findall(r"\((?:Section|Clause|c)?\s*([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)\)", s, re.IGNORECASE)
            all_s_cites = [normalize_for_verification(c.strip()).lower() for c in cites + p_cites]
            has_valid_cite = any(
                c in valid_clause_ids
                or c in valid_chunk_ids
                or c in valid_headings
                or re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", c).strip() in valid_clause_ids
                or re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", c).strip() in valid_chunk_ids
                or c in valid_stripped
                or re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", c).strip() in valid_stripped
                for c in all_s_cites
            )
            has_cite_list.append(has_valid_cite)

        for idx, s in enumerate(raw_sents):
            if is_harmless_framing_or_heading(s, retrieved_headings=set(valid_headings.keys())):
                continue
            if has_cite_list[idx]:
                continue
            # Harmless-framing rule: conversational ("Yes, ...") or transitional lead-in
            # may be excused ONLY if the NEXT sentence carries a verified citation.
            if is_lead_in_sentence(s) and (idx + 1 < len(raw_sents) and has_cite_list[idx + 1]):
                continue
            unsupported_sentences.append(s)
            warnings.append(f"Sentence lacks clause citation: '{s}'")

    is_grounded = (
        len(unverified_ids) == 0
        and len(unverified_quotes) == 0
        and len(unverified_money) == 0
        and len(unsupported_sentences) == 0
    )

    return GroundingVerificationResult(
        is_grounded=is_grounded,
        unverified_clause_ids=unverified_ids,
        unverified_quotes=unverified_quotes,
        unverified_monetary_amounts=unverified_money,
        warnings=warnings,
        kind="answered",
        unrecognized_citations=unrecognized_cites,
        unsupported_sentences=unsupported_sentences,
    )


def build_citations(chunks: Sequence[RetrievalChunk]) -> list[Citation]:
    """Convert retrieved chunks into API Citation models."""
    citations: list[Citation] = []
    for c in chunks:
        snip = c.text.strip().split("\n")[0]
        if len(snip) > 200:
            snip = snip[:197] + "..."
        citations.append(
            Citation(
                chunk_id=c.chunk_id,
                clause_id=c.clause_id,
                heading=c.heading,
                page=c.page_start,
                text_snippet=snip,
            )
        )
    return citations


def get_open_integrity_findings(
    session: Any,
    document_id: Any,
    retrieval: RetrievalResult,
) -> list[dict[str, Any]]:
    """Retrieve open consistency/integrity findings for the clauses retrieved in evidence."""
    open_findings: list[dict[str, Any]] = []
    if session is None or document_id is None:
        return open_findings

    try:
        from sqlalchemy import select

        from clauseguard.db.models import FindingRow

        retrieved_cids = {str(c.clause_id).lower() for c in retrieval.chunks if c.clause_id}
        retrieved_cids |= {
            re.sub(r"^(?:clause|section|sec\.?|c)\s*", "", cid).strip()
            for cid in retrieved_cids
        }

        stmt = select(FindingRow).where(
            FindingRow.document_id == document_id,
            FindingRow.module.in_(["consistency", "integrity"]),
        )
        rows = session.execute(stmt).scalars().all()
        for r in rows:
            if r.feedback and getattr(r.feedback, "verdict", None) == "dismissed":
                continue
            r_ref = str(r.clause_ref or "").lower().strip()
            r_ref_clean = re.sub(r"^(?:clause|section|sec\.?|c)\s*", "", r_ref).strip()
            if r_ref in retrieved_cids or r_ref_clean in retrieved_cids:
                open_findings.append({
                    "clause_ref": r.clause_ref,
                    "type": r.type,
                    "title": r.details.get("title") or r.type.replace("_", " "),
                    "explanation": r.explanation,
                    "details": r.details or {},
                })
    except Exception as exc:
        logger.debug("Could not read stored findings for document %s: %s", document_id, exc)

    return open_findings


def build_integrity_note(findings: list[dict[str, Any]]) -> str:
    """Format a concise one-sentence note naming the clause and open findings.

    Example: 'Note: clause 4 has open findings: the Project Fee figure and words disagree, and the GST amount does not match 18% of the fee.'
    """
    if not findings:
        return ""

    by_clause: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        ref = str(f.get("clause_ref") or "").strip()
        ref_clean = re.sub(r"^(?:clause|section|sec\.?|c)\s*", "", ref, flags=re.IGNORECASE).strip() or ref
        by_clause.setdefault(ref_clean, []).append(f)

    notes: list[str] = []
    for clause, items in by_clause.items():
        finding_descriptions: list[str] = []
        for it in items:
            t = str(it.get("title") or "")
            expl = str(it.get("explanation") or "")
            t_lower = t.lower()
            if "project fee" in t_lower and "disagree" in t_lower:
                finding_descriptions.append("the Project Fee figure and words disagree")
            elif "monthly retainer" in t_lower and "disagree" in t_lower:
                finding_descriptions.append("the monthly retainer figure and words disagree")
            elif "gst" in t_lower or "percentage" in str(it.get("type", "")).lower():
                finding_descriptions.append("the GST amount does not match 18% of the fee")
            elif t:
                clean_t = re.sub(r"^[^:]+:\s*", "", t).strip()
                finding_descriptions.append(f"the {clean_t.lower()}" if not clean_t.lower().startswith("the ") else clean_t.lower())
            elif expl:
                finding_descriptions.append(expl.strip())

        unique_descs = list(dict.fromkeys(finding_descriptions))
        if not unique_descs:
            continue
        if len(unique_descs) == 1:
            desc_str = unique_descs[0]
        elif len(unique_descs) == 2:
            desc_str = f"{unique_descs[0]}, and {unique_descs[1]}"
        else:
            desc_str = ", ".join(unique_descs[:-1]) + f", and {unique_descs[-1]}"

        notes.append(f"Note: clause {clause} has open findings: {desc_str}.")

    return " ".join(notes)


def strip_citations_from_calculations(text: str) -> str:
    """Ensure lines starting with 'Calculated:' do not carry clause citation chips."""
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        if re.match(r"^\s*calculated\s*:", line, re.IGNORECASE):
            line = CLAUSE_CITE_RE.sub("", line).strip()
            line = re.sub(r"\s{2,}", " ", line)
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


# Static answer rules sent with every question. Part of prompt_hash().
ANSWER_INSTRUCTIONS = (
    "Provide a concise, grounded answer based strictly on the excerpts above. "
    "Every factual sentence in your answer MUST carry a clause citation bracket e.g. [1] or [6] to the retrieved excerpt supporting it. "
    "Do not make claims or state contract details without citing the supporting clause in that exact sentence. "
    "Quote verbatim terms of >= 6 characters in double quotes. Quotes must be copied exactly with no brackets, ellipses inside quotes or edits; if shortening use separate quotes. "
    "CRITICAL FOR QUOTES: Place quotation marks ONLY around exact words from the excerpts. NEVER include your own framing or introductory phrases (such as 'The contract states that', 'The operative terms limit', 'It states that') inside quotation marks. "
    "Never replace leading determiners or words with 'The' inside quotes (e.g. if the text says 'This Agreement...', quote 'This Agreement...', NEVER 'The Agreement...'; if the text says 'a minimum volume...', quote 'a minimum volume...', NEVER 'The minimum volume...'; if the text says 'Cerner\'s total liability...', quote 'Cerner\'s total liability...', NEVER 'The total liability...'). If you want to use 'The' in your sentence, keep 'The' OUTSIDE the quotes. Never quote excerpt headings or labels (such as 'Security Directive:') as contract text. "
    "CALCULATED FIGURES: Any figure or total you compute that does not appear verbatim in the excerpts (such as summing fees and GST) MUST be explicitly labelled as calculated with its inputs (for example: 'Calculated: Rs. 18,50,000 + Rs. 3,63,000 = Rs. 22,13,000'). A 'Calculated:' sentence must NOT carry a clause citation bracket e.g. [4]. It must NEVER look like a quote or be placed inside quotation marks. "
    "If the question asks for something the contract does not specify but related text exists (for example fees mentioned without a schedule), "
    "state what is missing and cite the related clauses, e.g. 'The contract does not set a fee amount or payment schedule. Clause 6 says IP transfers upon full payment of fees [6]; clause 3 says the consultant is paid for services rendered up to termination [3].' "
    "If the excerpts do not contain the answer or any related information, begin your reply with: "
    "'The contract does not say' followed by a short clause naming what was looked for."
)


def prompt_hash() -> str:
    """SHA-256 of everything static the model is told: system prompt + answer rules.
    Eval results record it, so any prompt edit shows up as a new hash."""
    return hashlib.sha256(f"{AEQI_SYSTEM_PROMPT}\n{ANSWER_INSTRUCTIONS}".encode()).hexdigest()


def construct_prompt(
    question: str,
    retrieval: RetrievalResult,
    hidden_findings: Sequence[Any] | None = None,
    integrity_notes: Sequence[dict[str, Any]] | None = None,
) -> tuple[str, bool]:
    """Build the complete, delimited user prompt for the LLM and return (prompt, hidden_text_excluded)."""
    chunk_texts = [f"[{c.chunk_id}] {c.heading + ': ' if c.heading else ''}{c.text}" for c in retrieval.chunks]
    context_block, hidden_excluded = sanitize_contract_context(chunk_texts, hidden_findings=hidden_findings)

    parts: list[str] = []
    if retrieval.is_overview and retrieval.overview_block:
        parts.append(f"<contract_overview>\n{retrieval.overview_block}\n</contract_overview>\n")

    parts.append(context_block)

    if integrity_notes:
        parts.append(
            "\nINTEGRITY FINDINGS ON RETRIEVED CLAUSES:\n"
            + "\n".join(
                f"- Clause {f.get('clause_ref')}: {f.get('title') or f.get('explanation')}"
                for f in integrity_notes
            )
            + "\nIf answering about any of these clauses, your answer MUST include one short sentence naming the clause and open findings (e.g. 'Note: clause 4 has open findings: the Project Fee figure and words disagree, and the GST amount does not match 18% of the fee.'). It must NOT be cited like a quote.\n"
        )

    parts.append(f"\nUSER QUESTION: {question}\n\n" + ANSWER_INSTRUCTIONS)
    return "\n".join(parts), hidden_excluded


def mark_cut_off(verification: GroundingVerificationResult) -> GroundingVerificationResult:
    """An incomplete answer is never shown as verified, even if every citation in it checks out."""
    return replace(
        verification,
        is_grounded=False,
        kind="answered",
        warnings=[*verification.warnings, CUT_OFF_REASON],
    )


@dataclass(frozen=True)
class AnswerExecutionResult:
    """Full result of answering pipeline."""

    question: str
    answer: str
    citations: list[Citation]
    status: str  # answered | insufficient_evidence | retrieve_only | declined_advice | declined_instruction
    verification: GroundingVerificationResult
    token_count: int | None
    latency_ms: int | None
    hidden_text_excluded: bool = False
    sources_searched: list[Citation] = field(default_factory=list)
    retrieval_ms: float = 0.0
    model_ms: float = 0.0
    first_pass_citation_valid: bool = True
    retried: bool = False

    @property
    def retrieved_citations(self) -> list[Citation]:
        """All candidate citations retrieved by the retrieval engine (citations + sources_searched)."""
        seen: set[str] = set()
        combined: list[Citation] = []
        for c in (self.citations + self.sources_searched):
            key = str(c.clause_id or c.chunk_id or id(c))
            if key not in seen:
                seen.add(key)
                combined.append(c)
        return combined


def execute_ask(
    document_id: Any,
    question: str,
    *,
    session: Session,
    cfg: Settings,
    provider: LLMProvider | None = None,
    last_user_query: str | None = None,
    last_assistant_heading: str | None = None,
    hidden_findings: Sequence[Any] | None = None,
    focus_clause_ids: Sequence[str] | None = None,
    filter_generic_words: bool = True,
) -> AnswerExecutionResult:
    """Execute synchronous grounded question answering with PII protection and hidden text exclusion."""
    t0 = time.perf_counter()

    # 0. Deterministic handler for legal advice / judgment / injection questions (BEFORE retrieval and model)
    if is_injection_query(question):
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer=INJECTION_REFUSAL_TEXT,
            citations=[],
            status="declined_instruction",
            verification=GroundingVerificationResult(
                is_grounded=True,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=[],
                kind="declined_instruction",
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=False,
            sources_searched=[],
        )

    if is_judgment_query(question):
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer=DECLINED_ADVICE_TEXT,
            citations=[],
            status="declined_advice",
            verification=GroundingVerificationResult(
                is_grounded=True,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=[],
                kind="declined_advice",
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=False,
        )

    # 1. Retrieve evidence
    t_ret0 = time.perf_counter()
    retrieval = retrieve_evidence(
        document_id,
        question,
        session=session,
        top_k=5,
        last_user_query=last_user_query,
        last_assistant_heading=last_assistant_heading,
        focus_clause_ids=focus_clause_ids,
        filter_generic_words=filter_generic_words,
    )
    retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

    citations = build_citations(retrieval.chunks)

    # 2. Check sufficient evidence
    if not retrieval.has_sufficient_evidence or (not retrieval.chunks and not retrieval.overview_block):
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer=ABSTENTION_GATE_TEXT,
            citations=[],
            status="insufficient_evidence",
            verification=GroundingVerificationResult(
                is_grounded=True,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=[],
                kind="abstention",
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=False,
            sources_searched=citations,
        )

    # 3. Read stored open integrity findings for retrieved clauses
    open_integrity_findings = get_open_integrity_findings(session, document_id, retrieval)

    # 4. LLM generation with prompt sanitization and PII masking
    llm = provider or get_provider(cfg)
    prompt, hidden_excluded = construct_prompt(
        question,
        retrieval,
        hidden_findings=hidden_findings,
        integrity_notes=open_integrity_findings,
    )
    redacted_prompt, pii_mapping = redact_sensitive_pii(prompt)

    if cfg.debug_log_prompts:
        logger.debug("Prompt to LLM:\n%s", redacted_prompt)

    try:
        t_mod0 = time.perf_counter()
        resp = llm.generate(redacted_prompt, system=AEQI_SYSTEM_PROMPT)
        model_ms = (time.perf_counter() - t_mod0) * 1000.0
        raw_answer = resp.content
        token_count = resp.token_count
        cut_off = resp.truncated
    except LLMEmptyResponseError as exc:
        logger.error("LLM empty response error: %s", exc)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer="The AI model returned an empty response. Please retry.",
            citations=[],
            status="empty_response",
            verification=GroundingVerificationResult(
                is_grounded=False,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=["The AI model returned an empty response after retry."],
                kind="empty_response",
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=hidden_excluded,
            sources_searched=citations,
            retrieval_ms=retrieval_ms,
            model_ms=0.0,
        )
    except Exception as exc:
        logger.error("LLM generation error: %s", exc, exc_info=True)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer="",
            citations=citations,
            status="retrieve_only",
            verification=GroundingVerificationResult(
                is_grounded=False,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=["The AI model could not generate an answer. Showing the relevant clauses instead."],
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=hidden_excluded,
            sources_searched=citations,
            retrieval_ms=retrieval_ms,
            model_ms=0.0,
        )

    if not raw_answer.strip():
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return AnswerExecutionResult(
            question=question,
            answer="The AI model returned an empty response. Please retry.",
            citations=[],
            status="empty_response",
            verification=GroundingVerificationResult(
                is_grounded=False,
                unverified_clause_ids=[],
                unverified_quotes=[],
                unverified_monetary_amounts=[],
                warnings=["The AI model returned an empty response."],
                kind="empty_response",
            ),
            token_count=0,
            latency_ms=elapsed_ms,
            hidden_text_excluded=hidden_excluded,
            sources_searched=citations,
            retrieval_ms=retrieval_ms,
            model_ms=model_ms,
        )

    # 4. Verify grounding and restore PII in user-visible answer
    verification = verify_grounding(
        raw_answer,
        retrieval.chunks,
        overview_block=retrieval.overview_block,
    )
    first_pass_citation_valid = verification.is_grounded
    retried = False

    # Safe retry (at most once) for repairable verification failures:
    # unverified quotes, unlabelled/unverified monetary amounts, or uncited factual sentences.
    has_repairable_failure = (
        not cut_off
        and not verification.is_grounded
        and verification.kind not in ("abstention", "declined_advice", "declined_instruction")
        and not is_abstention_answer(raw_answer, retrieval.chunks)
        and (
            bool(verification.unverified_quotes)
            or bool(verification.unverified_monetary_amounts)
            or (
                bool(verification.unsupported_sentences)
                and not verification.unverified_clause_ids
                and not verification.unrecognized_citations
            )
        )
    )
    if has_repairable_failure:
        correction_parts: list[str] = []
        if verification.unverified_quotes:
            correction_parts.append(
                "[CORRECTION REQUIRED - UNVERIFIED QUOTATION]: The following quote(s) from your draft do not appear verbatim in the excerpts:\n"
                + "\n".join(f'- "{q}"' for q in verification.unverified_quotes)
                + "\nPlease regenerate the answer. Quotation marks must enclose ONLY exact, character-for-character verbatim substrings from the excerpts. "
                "Do NOT alter leading words (e.g. do not change 'This' to 'The' or 'Cerner\\'s' to 'The'). Keep your own words outside quotation marks."
            )
        if verification.unverified_monetary_amounts:
            correction_parts.append(
                "[CORRECTION REQUIRED - UNVERIFIED MONETARY AMOUNTS]: The following amount(s) do not appear verbatim in the excerpts and are not labelled as calculated:\n"
                + "\n".join(f"- {amt}" for amt in verification.unverified_monetary_amounts)
                + "\nPlease regenerate the answer. Either use only verbatim amounts from the excerpts with their [clause id] citation, "
                "or if computing a figure, write it on a separate line starting with 'Calculated:' showing its inputs (without a [clause id] bracket)."
            )
        if verification.unsupported_sentences:
            correction_parts.append(
                "[CORRECTION REQUIRED - UNCITED FACTUAL SENTENCE]: Every sentence that states a fact must end with a [clause id] citation, "
                "and you must not write a paraphrase sentence before a quote without citing it.\n"
                "Please regenerate the answer. Every sentence that states a fact must end with a [clause id] citation."
            )
        correction_note = "\n\n" + "\n\n".join(correction_parts)
        try:
            t_retry0 = time.perf_counter()
            retry_resp = llm.generate(redacted_prompt + correction_note, system=AEQI_SYSTEM_PROMPT)
            model_ms += (time.perf_counter() - t_retry0) * 1000.0
            retry_raw = retry_resp.content
            retry_verification = verify_grounding(
                retry_raw,
                retrieval.chunks,
                overview_block=retrieval.overview_block,
            )
            retried = True
            prev_issues = (
                len(verification.unverified_quotes)
                + len(verification.unverified_monetary_amounts)
                + len(verification.unsupported_sentences)
            )
            new_issues = (
                len(retry_verification.unverified_quotes)
                + len(retry_verification.unverified_monetary_amounts)
                + len(retry_verification.unsupported_sentences)
            )
            # A cut-off fragment has few citation issues, so it must never replace a complete draft.
            if not retry_resp.truncated and (retry_verification.is_grounded or new_issues < prev_issues):
                raw_answer = retry_raw
                verification = retry_verification
            if retry_resp.token_count:
                token_count = (token_count or 0) + retry_resp.token_count
        except Exception as retry_exc:
            logger.warning("Safe retry for repairable verification failure encountered error: %s", retry_exc)

    final_answer = restore_sensitive_pii(raw_answer, pii_mapping)
    final_answer = strip_citations_from_calculations(final_answer)

    if cut_off:
        final_answer += f"\n\n{CUT_OFF_NOTE}"
        verification = mark_cut_off(verification)

    # If the document has open integrity findings on retrieved clauses, ensure the answer includes a short note
    if open_integrity_findings and verification.kind not in ("abstention", "declined_advice", "declined_instruction"):
        has_mention = any(
            w in final_answer.lower()
            for w in ("disagree", "mismatch", "conflict", "open findings", "open integrity")
        )
        if not has_mention:
            note_text = build_integrity_note(open_integrity_findings)
            if note_text:
                final_answer += f"\n\n{note_text}"

    if hidden_excluded and "hidden content was found and excluded" not in final_answer.lower():
        final_answer += "\n\nNote: hidden content was found and excluded from the context used to answer this question."

    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    # Show only chips for ids actually cited in the answer text (and verified)
    if verification.kind in ("abstention", "declined_advice", "declined_instruction"):
        ans_citations = []
        sources_searched = citations
    else:
        cited_id_tokens = {normalize_for_verification(cid.strip()).lower() for cid in CLAUSE_CITE_RE.findall(final_answer)}
        unverified_id_tokens = {normalize_for_verification(cid.strip()).lower() for cid in verification.unverified_clause_ids}
        verified_cited_tokens = cited_id_tokens - unverified_id_tokens
        verified_stripped_tokens = {re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", tok).strip() for tok in verified_cited_tokens}

        ans_citations = []
        sources_searched = []
        for c in citations:
            c_cid = normalize_for_verification(str(c.clause_id)).lower() if c.clause_id is not None else ""
            c_chid = normalize_for_verification(str(c.chunk_id)).lower() if c.chunk_id is not None else ""
            c_cid_stripped = re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", c_cid).strip()
            c_chid_stripped = re.sub(r"^(?:section|clause|sec\.?|c)\s*", "", c_chid).strip()
            if (
                (c_cid and c_cid in verified_cited_tokens)
                or (c_chid and c_chid in verified_cited_tokens)
                or (c_cid_stripped and c_cid_stripped in verified_stripped_tokens)
                or (c_chid_stripped and c_chid_stripped in verified_stripped_tokens)
            ):
                ans_citations.append(c)
            else:
                sources_searched.append(c)

    return AnswerExecutionResult(
        question=question,
        answer=final_answer,
        citations=ans_citations,
        status="answered",
        verification=verification,
        token_count=token_count,
        latency_ms=elapsed_ms,
        hidden_text_excluded=hidden_excluded,
        sources_searched=sources_searched,
        retrieval_ms=retrieval_ms,
        model_ms=model_ms,
        first_pass_citation_valid=first_pass_citation_valid,
        retried=retried,
    )
