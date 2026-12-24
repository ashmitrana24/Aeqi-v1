"""Clause risk: rule checks for contract terms that commonly deserve a closer look.

This is separate from the integrity score in ``aggregate.py`` and is never merged with it.
Integrity asks "was this file altered or does it contradict itself?". Clause risk asks
"does the wording contain terms a lawyer would usually want to look at?". Neither is
legal advice.

Pure function:
    assess_clause_risk(clauses, segmentation_unreliable, needs_ocr) -> ClauseRiskSummary

Every rule has a measured precision in ``clause_risk_reliability.json``, or is marked
unmeasured. Only rules that meet the precision bar add to the score. The others are
listed as "Possible, check manually".
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

CLAUSE_RISK_VERSION = "1.0.0"
RELIABILITY_PATH = Path(__file__).with_name("clause_risk_reliability.json")

# A rule adds to the score only when its measured precision reaches this bar on enough hits.
MIN_PRECISION_TO_SCORE = 0.80
MIN_HITS_TO_SCORE = 15

SEVERITY_WEIGHTS = {"high": 30, "medium": 15}
HIGH_BAND_SCORE = 45
MEDIUM_BAND_SCORE = 15

MAX_SOURCES_PER_ITEM = 5
MAX_EVIDENCE_CHARS = 400

Severity = Literal["medium", "high"]


@dataclass(frozen=True)
class ClauseText:
    """The part of a parsed clause that the rules need."""

    clause_id: str
    text: str
    heading: str = ""
    page: int | None = None
    labels: frozenset[str] = field(default_factory=frozenset)


class ClauseRiskSource(BaseModel):
    clause_id: str
    page: int | None = None
    evidence: str


class ClauseRiskItem(BaseModel):
    """One flagged term, with everything needed to check it by hand."""

    rule: str
    title: str
    severity: Severity
    status: Literal["flagged", "possible"] = Field(
        description="flagged: adds to the score. possible: check manually, does not add to the score"
    )
    why_it_matters: str
    what_to_check: str
    party: str | None = Field(default=None, description="The party named in the wording, when the rule depends on one")
    sources: list[ClauseRiskSource] = Field(default_factory=list)
    occurrences: int = Field(default=1, ge=1)
    measured_precision: float | None = Field(
        default=None, description="Share of this rule's hits that were correct when measured; null if unmeasured"
    )
    measured_on: int | None = Field(default=None, description="Number of hits the precision was measured on")


class ClauseRiskSummary(BaseModel):
    """Clause risk block. Separate from the integrity score."""

    status: Literal["assessed", "not_assessed"]
    score: int | None = Field(default=None, ge=0, le=100, description="Null when the contract could not be assessed")
    band: Literal["low", "medium", "high"] | None = None
    headline: str
    items: list[ClauseRiskItem] = Field(default_factory=list)
    checks_run: list[str] = Field(default_factory=list)
    checks_skipped: dict[str, str] = Field(default_factory=dict, description="Rule name to the reason it did not run")
    disclaimer: str = (
        "Automated wording checks, not legal advice. A term that is not listed may still be risky. "
        "A lawyer should confirm anything you plan to rely on."
    )
    version: str = CLAUSE_RISK_VERSION


@dataclass(frozen=True)
class _Hit:
    clause: ClauseText | None
    evidence: str
    party: str | None = None  # normalised, for comparing sides
    party_as_written: str | None = None


# -----------------------------------------------------------------------------
# Shared wording helpers
# -----------------------------------------------------------------------------
_MUTUAL = r"(?:either|each|any|both|neither|no|every|the\s+other)\s+(?:of\s+the\s+)?part(?:y|ies)|the\s+parties|(?:either|each)\s+of\s+(?:us|them)"
_NAME_WORD = r"[A-Z][\w&'’-]*(?:\.[a-z]{2,}\b)?"
_ACTOR = rf"(?P<actor>(?i:{_MUTUAL})|(?:(?:[Tt]he|THE)\s+)?{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,3}})"
_SENTENCE_END = re.compile(r"(?<=[.;])\s+(?=[A-Z(\"“])")
_LEAD_WORDS = re.compile(
    r"^(?:the|a|an|this|if|in|on|upon|and|or|but|provided|however|notwithstanding|further|thereafter|"
    r"additionally|furthermore|indemnification|indemnity|termination|by|convenience|for|general|mutual|obligations?)\s+",
    re.IGNORECASE,
)
_ROLE_WORDS = {"party", "parties", "indemnifying", "indemnitor", "indemnitors", "indemnified"}
_NOT_A_PARTY = {
    "it", "they", "this", "that", "which", "such", "section", "article", "agreement", "there", "nothing",
    "court", "arbitrator", "committee", "all", "these", "either", "neither", "he", "she", "who",
}


def _flat(text: str) -> str:
    return " ".join(text.split())


def _sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_END.split(_flat(text)) if s]


def _shorten(text: str, around: int = 0) -> str:
    """Cut a long sentence to a readable quote that still contains the matched wording."""
    if len(text) <= MAX_EVIDENCE_CHARS:
        return text
    start = max(0, min(around - 60, len(text) - MAX_EVIDENCE_CHARS))
    end = start + MAX_EVIDENCE_CHARS - 2
    return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")


def _normalise_party(raw: str) -> str | None:
    """Return a comparable party name, "*mutual*" for both sides, or None if it is not a party."""
    name = _flat(raw)
    if re.fullmatch(_MUTUAL, name, re.IGNORECASE) or re.match(r"(?:each|either|both|any)\b", name, re.IGNORECASE):
        return "*mutual*"
    previous = None
    while previous != name:
        previous = name
        name = _LEAD_WORDS.sub("", name)
    name = re.sub(r"['’]s?$", "", name).strip().lower()
    words = name.split()
    if not words or words[0] in _NOT_A_PARTY or words[-1] in _NOT_A_PARTY:
        return None
    if _ROLE_WORDS & set(words):
        return "*mutual*"  # "the Indemnifying Party" can be either side
    return name


def _as_written(raw: str, party: str) -> str | None:
    """The party name as the contract spells it, without a heading word picked up before it."""
    if party == "*mutual*":
        return None
    words = _flat(raw).split()[-len(party.split()):]
    if len(words) > 1 and words[-1] in words[:-1]:  # "EMV Liability EMV shall ..."
        words = words[-1:]
    return re.sub(r"['’]s?$", "", " ".join(words))


def _only_party(hits: Iterable[_Hit]) -> list[_Hit]:
    """Keep the hits only when a single named party holds the right or carries the duty."""
    hits = list(hits)
    parties = {h.party for h in hits}
    return hits if len(parties) == 1 and "*mutual*" not in parties else []


# -----------------------------------------------------------------------------
# Termination for convenience held by one side
# -----------------------------------------------------------------------------
_CONTRACT = r"(?i:this|the)\s+(?:[A-Z]\w+\s+)?(?i:agreement|contract|lease|license)"
_MAY = r"(?i:may|can|shall\s+have\s+the\s+(?:\w+\s+)?right\s+to|has\s+the\s+(?:\w+\s+)?right\s+to|(?:shall\s+be|is)\s+entitled\s+to|reserves\s+the\s+right\s+to)"
_TERMINATE_ACTIVE = re.compile(rf"{_ACTOR},?\s+{_MAY}\s+(?P<mid>[^.;]{{0,70}}?)\b(?i:terminate|cancel)\s+{_CONTRACT}(?P<tail>[^.;]{{0,160}})")
_TERMINATE_PASSIVE = re.compile(rf"{_CONTRACT}\s+(?i:may\s+be\s+(?:terminated|cancell?ed))(?P<mid>[^.;]{{0,60}}?)\s+(?i:by)\s+{_ACTOR}(?P<tail>[^.;]{{0,160}})")
_CONVENIENCE = re.compile(
    r"\b(?:for\s+(?:its\s+|their\s+)?(?:own\s+)?convenience|(?:with\s+or\s+)?without\s+cause|for\s+any\s+(?:or\s+no\s+)?reason|"
    r"(?:up)?on\s+(?:[^,.;]{0,40}\s)?(?:days?|months?|years?)['’]?\s+[^.;]{0,30}notice|(?:by|up?on)\s+(?:giving|providing)\b[^.;]{0,60}notice|for\s+no\s+reason|without\s+(?:any\s+|giving\s+(?:any\s+)?)?reason|at\s+any\s+time)\b", re.IGNORECASE)
_CONDITION = re.compile(
    r"\b(?:if|in\s+the\s+event|in\s+case|when|where|should|following|after|because|due\s+to|breach\w*|default\w*|insolven\w*|bankrupt\w*|"
    r"fail\w*|until|unless|(?:up)?on\s+(?:the\s+)?(?:occurrence|happening)|change\s+(?:of|in)\s+control)\b", re.IGNORECASE)
_LEADING_CONDITION = re.compile(r"\b(?:if|in\s+the\s+event|in\s+case|should|where|when|upon|following|after)\b", re.IGNORECASE)
_EITHER_LIST = re.compile(r"\b(?:either|both)\b|\band\s+[A-Z]|\bor\s+(?:by\s+)?(?:the\s+)?[A-Z]|\bmutual", re.ASCII)


def _termination_hits(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    for clause in clauses:
        for sentence in _sentences(clause.text):
            for pattern in (_TERMINATE_ACTIVE, _TERMINATE_PASSIVE):
                for m in pattern.finditer(sentence):
                    span = f"{m.group('mid')} {m.group('tail')}"
                    if not _CONVENIENCE.search(span) or _CONDITION.search(span):
                        continue
                    if _LEADING_CONDITION.search(sentence[:m.start()]):
                        continue
                    lead = sentence[max(0, m.start() - 25):m.start()]
                    if _EITHER_LIST.search(lead + " ") or re.search(r"\b(?:or|and)\s*$", lead):
                        party = "*mutual*"
                    else:
                        party = _normalise_party(m.group("actor"))
                    if pattern is _TERMINATE_PASSIVE and re.match(r"\s*,?\s*(?:or|and)\s+(?:by\s+)?(?:the\s+)?[A-Z]", m.group("tail")):
                        party = "*mutual*"
                    if party:
                        hits.append(_Hit(clause, _shorten(sentence, m.start()), party, _as_written(m.group("actor"), party)))
    return hits


def _one_sided_termination(clauses: list[ClauseText]) -> list[_Hit]:
    return _only_party(_termination_hits(clauses))


# -----------------------------------------------------------------------------
# Indemnity given by one side
# -----------------------------------------------------------------------------
_INDEMNIFY = re.compile(
    rf"{_ACTOR},?\s+(?:(?i:hereby|also|further)\s+)?(?i:shall|will|must|agrees?\s+to|hereby\s+agrees?\s+to|undertakes?\s+to|covenants?\s+(?:and\s+agrees?\s+)?to|hereby|indemnifies)"
    r"\s+(?P<mid>[^.;]{0,90}?)\b(?i:indemnif(?:y|ies))\b")
_INDEMNITY_WORD = re.compile(r"\bindemnif(?:y|ies)\b", re.IGNORECASE)
_INDEMNITY_NEGATED = re.compile(r"\b(?:not|no\s+obligation)\b", re.IGNORECASE)


def _one_sided_indemnity(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    unattributed = 0
    for clause in clauses:
        for sentence in _sentences(clause.text):
            if not _INDEMNITY_WORD.search(sentence):
                continue
            matched = False
            for m in _INDEMNIFY.finditer(sentence):
                if _INDEMNITY_NEGATED.search(m.group("mid")):
                    continue
                party = _normalise_party(m.group("actor"))
                if re.search(r"\b(?:and|or)\s*$", sentence[:m.start()]):
                    party = "*mutual*"  # "Company and Supplier agree to indemnify each other"
                if party:
                    hits.append(_Hit(clause, _shorten(sentence, m.start()), party, _as_written(m.group("actor"), party)))
                    matched = True
            unattributed += not matched
    # If some promise to indemnify could not be tied to a party, the duty may be mutual.
    return [] if unattributed else _only_party(hits)


# -----------------------------------------------------------------------------
# Automatic renewal
# -----------------------------------------------------------------------------
# An earlier rule claimed "no opt-out found". It was wrong on all 5 of its measured hits,
# so this one states only the fact and asks the reader to find the deadline.
_AUTO_RENEW = re.compile(
    r"\b(?:agreement|contract|term|lease|license)\b[^.;]{0,120}?\b(?:automatically\s+(?:be\s+)?(?:renew|extend)(?:s|ed)?|"
    r"(?:renew|extend)(?:s|ed)?\s+automatically)\b", re.IGNORECASE)
_NOT_RENEW = re.compile(r"\bnot\s+(?:be\s+)?automatically|\bno\s+automatic", re.IGNORECASE)
_OTHER_EXTENSION = re.compile(r"\b(?:force\s+majeure|delay|cure\s+period|tolled)\b", re.IGNORECASE)


def _auto_renewal(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    for clause in clauses:
        for sentence in _sentences(clause.text):
            m = _AUTO_RENEW.search(sentence)
            if m and not _NOT_RENEW.search(sentence) and not _OTHER_EXTENSION.search(sentence):
                hits.append(_Hit(clause, _shorten(sentence, m.start())))
    return hits


# -----------------------------------------------------------------------------
# Broad non-compete
# -----------------------------------------------------------------------------
_RESTRAINT = re.compile(
    r"\b(?:shall|will|may|agrees?|covenants?|undertakes?)\b[^.;]{0,120}?\b(?:not|neither|nor|refrain)\b[^.;]{0,200}?"
    r"\b(?:compete|competes|competing|competitive|in\s+competition)\b|"
    r"\bneither\b[^.;]{0,80}\b(?:shall|will)\b[^.;]{0,200}?\b(?:compete|competing|competitive|in\s+competition)\b",
    re.IGNORECASE)
_NOT_A_RESTRAINT = re.compile(r"\b(?:covenant\s+not\s+to\s+compete\s+in|hereby\s+grants?|disclose|competitive\s+(?:pric|bid)\w*|confidential\w*)\b", re.IGNORECASE)
_WORLDWIDE = re.compile(r"\b(?:anywhere\s+in\s+the\s+world|world-?wide|throughout\s+the\s+(?:world|universe)|in\s+any\s+(?:country|jurisdiction)\s+in\s+the\s+world)\b", re.IGNORECASE)
_NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "twelve": 12, "eighteen": 18, "twenty-four": 24, "thirty-six": 36, "sixty": 60}
_DURATION = re.compile(rf"\b(\d{{1,3}}|{'|'.join(_NUMBER)})\s*(?:\(\s*\d+\s*\)\s*)?[-\s]?(year|month)s?\b", re.IGNORECASE)
_AFTER_END = re.compile(r"\b(?:after|following|from|subsequent\s+to|upon)\b[^.;]{0,60}\b(?:terminat\w+|expir\w+|end)\b", re.IGNORECASE)
_LONG_NON_COMPETE_MONTHS = 24


def _broad_non_compete(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    for clause in clauses:
        for sentence in _sentences(clause.text):
            if not _RESTRAINT.search(sentence) or _NOT_A_RESTRAINT.search(sentence):
                continue
            months = [
                (int(n) if n.isdigit() else _NUMBER[n.lower()]) * (12 if unit.lower() == "year" else 1)
                for n, unit in _DURATION.findall(sentence)
            ]
            long_tail = bool(_AFTER_END.search(sentence)) and any(m > _LONG_NON_COMPETE_MONTHS for m in months)
            if long_tail or _WORLDWIDE.search(sentence):
                hits.append(_Hit(clause, _shorten(sentence)))
    return hits


# -----------------------------------------------------------------------------
# One side can change the terms
# -----------------------------------------------------------------------------
_AMEND = re.compile(
    rf"{_ACTOR},?\s+(?i:may|reserves\s+the\s+(?:sole\s+)?right\s+to|(?:shall\s+have|has)\s+the\s+(?:sole\s+)?right\s+to)\s+(?P<mid>[^.;]{{0,80}}?)"
    r"\b(?i:amend|modify|change|revise|increase|adjust|supplement|vary)\b(?P<object>[^.;]{0,90}?)"
    r"\b(?i:agreement|terms(?:\s+and\s+conditions)?|prices?|pricing|price\s+list|fees?|rates?|polic(?:y|ies)|royalt(?:y|ies))\b(?P<tail>[^.;]{0,160})")
_AT_WILL = re.compile(r"\b(?:at\s+any\s+time|from\s+time\s+to\s+time|(?:sole|absolute)\s+(?:and\s+absolute\s+)?discretion|without\s+(?:the\s+)?(?:prior\s+)?(?:written\s+)?(?:consent|approval|notice))\b", re.IGNORECASE)
_AGREED = re.compile(r"\b(?:mutual\w*|by\s+(?:written\s+)?agreement|written\s+(?:agreement|consent)\s+(?:of|signed)|with\s+the\s+(?:prior\s+)?(?:written\s+)?consent|its\s+own|resale|insurance|work\s+plan)\b", re.IGNORECASE)


def _unilateral_amendment(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    for clause in clauses:
        for sentence in _sentences(clause.text):
            for m in _AMEND.finditer(sentence):
                span = " ".join((m.group("mid"), m.group("object"), m.group("tail")))
                if not _AT_WILL.search(span) or _AGREED.search(span) or re.search(r"\bnot\b", m.group("mid"), re.IGNORECASE):
                    continue
                party = _normalise_party(m.group("actor"))
                if party and party != "*mutual*":
                    hits.append(_Hit(clause, _shorten(sentence, m.start()), party, _as_written(m.group("actor"), party)))
                    break
    return hits


# -----------------------------------------------------------------------------
# Liability limits
# -----------------------------------------------------------------------------
_LIABILITY_LIMIT = re.compile(
    r"\bliab(?:le|ility)\b[^.;]{0,220}?\b(?:exceed|limited\s+to|capped|in\s+excess\s+of)\b|"
    r"\b(?:in\s+no\s+event|under\s+no\s+circumstances|neither\s+party|not)\b[^.;]{0,160}?\bliable\b[^.;]{0,220}?\b(?:special|indirect|incidental|consequential|punitive|exemplary|lost\s+profits|loss\s+of\s+profits?)\b|"
    r"\blimitations?\s+(?:of|on)\s+(?:liability|damages|remed(?:y|ies))\b|\b(?:maximum|aggregate|total|cumulative|entire)\s+liability\b|"
    r"\b(?:special|indirect|incidental|consequential|punitive)\b[^.;]{0,60}\bdamages\b|\bsole\s+and\s+exclusive\s+remed", re.IGNORECASE)
_CARVE_OUT = re.compile(
    r"\b(?:except\s+(?:for|with\s+(?:respect|regard)\s+to|as\s+to|in\s+(?:the\s+)?(?:case|event)|under|to\s+the\s+extent|where)|"
    r"with\s+the\s+exception\s+of|(?:limitations?|exclusions?|section|foregoing|paragraph)\b[^.;]{0,60}\b(?:shall|will|does|do)\s+not\s+(?:apply|limit)|"
    r"(?:neither|no)\s+party\s+(?:excludes|limits)|not\s+be\s+construed\s+to\s+limit)\b", re.IGNORECASE)
_LIMITING_SENTENCE = re.compile(
    r"\b(?:in\s+no\s+event|under\s+no\s+circumstances|(?:neither|no)\s+party|(?:not|shall)\s+exceed|exceed|limitations?|not\s+be\s+liable|limited\s+to\s+(?:the|direct|actual))\b", re.IGNORECASE)
_DISCLAIMS_WARRANTY = re.compile(r"\bwarrant(?:y|ies)\b", re.IGNORECASE)
_UNLIMITED = re.compile(r"\b(?:unlimited\s+liability(?!\s+compan)|liability[^.;]{0,50}\b(?:shall|will)\s+be\s+unlimited|no\s+limit(?:ation)?\s+(?:on|of|to)\s+(?:its\s+)?liability)\b", re.IGNORECASE)


def _liability_outside_cap(clauses: list[ClauseText]) -> list[_Hit]:
    hits: list[_Hit] = []
    for clause in clauses:
        in_limit_clause = bool(_LIABILITY_LIMIT.search(_flat(clause.text)))
        for sentence in _sentences(clause.text):
            stated = _UNLIMITED.search(sentence)
            carved = (
                in_limit_clause
                and _CARVE_OUT.search(sentence)
                and re.search(r"\bliab(?:le|ility)\b|\bdamages\b", sentence, re.IGNORECASE)
                and not _DISCLAIMS_WARRANTY.search(sentence)
                and _LIMITING_SENTENCE.search(sentence)
            )
            if stated or carved:
                hits.append(_Hit(clause, _shorten(sentence)))
    return hits


def _no_liability_cap(clauses: list[ClauseText]) -> list[_Hit]:
    for clause in clauses:
        if "cap_on_liability" in clause.labels or _LIABILITY_LIMIT.search(_flat(f"{clause.heading}. {clause.text}")):
            return []
    return [_Hit(None, "No wording that limits liability was found in the clauses Aeqi could read.")]


# -----------------------------------------------------------------------------
# Rule table
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class ClauseRiskRule:
    name: str
    title: str
    severity: Severity
    why_it_matters: str
    what_to_check: str
    find: Callable[[list[ClauseText]], list[_Hit]]
    needs_whole_document: bool = False  # concludes something from wording that is absent


RULES: tuple[ClauseRiskRule, ...] = (
    ClauseRiskRule(
        "no_liability_cap", "No liability limit found", "high",
        "Without a limit, a party's exposure if something goes wrong may be open-ended.",
        "Look for a limitation of liability in schedules, order forms or a linked master agreement.",
        _no_liability_cap, needs_whole_document=True),
    ClauseRiskRule(
        "liability_outside_cap", "Some liability falls outside the limit", "medium",
        "Claims listed as exceptions are not limited, even when the contract states a cap.",
        "Read the list of exceptions and check which party is more likely to face those claims.",
        _liability_outside_cap),
    ClauseRiskRule(
        "one_sided_indemnity", "Only one party gives an indemnity", "high",
        "The indemnifying party covers the other side's losses and gets no matching protection.",
        "Check whether the other party should give an indemnity too, and whether this one is limited.",
        _one_sided_indemnity, needs_whole_document=True),
    ClauseRiskRule(
        "one_sided_termination", "Only one party can end the contract without cause", "high",
        "One side can walk away at will while the other stays bound.",
        "Check whether the other party has a similar right, and what notice or payment applies.",
        _one_sided_termination, needs_whole_document=True),
    ClauseRiskRule(
        "auto_renewal", "Renews automatically", "medium",
        "The contract continues for another term unless someone acts in time.",
        "Find the deadline and method for stopping the next renewal, and put the date in a calendar.",
        _auto_renewal),
    ClauseRiskRule(
        "broad_non_compete", "Broad non-compete", "high",
        "A restriction that is worldwide or lasts more than two years after the contract ends can block normal business.",
        "Check the activities, places and time covered. Enforceability varies by jurisdiction.",
        _broad_non_compete),
    ClauseRiskRule(
        "unilateral_amendment", "One party can change terms or prices on its own", "medium",
        "Prices or terms may change after signing without the other party's agreement.",
        "Check for a notice period, a limit on changes, or a right to leave if terms change.",
        _unilateral_amendment),
)


@lru_cache(maxsize=1)
def load_reliability() -> dict[str, dict]:
    """Measured precision per rule. A missing file means every rule is unmeasured."""
    if not RELIABILITY_PATH.exists():
        return {}
    return json.loads(RELIABILITY_PATH.read_text(encoding="utf-8"))["rules"]


def _can_score(measured: dict | None) -> bool:
    return bool(measured) and measured["precision"] >= MIN_PRECISION_TO_SCORE and measured["hits"] >= MIN_HITS_TO_SCORE


def _headline(items: list[ClauseRiskItem]) -> str:
    flagged = sum(i.status == "flagged" for i in items)
    possible = len(items) - flagged
    parts = []
    if flagged:
        parts.append(f"{flagged} term{'s' if flagged != 1 else ''} to review")
    if possible:
        parts.append(f"{possible} possible term{'s' if possible != 1 else ''} to check manually")
    if not parts:
        return "None of the terms Aeqi checks for were found. This does not mean the contract is safe."
    return " and ".join(parts) + "."


def assess_clause_risk(
    clauses: Iterable[ClauseText],
    *,
    segmentation_unreliable: bool = False,
    needs_ocr: bool = False,
    reliability: dict[str, dict] | None = None,
) -> ClauseRiskSummary:
    """Run every clause risk rule and build the summary block."""
    clauses = [c for c in clauses if c.text.strip()]
    if needs_ocr or not clauses:
        return ClauseRiskSummary(
            status="not_assessed",
            headline="The contract text could not be read, so its terms were not checked.",
            checks_skipped={r.name: "text_not_readable" for r in RULES},
        )
    reliability = load_reliability() if reliability is None else reliability

    items: list[ClauseRiskItem] = []
    run: list[str] = []
    skipped: dict[str, str] = {}
    score = 0
    for rule in RULES:
        if rule.needs_whole_document and segmentation_unreliable:
            skipped[rule.name] = "clause_boundaries_unreliable"
            continue
        run.append(rule.name)
        hits = rule.find(clauses)
        if not hits:
            continue
        measured = reliability.get(rule.name)
        flagged = _can_score(measured)
        if flagged:
            score += SEVERITY_WEIGHTS[rule.severity]
        items.append(ClauseRiskItem(
            rule=rule.name,
            title=rule.title,
            severity=rule.severity,
            status="flagged" if flagged else "possible",
            why_it_matters=rule.why_it_matters,
            what_to_check=rule.what_to_check,
            party=hits[0].party_as_written,
            sources=[
                ClauseRiskSource(clause_id=h.clause.clause_id, page=h.clause.page, evidence=h.evidence)
                for h in hits[:MAX_SOURCES_PER_ITEM] if h.clause is not None
            ],
            occurrences=len(hits),
            measured_precision=measured["precision"] if measured else None,
            measured_on=measured["hits"] if measured else None,
        ))

    score = min(100, score)
    items.sort(key=lambda i: (i.status != "flagged", i.severity != "high"))
    return ClauseRiskSummary(
        status="assessed",
        score=score,
        band="high" if score >= HIGH_BAND_SCORE else "medium" if score >= MEDIUM_BAND_SCORE else "low",
        headline=_headline(items),
        items=items,
        checks_run=run,
        checks_skipped=skipped,
    )
