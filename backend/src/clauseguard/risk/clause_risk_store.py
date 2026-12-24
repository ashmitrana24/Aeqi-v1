"""Load, compute and keep the clause risk summary of a stored document.

The summary is computed on first request, so documents analysed before this feature
existed get one too. The worker deletes the stored row whenever it analyses a document
again, and a new CLAUSE_RISK_VERSION replaces rows made by older rules.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from clauseguard.db.models import (
    AnalysisRun,
    Clause,
    ClauseLabelRow,
    ClauseRiskSummaryRow,
    Document,
)
from clauseguard.risk.clause_risk import (
    CLAUSE_RISK_VERSION,
    ClauseRiskSummary,
    ClauseText,
    assess_clause_risk,
)


def _segmentation_unreliable(consistency_status: dict[str, Any] | None, kinds: set[str]) -> bool:
    """Treat unknown reliability as unreliable: rules about missing wording must not guess."""
    if "unsegmented" in kinds:
        return True
    reliability = ((consistency_status or {}).get("stats") or {}).get("segmentation_reliability")
    return reliability is None or bool(reliability.get("is_unreliable", True))


def get_clause_risk(db: Session, document: Document) -> ClauseRiskSummary:
    """Return the stored summary, or compute and store it."""
    row = db.get(ClauseRiskSummaryRow, document.id)
    if row is not None and row.version == CLAUSE_RISK_VERSION:
        return ClauseRiskSummary.model_validate(row.summary)

    summary = _compute(db, document.id, needs_ocr=bool(document.needs_ocr))
    values = {
        "score": summary.score,
        "band": summary.band,
        "summary": summary.model_dump(mode="json"),
        "version": summary.version,
    }
    # Two tabs can ask at the same moment, so the write must not fail on a duplicate.
    db.execute(
        insert(ClauseRiskSummaryRow)
        .values(document_id=document.id, **values)
        .on_conflict_do_update(index_elements=["document_id"], set_=values)
    )
    db.commit()
    return summary


def _compute(db: Session, document_id: uuid.UUID, *, needs_ocr: bool) -> ClauseRiskSummary:
    clauses = db.execute(
        select(Clause).where(Clause.document_id == document_id).order_by(Clause.order_idx)
    ).scalars().all()
    labels: dict[str, set[str]] = defaultdict(set)
    for clause_id, label in db.execute(
        select(ClauseLabelRow.clause_id, ClauseLabelRow.label).where(ClauseLabelRow.document_id == document_id)
    ):
        labels[clause_id].add(label)
    consistency = db.execute(
        select(AnalysisRun.detector_status).where(
            AnalysisRun.document_id == document_id, AnalysisRun.module == "consistency"
        )
    ).scalars().first()

    return assess_clause_risk(
        [
            ClauseText(c.clause_id, c.text, c.heading or "", c.page_start, frozenset(labels[c.clause_id]))
            for c in clauses
        ],
        segmentation_unreliable=_segmentation_unreliable(consistency, {c.kind for c in clauses}),
        needs_ocr=needs_ocr,
    )
