"""Collect one document's stored results and write them out as the report HTML.

Everything here is read from the database or from fixed text. No language model is called,
so the same results always give the same report. Text taken from the contract or its file
name is untrusted and always goes through ``_t``.
"""

from __future__ import annotations

import html
import textwrap
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from clauseguard.clauses.taxonomy import get_label_definition
from clauseguard.config import Settings
from clauseguard.db.models import (
    AnalysisRun,
    Clause,
    ClauseLabelRow,
    Document,
    DocumentAttributeRow,
    FindingFeedbackRow,
    FindingRow,
)
from clauseguard.forensics.models import WORD_SOURCE_DETECTOR
from clauseguard.report.guidance import FINDINGS, TERMS, Guidance
from clauseguard.report.render import BODY, CELL_PADDING, render_pdf
from clauseguard.risk.aggregate import CoverageNote, RiskSummary, is_scored, score_by_type
from clauseguard.risk.catalog import get_finding_type_info
from clauseguard.risk.clause_risk import (
    HIGH_BAND_SCORE,
    MEDIUM_BAND_SCORE,
    SEVERITY_WEIGHTS,
    ClauseRiskItem,
    ClauseRiskSummary,
)

MAX_QUOTE_CHARS = 1200
SEVERITIES = ("critical", "high", "medium", "low")

SEVERITY_MEANING = {
    "critical": "Changes or contradicts something central, such as an amount. Resolve it before signing.",
    "high": "Could change what the contract means or whether the file can be trusted. Resolve it before signing.",
    "medium": "Unclear or inconsistent. Ask about it and get it corrected.",
    "low": "A small or uncertain point. Worth a glance. It adds nothing to the score.",
}

# (module, detector) -> (name, what the check does)
CHECKS: dict[tuple[str, str], tuple[str, str]] = {
    ("pdf_forensics", "incremental"): ("Edits after creation", "Compares earlier saved versions kept inside the PDF and reports what changed between them."),
    ("pdf_forensics", "text_hiding"): ("Hidden text", "Looks for text that is invisible, tiny, off the page, or covered by a box."),
    ("pdf_forensics", "metadata"): ("File dates and tools", "Checks the file's own dates and software names for contradictions."),
    ("pdf_forensics", "signatures"): ("Digital signatures", "Checks whether any digital signature still matches the file, and whether the file changed after signing."),
    ("pdf_forensics", "active_content"): ("Active content", "Looks for scripts, launch actions and annotations placed over the text."),
    ("pdf_forensics", WORD_SOURCE_DETECTOR): ("Word file contents", "Looks for tracked changes, comments and hidden text in the Word file."),
    ("consistency", "pairs"): ("Figures and words", "Compares amounts written in figures with the same amounts in words, and recalculates percentages."),
    ("consistency", "dates"): ("Dates", "Checks that start, end and term dates fit together."),
    ("consistency", "parties"): ("Party names", "Checks that each party is named the same way throughout."),
    ("consistency", "numbering"): ("Clause numbering", "Looks for repeated or missing clause numbers."),
    ("consistency", "references"): ("Cross-references", "Checks that each clause mentioned in the text exists."),
}


@dataclass(frozen=True)
class _Term:
    title: str
    labels: tuple[str, ...]
    meaning: str
    check: str


