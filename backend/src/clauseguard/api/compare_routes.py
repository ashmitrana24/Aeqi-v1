"""Document Comparison API routes (Module 7).

Endpoints:
- POST   /api/comparisons               – Create or retrieve cached comparison between two documents
- GET    /api/comparisons/{id}          – Get comparison detail by ID (owner only)
- GET    /api/comparisons               – List current user's comparisons (paginated)
- DELETE /api/comparisons/{id}          – Delete comparison (owner only)
- POST   /api/comparisons/{id}/summary  – Generate grounded LLM summary of changes
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from clauseguard.api.deps import get_cfg, get_db
from clauseguard.auth.deps import get_verified_user
from clauseguard.compare import ALGORITHM_VERSION, compare_documents
from clauseguard.compare.summary import explain_changes
from clauseguard.config import Settings
from clauseguard.db.models import (
    Clause,
    ClauseLabelRow,
    Comparison,
    Document,
    FindingRow,
    Job,
    User,
)
from clauseguard.schemas.compare import (
    ComparisonCounts,
    ComparisonDetailResponse,
    ComparisonSummaryItem,
    CreateComparisonRequest,
    ExplainSummaryRequest,
    ExplainSummaryResponse,
    PaginatedComparisonsResponse,
)

logger = logging.getLogger(__name__)

compare_router = APIRouter(tags=["Compare"])

# Per-user sliding-window rate limit tracker
_USER_COMPARE_RATE_LIMITS: dict[uuid.UUID, list[float]] = {}


def check_compare_rate_limit(user_id: uuid.UUID, max_per_min: int = 30) -> None:
    """Enforce sliding window per-user comparison rate limit."""
    now = time.time()
    timestamps = _USER_COMPARE_RATE_LIMITS.setdefault(user_id, [])
    valid = [t for t in timestamps if now - t < 60.0]
    _USER_COMPARE_RATE_LIMITS[user_id] = valid

    if len(valid) >= max_per_min:
        raise HTTPException(
            status_code=429,
            detail="Too many comparison requests. Please wait before comparing more documents.",
            headers={"Retry-After": "60"},
        )
    valid.append(now)


def _check_doc_processed(db: Session, doc: Document) -> None:
    """Ensure document has completed analysis."""
    latest_job = db.execute(
        select(Job)
        .where(Job.document_id == doc.id)
        .order_by(Job.created_at.desc())
    ).scalar_one_or_none()

    if not latest_job or latest_job.status != "succeeded":
        status_name = latest_job.status if latest_job else "unprocessed"
        raise HTTPException(
            status_code=409,
            detail=f"Document '{doc.original_filename}' has not finished processing (status: {status_name}).",
        )


def _to_detail_response(comp: Comparison) -> ComparisonDetailResponse:
    doc_a_name = comp.doc_a.original_filename if comp.doc_a else "Document A"
    doc_b_name = comp.doc_b.original_filename if comp.doc_b else "Document B"
    return ComparisonDetailResponse(
        id=comp.id,
        doc_a_id=comp.doc_a_id,
        doc_b_id=comp.doc_b_id,
        doc_a_name=doc_a_name,
        doc_b_name=doc_b_name,
        status=comp.status,
        result=comp.result or {},
        summary=comp.summary,
        algorithm_version=comp.algorithm_version,
        created_at=comp.created_at.isoformat(),
    )


# ---------------------------------------------------------------------------
# POST /api/comparisons & /v1/comparisons
# ---------------------------------------------------------------------------


@compare_router.post(
    "/api/comparisons",
    response_model=ComparisonDetailResponse,
    status_code=200,
)
@compare_router.post(
    "/v1/comparisons",
    response_model=ComparisonDetailResponse,
    status_code=200,
    include_in_schema=False,
)
def create_comparison(
    req: CreateComparisonRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_verified_user),
) -> ComparisonDetailResponse:
    """Create or retrieve a cached comparison between two processed documents."""
    check_compare_rate_limit(current_user.id)

    # 1. Validation: cannot compare a document to itself
    if req.doc_a_id == req.doc_b_id:
        raise HTTPException(
            status_code=422,
            detail="Cannot compare a document to itself.",
        )

    # 2. Authorisation: user can only compare their own documents (returns 404 on mismatch)
    doc_a = db.execute(
        select(Document).where(Document.id == req.doc_a_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not doc_a:
        raise HTTPException(status_code=404, detail="Document not found")

    doc_b = db.execute(
        select(Document).where(Document.id == req.doc_b_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not doc_b:
        raise HTTPException(status_code=404, detail="Document not found")

    # 3. Check documents fully processed (409 if not)
    _check_doc_processed(db, doc_a)
    _check_doc_processed(db, doc_b)

    p_ver_a = getattr(doc_a, "parser_version", "1.0.0") or "1.0.0"
    p_ver_b = getattr(doc_b, "parser_version", "1.0.0") or "1.0.0"

    # 4. Check cache by (doc_a, doc_b, parser_version_a, parser_version_b, algorithm_version)
    cached = db.execute(
        select(Comparison)
        .where(
            Comparison.user_id == current_user.id,
            Comparison.doc_a_id == doc_a.id,
            Comparison.doc_b_id == doc_b.id,
            Comparison.parser_version_a == p_ver_a,
            Comparison.parser_version_b == p_ver_b,
            Comparison.algorithm_version == ALGORITHM_VERSION,
            Comparison.status == "completed",
        )
        .order_by(Comparison.created_at.desc())
    ).scalar_one_or_none()

    if cached:
        return _to_detail_response(cached)

    # 5. Load stored clauses, findings, and clause labels
    clauses_a = db.execute(
        select(Clause).where(Clause.document_id == doc_a.id).order_by(Clause.order_idx)
    ).scalars().all()
    clauses_b = db.execute(
        select(Clause).where(Clause.document_id == doc_b.id).order_by(Clause.order_idx)
    ).scalars().all()

    findings_a = db.execute(
        select(FindingRow).where(FindingRow.document_id == doc_a.id)
    ).scalars().all()
    findings_b = db.execute(
        select(FindingRow).where(FindingRow.document_id == doc_b.id)
    ).scalars().all()

    labels_a = db.execute(
        select(ClauseLabelRow).where(ClauseLabelRow.document_id == doc_a.id)
    ).scalars().all()
    labels_b = db.execute(
        select(ClauseLabelRow).where(ClauseLabelRow.document_id == doc_b.id)
    ).scalars().all()

    types_a = {lbl.clause_id: lbl.label for lbl in labels_a}
    types_b = {lbl.clause_id: lbl.label for lbl in labels_b}

    # 6. Execute deterministic comparison engine
    result = compare_documents(
        clauses_a=clauses_a,
        clauses_b=clauses_b,
        findings_a=findings_a,
        findings_b=findings_b,
        clause_types_a=types_a,
        clause_types_b=types_b,
    )

    # 7. Persist comparison
    comp = Comparison(
        user_id=current_user.id,
        doc_a_id=doc_a.id,
        doc_b_id=doc_b.id,
        parser_version_a=p_ver_a,
        parser_version_b=p_ver_b,
        status="completed",
        result=result,
        algorithm_version=ALGORITHM_VERSION,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)

    return _to_detail_response(comp)


# ---------------------------------------------------------------------------
# GET /api/comparisons/{id} & /v1/comparisons/{id}
# ---------------------------------------------------------------------------


@compare_router.get(
    "/api/comparisons/{comparison_id}",
    response_model=ComparisonDetailResponse,
)
@compare_router.get(
    "/v1/comparisons/{comparison_id}",
    response_model=ComparisonDetailResponse,
    include_in_schema=False,
)
def get_comparison(
    comparison_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
) -> ComparisonDetailResponse:
    """Retrieve comparison by ID (owner only)."""
    comp = db.execute(
        select(Comparison).where(
            Comparison.id == comparison_id,
            Comparison.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if not comp:
        raise HTTPException(status_code=404, detail="Comparison not found")

    return _to_detail_response(comp)


# ---------------------------------------------------------------------------
# GET /api/comparisons & /v1/comparisons (Paginated)
# ---------------------------------------------------------------------------


@compare_router.get(
    "/api/comparisons",
    response_model=PaginatedComparisonsResponse,
)
@compare_router.get(
    "/v1/comparisons",
    response_model=PaginatedComparisonsResponse,
    include_in_schema=False,
)
def list_comparisons(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
) -> PaginatedComparisonsResponse:
    """List comparisons belonging to the current user (paginated)."""
    total = db.execute(
        select(func.count(Comparison.id)).where(Comparison.user_id == current_user.id)
    ).scalar_one()

    rows = db.execute(
        select(Comparison)
        .where(Comparison.user_id == current_user.id)
        .order_by(Comparison.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).scalars().all()

    items: list[ComparisonSummaryItem] = []
    for r in rows:
        res = r.result or {}
        counts_dict = res.get("counts", {})
        counts = ComparisonCounts(**counts_dict) if counts_dict else ComparisonCounts()
        too_diff = res.get("too_different", False)
        doc_a_name = r.doc_a.original_filename if r.doc_a else "Document A"
        doc_b_name = r.doc_b.original_filename if r.doc_b else "Document B"

        items.append(
            ComparisonSummaryItem(
                id=r.id,
                doc_a_id=r.doc_a_id,
                doc_b_id=r.doc_b_id,
                doc_a_name=doc_a_name,
                doc_b_name=doc_b_name,
                status=r.status,
                counts=counts,
                too_different=too_diff,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at.isoformat(),
            )
        )

    return PaginatedComparisonsResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# DELETE /api/comparisons/{id} & /v1/comparisons/{id}
# ---------------------------------------------------------------------------


@compare_router.delete(
    "/api/comparisons/{comparison_id}",
    status_code=204,
)
@compare_router.delete(
    "/v1/comparisons/{comparison_id}",
    status_code=204,
    include_in_schema=False,
)
def delete_comparison(
    comparison_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
) -> Response:
    """Delete a comparison by ID (owner only)."""
    comp = db.execute(
        select(Comparison).where(
            Comparison.id == comparison_id,
            Comparison.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if not comp:
        raise HTTPException(status_code=404, detail="Comparison not found")

    db.delete(comp)
    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# POST /api/comparisons/{id}/summary & /v1/comparisons/{id}/summary
# ---------------------------------------------------------------------------


@compare_router.post(
    "/api/comparisons/{comparison_id}/summary",
    response_model=ExplainSummaryResponse,
)
@compare_router.post(
    "/v1/comparisons/{comparison_id}/summary",
    response_model=ExplainSummaryResponse,
    include_in_schema=False,
)
def explain_comparison_summary(
    comparison_id: uuid.UUID,
    req: ExplainSummaryRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_verified_user),
) -> ExplainSummaryResponse:
    """Generate or retrieve a grounded, neutral summary of material changes."""
    check_compare_rate_limit(current_user.id)

    comp = db.execute(
        select(Comparison).where(
            Comparison.id == comparison_id,
            Comparison.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if not comp:
        raise HTTPException(status_code=404, detail="Comparison not found")

    res = comp.result or {}
    material_changes = res.get("material_changes", [])

    summary_result = explain_changes(
        material_changes=material_changes,
        cfg=cfg,
        consent_granted=req.consent_granted,
    )

    # Persist summary if successfully verified and not an unverified fallback or error
    is_success = (
        summary_result.get("verified") is True
        and not summary_result.get("error_reason")
        and not summary_result.get("requires_consent")
        and summary_result.get("provider") not in ("deterministic", "none")
        and bool(summary_result.get("summary", "").strip())
    )
    if is_success:
        comp.summary = summary_result
        db.commit()

    return ExplainSummaryResponse(**summary_result)