KEY_TERMS = {
    "governing_law_jurisdiction": _Term(
        "Governing law", ("governing_law",),
        "The law used to interpret the contract.",
        "Make sure you are comfortable with this law, and check separately where disputes are heard."),
    "termination_notice_days": _Term(
        "Termination notice", ("termination_for_convenience",),
        "How much warning is needed to end the contract.",
        "Check who may give this notice, in what form, and what is still owed afterwards."),
    "auto_renews": _Term(
        "Automatic renewal", ("auto_renewal", "renewal_term"),
        "Whether the contract continues by itself when its term ends.",
        "If it renews, put the last day to cancel in your calendar."),
    "renewal_term_months": _Term(
        "Renewal length", ("renewal_term",),
        "How long each renewal lasts.",
        "Check whether prices can change on renewal."),
    "non_renewal_notice_days": _Term(
        "Notice to stop renewal", ("notice_period_to_terminate_renewal",),
        "How long before the end you must say that you do not want to renew.",
        "Missing this date may commit you to another full term."),
    "liability_cap": _Term(
        "Liability limit", ("cap_on_liability",),
        "The most a party can be made to pay if something goes wrong.",
        "Check which party it protects and which losses fall outside it."),
    "non_compete_duration_months": _Term(
        "Non-compete length", ("non_compete",),
        "How long a party must stay out of competing business.",
        "Check the area and activities it covers. Whether it can be enforced depends on local law."),
    "payment_terms_days": _Term(
        "Payment time", ("payment_terms",),
        "How many days a party has to pay.",
        "Check what starts the clock: the invoice date, receipt, or acceptance of the work."),
}


@dataclass
class ReportData:
    document: Document
    risk: RiskSummary
    clause_risk: ClauseRiskSummary
    findings: list[FindingRow]
    feedback: dict[uuid.UUID, FindingFeedbackRow]
    clauses: list[Clause]
    labels: dict[str, list[str]]
    attributes: DocumentAttributeRow | None
    runs: list[AnalysisRun]
    settings: Settings
    created_at: datetime


def load_report_data(
    db: Session, document: Document, risk: RiskSummary, clause_risk: ClauseRiskSummary, cfg: Settings
) -> ReportData:
    def rows(model: Any, *order: Any) -> list[Any]:
        return list(db.execute(select(model).where(model.document_id == document.id).order_by(*order)).scalars())

    findings = rows(FindingRow, FindingRow.page, FindingRow.created_at, FindingRow.id)
    feedback = db.execute(
        select(FindingFeedbackRow)
        .join(FindingRow, FindingRow.id == FindingFeedbackRow.finding_id)
        .where(FindingRow.document_id == document.id)
    ).scalars()
    labels: dict[str, list[str]] = defaultdict(list)
    for row in rows(ClauseLabelRow, ClauseLabelRow.label):
        if row.label not in labels[row.clause_id]:
            labels[row.clause_id].append(row.label)
    return ReportData(
        document=document,
        risk=risk,
        clause_risk=clause_risk,
        findings=findings,
        feedback={f.finding_id: f for f in feedback},
        clauses=rows(Clause, Clause.order_idx),
        labels=dict(labels),
        attributes=db.get(DocumentAttributeRow, document.id),
        runs=rows(AnalysisRun, AnalysisRun.module),
        settings=cfg,
        created_at=datetime.now(UTC),
    )


def build_report(data: ReportData) -> bytes:
    name = data.document.original_filename
    return render_pdf(
        report_html(data),
        title=f"Aeqi contract report: {name}",
        filename=" ".join(name.split()),
        report_id=str(data.document.id)[:8],
    )


# -----------------------------------------------------------------------------
# Small helpers
# -----------------------------------------------------------------------------
def _t(value: Any) -> str:
    """Escape text for HTML and drop control characters that a PDF cannot show."""
    text = "".join(c if c.isprintable() else " " for c in str(value))
    return html.escape(" ".join(text.split()))


def _quote(value: str, label: str) -> str:
    text = " ".join(value.split())
    if len(text) > MAX_QUOTE_CHARS:
        text = text[:MAX_QUOTE_CHARS] + " ... (shortened, the full text is in the app)"
    return f'<div class="quote"><span class="small">{label}:</span><br/>{_t(text)}</div>'


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _table(head: list[tuple[str, int]], rows: list[list[str]]) -> str:
    """``head`` is (label, width in percent). Cells are already-safe HTML."""
    # The PDF engine ignores percentages, so widths are in points, less the cell padding.
    head = [(label, int(w * BODY.width / 100) - CELL_PADDING) for label, w in head]
    cols = "".join(f'<th style="width:{w}pt">{label}</th>' for label, w in head)
    body = "".join(
        "<tr>" + "".join(f'<td style="width:{w}pt">{c}</td>' for c, (_, w) in zip(row, head, strict=True)) + "</tr>"
        for row in rows
    )
    return f"<table><tr>{cols}</tr>{body}</table>"


def _where(clause_ref: str | None, page: int | None) -> str:
    parts = []
    if clause_ref:
        parts.append("Opening section" if clause_ref == "0" else f"Clause {_t(clause_ref)}")
    if page:
        parts.append(f"page {page}" if parts else f"Page {page}")
    return ", ".join(parts) or "Whole document"


def _severity(value: str) -> str:
    return f'<span class="{value}">{value.upper()}</span>'


def _band(value: str | None) -> str:
    if value is None:
        return '<span class="low">NOT ASSESSED</span>'
    return f'<span class="{"good" if value == "low" else value}">{value.upper()}</span>'


def _explain(guidance: Guidance) -> str:
    steps = "".join(f"<li>{step}</li>" for step in guidance.steps)
    return (
        f"<p><b>What it means:</b> {guidance.means}</p><p><b>Why it matters:</b> {guidance.why}</p>"
        f"<h4>What to do</h4><ul>{steps}</ul>"
    )


def _points(value: float) -> str:
    return f"{value:g}"


def _label_name(label: str) -> str:
    definition = get_label_definition(label)
    return definition.name if definition else label.replace("_", " ").capitalize()


def _section(number: int, title: str, intro: str) -> str:
    return f'<h2 id="s{number}">{number}. {title}</h2><p>{intro}</p>'


# -----------------------------------------------------------------------------
# Sections
# -----------------------------------------------------------------------------
SECTIONS = {
    1: ("Summary", "Both scores and what to look at first"),
    2: ("How to read this report", "What the scores and severity words mean"),
    3: ("Integrity findings", "Signs of tampering, and places where the contract contradicts itself"),
    4: ("Contract terms to review", "Wording a lawyer would usually want to look at"),
    5: ("Key terms", "Dates, amounts and conditions found in the text"),
    6: ("Topics covered", "Which subjects the contract deals with, and where"),
    7: ("Clause list", "Every clause in order, with its topics and findings"),
    8: ("What was checked", "Each check that ran, and what could not be checked"),
    9: ("File record", "The file's fingerprint and details"),
}


def report_html(data: ReportData) -> str:
    return "".join([
        _summary(data), _how_to_read(data), _integrity(data), _terms_to_review(data),
        _key_terms(data), _topics(data), _clause_list(data), _checks(data), _file_record(data),
    ])


def _summary(data: ReportData) -> str:
    doc, risk, terms = data.document, data.risk, data.clause_risk
    made = f"{data.created_at.day} {data.created_at:%B %Y, %H:%M} UTC"
    details = " | ".join(filter(None, [
        _plural(doc.page_count, "page") if doc.page_count else "",
        _plural(len(data.clauses), "clause"),
        f"Report made {made}",
    ]))
    terms_score = f"{terms.score}/100" if terms.score is not None else "None"
    scores = _table([("INTEGRITY SCORE", 50), ("CLAUSE RISK SCORE", 50)], [[
        f'<span class="score">{risk.score}/100</span><br/>{_band(risk.band)}<br/>{_t(risk.headline)}',
        f'<span class="score">{terms_score}</span><br/>{_band(terms.band)}<br/>{_t(terms.headline)}',
    ]])

    first = [
        [_severity(r.severity), _t(r.title), _where(r.clause_ref, r.page), "Section 3"] for r in risk.top_reasons
    ] + [
        [_severity(i.severity), _t(i.title), _source_where(i), "Section 4"]
        for i in terms.items if i.status == "flagged"
    ]
    start = (
        _table([("Severity", 14), ("Point", 46), ("Where", 26), ("Explained in", 14)], first)
        if first else "<p>Nothing was flagged for priority review. This does not mean the contract is free of risk.</p>"
    )

    warnings = [n for n in risk.coverage_notes if n.level == "warning"]
    limits = ""
    if warnings:
        limits = (
            f"<p><b>This review is not complete.</b> {_plural(len(warnings), 'limit')} affected it. "
            "See section 8 before relying on the results.</p>"
        )

    contents = '<h3 id="s1b" class="page">Contents</h3>' + _table([("Section", 34), ("What it covers", 56), ("Page", 10)], [
        [f"{n}. {title}", about, "{{page:s" + str(n) + "}}"] for n, (title, about) in SECTIONS.items()
    ])
    return (
        f'<h1>Contract report</h1><p><b>{_t(doc.original_filename)}</b><br/><span class="small">{details}</span></p>'
        f'<h2 id="s1">1. Summary</h2>{scores}'
        '<p class="small">Higher scores mean more to check. The two scores answer different questions and are never combined.</p>'
        f'{limits}<h3 id="s1a">Look at these first</h3>{start}'
        f'<p class="small">{_t(terms.disclaimer)}</p>{contents}'
    )


def _how_to_read(data: ReportData) -> str:
    cfg = data.settings
    out = _section(2, "How to read this report", "Aeqi read the file and ran fixed checks on it. No chatbot wrote this report.")
    out += _table([("Score", 22), ("The question it answers", 39), ("What it does not tell you", 39)], [
        ["<b>Integrity score</b>", "Was this file altered, or does it contradict itself?", "Whether the terms are fair, legal or good for you."],
        ["<b>Clause risk score</b>", "Does the wording contain terms that often need a closer look?", "Whether the file was altered."],
    ])
    out += '<h3 id="s2a">Bands</h3>' + _table([("Band", 22), ("Integrity score", 39), ("Clause risk score", 39)], [
        [_band("low"), f"Below {cfg.risk_medium_threshold}", f"Below {MEDIUM_BAND_SCORE}"],
        [_band("medium"), f"{cfg.risk_medium_threshold} or more, or any high-severity contradiction", f"{MEDIUM_BAND_SCORE} or more"],
        [_band("high"), f"{cfg.risk_high_threshold} or more, any critical finding, or any high-severity sign of tampering", f"{HIGH_BAND_SCORE} or more"],
    ])
    out += '<h3 id="s2b">Severity</h3>' + _table(
        [("Severity", 22), ("What it means", 78)], [[_severity(s), SEVERITY_MEANING[s]] for s in SEVERITIES]
    )
    out += (
        '<h3 id="s2c">How the integrity score is added up</h3>'
        f"<p>A critical finding adds {cfg.risk_weight_critical} points, a high one {cfg.risk_weight_high} and a medium one "
        f"{cfg.risk_weight_medium}. Low and uncertain findings add nothing. When the same kind of problem appears again, each "
        f"repeat adds only {cfg.risk_diminishing_rate:.0%} of its points, and one kind can never add more than "
        f"{cfg.risk_type_cap_factor:g} times its first finding. The total stops at 100.</p>"
        '<h3 id="s2d">How the clause risk score is added up</h3>'
        f"<p>Each high-severity term adds {SEVERITY_WEIGHTS['high']} points and each medium one {SEVERITY_WEIGHTS['medium']}, "
        "once per kind of term. Only checks that proved accurate enough on test contracts can add points. "
        "The rest are listed as possible, for you to check. The total stops at 100.</p>"
    )
    return out


def _integrity(data: ReportData) -> str:
    out = _section(3, "Integrity findings", _t(data.risk.headline))
    if not data.findings:
        return out + "<p>The checks that ran found nothing. Section 8 lists any check that could not run.</p>"

    scored: dict[str, list[FindingRow]] = defaultdict(list)
    for f in data.findings:
        if is_scored(f):
            scored[f.type].append(f)
    if scored:
        points = score_by_type(scored, data.settings)
        rows = [
            [_t(get_finding_type_info(t, scored[t][0].module).title), str(len(scored[t])), _points(p)]
            for t, p in sorted(points.items(), key=lambda x: -x[1])
        ]
        rows.append(["<b>Integrity score</b> (rounded, 100 at most)", "", f"<b>{data.risk.score}</b>"])
        out += '<h3 id="s3a">Where the score comes from</h3>' + _table([("Kind of problem", 64), ("Findings", 18), ("Points", 18)], rows)

    # One explanation per kind of problem, then every place it was found.
    groups: dict[str, list[FindingRow]] = defaultdict(list)
    for f in data.findings:
        groups[f.type].append(f)

    def rank(f: FindingRow) -> tuple[bool, int]:
        return (not is_scored(f), SEVERITIES.index(f.severity) if f.severity in SEVERITIES else len(SEVERITIES))

    ordered = sorted(groups.items(), key=lambda g: min(rank(f) for f in g[1]))
    for number, (ftype, items) in enumerate(ordered, 1):
        info = get_finding_type_info(ftype, items[0].module)
        kind = "Possible tampering" if info.category == "tampering" else "Contradiction or gap in the text"
        guidance = FINDINGS.get(ftype) or Guidance(_t(info.what_it_means), "It may affect how far you can rely on this file.", (_t(info.what_to_check),))
        out += (
            f'<h3 id="s3-{number}">3.{number} {_t(info.title)}</h3>'
            f'<p class="small">{kind} | {_plural(len(items), "finding")}</p>{_explain(guidance)}'
        )
        items = sorted(items, key=rank)
        out += "".join(
            _finding(f, f"Finding {i} of {len(items)}" if len(items) > 1 else "Finding", data.feedback.get(f.id))
            for i, f in enumerate(items, 1)
        )
    return out


HIDDEN_HOW = {
    "tiny_text": "The text is too small to read.",
    "offpage_text": "The text lies outside the visible page.",
    "occluded_text": "The text is covered by a white box.",
    "clipped_text": "The text is cut out of view.",
}


def _what_was_found(f: FindingRow) -> tuple[str, list[tuple[str, str]]]:
    """A plain sentence and labelled quotes. Falls back to the check's own wording."""
    details = f.details or {}
    if f.type == "hidden_text" and details.get("text"):
        how = HIDDEN_HOW.get(details.get("subtype", ""))
        if how is None and "contrast_ratio" in details:
            how = "The text has almost the same colour as the page behind it."
        return how or f.explanation, [("Hidden words", details["text"])]
    if f.type == "incremental_update" and details.get("page_diffs"):
        quotes = []
        for diff in details["page_diffs"]:
            page = f"page {diff.get('page')}"
            quotes += [
                (f"{label} on {page}", " ".join(map(str, diff[key])))
                for key, label in (("removed", "Removed"), ("added", "Added")) if diff.get(key)
            ]
        saved = f"This is saved version {details.get('revision_new', 0) + 1} of {details.get('total_revisions', '?')} inside the file. "
        if quotes:
            return saved + "Compared with the version before it, these words changed.", quotes
    return f.explanation, [("Evidence from the file", f.evidence)] if f.evidence.strip() else []


def _finding(f: FindingRow, label: str, feedback: FindingFeedbackRow | None) -> str:
    details = f.details or {}
    title = f": {_t(details['title'])}" if details.get("title") else ""
    notes = []
    if details.get("uncertain"):
        notes.append("Uncertain: this may be a false alarm, so it adds nothing to the score.")
    if feedback is not None:
        verdict = "confirmed this finding" if feedback.verdict == "confirmed" else "dismissed this finding"
        note = f" Note: {_t(feedback.note)}" if feedback.note else ""
        notes.append(f"You {verdict} in the app. The score does not change.{note}")
    found, quotes = _what_was_found(f)
    return (
        f'<h4>{label}{title}</h4><p class="small">{_severity(f.severity)} | {_where(f.clause_ref, f.page)}</p>'
        f"<p>{_t(found)}</p>"
        + "".join(_quote(text, name) for name, text in quotes)
        + "".join(f'<p class="small">{n}</p>' for n in notes)
    )


def _source_where(item: ClauseRiskItem) -> str:
    return _where(item.sources[0].clause_id, item.sources[0].page) if item.sources else "Whole document"


def _terms_to_review(data: ReportData) -> str:
    terms = data.clause_risk
    out = _section(4, "Contract terms to review", _t(terms.headline))
    if terms.status == "not_assessed":
        return out + "<p>This section is empty because the text could not be read, not because the terms are safe.</p>"

    flagged = [i for i in terms.items if i.status == "flagged"]
    if flagged:
        rows = [[_t(i.title), _severity(i.severity), str(SEVERITY_WEIGHTS[i.severity])] for i in flagged]
        rows.append(["<b>Clause risk score</b> (100 at most)", "", f"<b>{terms.score}</b>"])
        out += '<h3 id="s4a">Where the score comes from</h3>' + _table([("Term", 64), ("Severity", 18), ("Points", 18)], rows)

    number = 0
    for status, intro in (
        ("flagged", ""),
        ("possible", "<p>The next points come from checks that are less certain or have not been measured. They add nothing to the score.</p>"),
    ):
        items = [i for i in terms.items if i.status == status]
        out += intro if items else ""
        for item in items:
            number += 1
            out += _term_item(number, item)
    if not terms.items:
        out += "<p>None of the terms this check knows about were found. Other risky terms may still be present.</p>"
    if terms.checks_skipped:
        out += (
            f"<p>{_plural(len(terms.checks_skipped), 'check')} for missing wording did not run, because the clause boundaries "
            "in this file could not be read reliably.</p>"
        )
    return out


def _term_item(number: int, item: ClauseRiskItem) -> str:
    guidance = TERMS.get(item.rule) or Guidance(_t(item.title), _t(item.why_it_matters), (_t(item.what_to_check),))
    party = f" ({_t(item.party)})" if item.party else ""
    status = "To review" if item.status == "flagged" else "Possible, check manually"
    if item.measured_precision is None or not item.measured_on:
        accuracy = "The accuracy of this check has not been measured."
    else:
        correct = round(item.measured_precision * item.measured_on)
        accuracy = f"When tested, this check was correct on {correct} of the {item.measured_on} contracts where it raised this term."
    sources = "".join(
        _quote(s.evidence, _where(s.clause_id, s.page)) for s in item.sources
    ) or '<p class="small">This is about wording that was not found, so there is no clause to quote.</p>'
    hidden = item.occurrences - len(item.sources)
    more = f'<p class="small">{hidden} more in this contract.</p>' if item.sources and hidden > 0 else ""
    return (
        f'<h3 id="s4-{number}">4.{number} {_t(item.title)}{party}</h3>'
        f'<p class="small">{_severity(item.severity)} | {status}</p>'
        f"{_explain(guidance)}"
        f'{sources}{more}<p class="small">{accuracy}</p>'
    )


def _term_value(name: str, attributes: DocumentAttributeRow | None) -> str | None:
    value = getattr(attributes, name, None)
    if value is None or value == {}:
        return None
    if name == "auto_renews":
        return "Yes" if value else "No"
    if name == "liability_cap":
        if value.get("type") == "fee_multiplier":
            return f"Fees paid over {_plural(value.get('months') or 12, 'month')}"
        amount = value.get("amount")
        if amount is None:
            return "Stated in the contract"
        number = f"{amount:,.0f}" if isinstance(amount, int | float) else str(amount)
        return f"{value.get('currency') or ''} {number}".strip()
    if name.endswith("_days"):
        return _plural(value, "day")
    if name.endswith("_months"):
        return _plural(value, "month")
    return str(value)


def _key_terms(data: ReportData) -> str:
    out = _section(
        5, "Key terms",
        "These values were picked out of the text automatically. Confirm each one in the contract before you rely on it.",
    )
    if data.document.needs_ocr:
        return out + "<p>The text could not be read reliably, so missing values below may still be in the contract.</p>" + _terms_table(data)
    return out + _terms_table(data)


def _terms_table(data: ReportData) -> str:
    rows = []
    for name, term in KEY_TERMS.items():
        value = _term_value(name, data.attributes)
        related = [c for c in data.clauses if set(term.labels) & set(data.labels.get(c.clause_id, []))]
        where = "<br/>".join(_where(c.clause_id, c.page_start) for c in related[:3])
        rows.append([
            f"<b>{term.title}</b>",
            f"<b>{_t(value)}</b>" if value else '<span class="small">Not found</span>',
            f"{term.meaning} {term.check}",
            where or "-",
        ])
    return _table([("Term", 20), ("Value found", 20), ("What it means and what to check", 38), ("Related clauses", 22)], rows) + (
        '<p class="small">"Not found" means the check did not recognise a value. The contract may still contain one. '
        "Related clauses cover the same topic and are a starting point, not proof of where the value came from.</p>"
    )


def _topics(data: ReportData) -> str:
    by_label: dict[str, list[Clause]] = defaultdict(list)
    for c in data.clauses:
        for label in data.labels.get(c.clause_id, []):
            by_label[label].append(c)
    out = _section(
        6, "Topics covered",
        "Each clause was sorted by subject automatically. A topic missing here may still be in the contract.",
    )
    if not by_label:
        return out + "<p>No topics were recognised.</p>"
    rows = []
    for label, clauses in sorted(by_label.items(), key=lambda x: _label_name(x[0]).lower()):
        definition = get_label_definition(label)
        refs = ", ".join("opening section" if c.clause_id == "0" else _t(c.clause_id) for c in clauses)
        rows.append([f"<b>{_t(_label_name(label))}</b>", _t(definition.description) if definition else "", refs])
    return out + _table([("Topic", 26), ("What it covers", 46), ("Clauses", 28)], rows)


def _clause_list(data: ReportData) -> str:
    out = _section(7, "Clause list", "Every clause Aeqi found, in the order of the document.")
    if not data.clauses:
        return out + "<p>No clauses could be read.</p>"
    findings: dict[str, int] = defaultdict(int)
    for f in data.findings:
        if f.clause_ref:
            findings[f.clause_ref] += 1
    terms: dict[str, int] = defaultdict(int)
    for item in data.clause_risk.items:
        for clause_id in {s.clause_id for s in item.sources}:
            terms[clause_id] += 1
    rows = []
    for c in data.clauses:
        title = c.heading.strip() or textwrap.shorten(c.text, 75, placeholder="...")
        points = [
            _plural(findings[c.clause_id], "finding") if findings[c.clause_id] else "",
            _plural(terms[c.clause_id], "term") + " to review" if terms[c.clause_id] else "",
        ]
        rows.append([
            "-" if c.clause_id == "0" else _t(c.clause_id),
            _t(title),
            str(c.page_start),
            _t(", ".join(_label_name(x) for x in data.labels.get(c.clause_id, []))) or "-",
            "<br/>".join(p for p in points if p) or "-",
        ])
    return out + _table([("No.", 10), ("Clause", 36), ("Page", 8), ("Topics", 28), ("Points", 18)], rows)


def _limit(note: CoverageNote) -> str:
    """Name the check the way the table above does."""
    for (_, detector), (name, _about) in CHECKS.items():
        if note.code in (f"detector_skipped_{detector}", f"detector_error_{detector}"):
            message = note.message.replace(f"Detector '{detector}'", f'The check "{name}"')
            return message.replace("multi schedule or multipart numbering", "the contract numbers its clauses in more than one series")
    return note.message


def _checks(data: ReportData) -> str:
    out = _section(8, "What was checked", "A clean result only covers the checks that finished.")
    rows = []
    seen = set()
    for run in data.runs:
        for d in (run.detector_status or {}).get("detectors", []):
            key = (run.module, str(d.get("detector")))
            seen.add(key)
            name, about = CHECKS.get(key, (key[1].replace("_", " ").capitalize(), ""))
            status = {
                "ok": '<span class="good">Done</span>', "skipped": '<span class="medium">Did not run</span>',
            }.get(str(d.get("status")), '<span class="critical">Failed</span>')
            count = d.get("finding_count")
            rows.append([f"<b>{_t(name)}</b>", about, status, str(count) if d.get("status") == "ok" and count is not None else "-"])
    from_word = data.document.source_key is not None
    for key, (name, about) in CHECKS.items():
        if key in seen or (key[1] == WORD_SOURCE_DETECTOR and not from_word):
            continue
        reason = "Not possible for a Word file" if from_word and key[0] == "pdf_forensics" else "No record"
        rows.append([f"<b>{name}</b>", about, f'<span class="medium">{reason}</span>', "-"])
    out += _table([("Check", 22), ("What it does", 48), ("Result", 16), ("Findings", 14)], rows)

    notes = [n for n in data.risk.coverage_notes if n.level == "warning"]
    out += '<h3 id="s8a">Limits of this review</h3>'
    if notes:
        out += "<ul>" + "".join(f"<li>{_t(_limit(n))}</li>" for n in notes) + "</ul>"
    out += (
        "<ul><li>These checks cannot prove that a file is genuine. An altered contract that was printed again to a new PDF "
        "may leave no trace.</li>"
        "<li>They cannot tell you whether a term is legal, enforceable or fair in your situation.</li>"
        "<li>Handwriting, stamps and pictures were not read.</li>"
        "<li>Documents that the contract refers to, but that are not in this file, were not checked.</li></ul>"
    )
    return out


def _file_record(data: ReportData) -> str:
    doc = data.document
    meta = dict(doc.pdf_metadata or {})
    from_word = doc.source_key is not None
    if from_word:
        # These describe our own conversion to PDF, not the file the user was sent.
        for key in ("creator", "producer", "creationDate", "modDate"):
            meta.pop(key, None)
    sample = "contract.docx" if from_word else "contract.pdf"
    rows = [
        ["File name", _t(doc.original_filename)],
        ["SHA-256 fingerprint", f'<span class="mono">{_t(doc.sha256[:32])}<br/>{_t(doc.sha256[32:])}</span>'],
        ["Size", f"{doc.size_bytes:,} bytes"],
        ["Pages", str(doc.page_count or "Unknown")],
        ["Uploaded", f"{doc.created_at.astimezone(UTC):%Y-%m-%d %H:%M} UTC"],
    ]
    for key, label in (
        ("title", "Title in the file"), ("author", "Author in the file"), ("creator", "Made with"),
        ("producer", "PDF written by"), ("creationDate", "Created, as the file states"), ("modDate", "Changed, as the file states"),
    ):
        if meta.get(key):
            rows.append([label, _t(meta[key])])
    versions = [f"parser {doc.parser_version}", f"integrity score {data.risk.version}", f"clause risk {data.clause_risk.version}"]
    versions += [f"{r.module.replace('_', ' ')} {r.version}" for r in data.runs]
    rows.append(["Versions of the checks", _t(", ".join(versions))])
    rows.append(["Document ID", f'<span class="mono">{doc.id}</span>'])
    return (
        _section(9, "File record", "These details tie the report to one exact file.")
        + _table([("Detail", 30), ("Value", 70)], rows)
        + '<h3 id="s9a">How to check that you have the same file</h3>'
        "<p>Calculate the SHA-256 fingerprint of your copy and compare it with the one above. If a single character of the file "
        "changed, the fingerprint is different. The dates and names stored inside a file can be edited by anyone, so treat them "
        "as claims, not proof.</p>"
        f'<p class="mono">Windows: certutil -hashfile "{sample}" SHA256<br/>Mac: shasum -a 256 "{sample}"</p>'
    )
