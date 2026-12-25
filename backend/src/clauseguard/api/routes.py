"""API route handlers with per-user data isolation.

POST /v1/documents        – upload PDF (verified user only)
GET  /v1/documents        – list current user's documents
DELETE /v1/documents      – bulk delete all current user's documents
GET  /v1/jobs/{job_id}    – job status (owner only)
GET  /v1/documents/{id}   – document metadata + job status (owner only)
GET  /v1/documents/{id}/report  – full review as a PDF (owner only)
GET  /v1/documents/{id}/pages   – paginated pages (owner only)
GET  /v1/documents/{id}/clauses – paginated clauses (owner only)
GET  /healthz             – postgres + redis health (public)
GET  /v1/finding-types    – finding type catalog (public)
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

import pymupdf
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from clauseguard.api.deps import get_cfg, get_db, get_store
from clauseguard.auth.deps import get_current_user, get_verified_user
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
    Job,
    Page,
    RiskSummaryRow,
    User,
)
from clauseguard.db.session import check_connection as pg_check
from clauseguard.parsing.word import WordFileError, check_word_file, looks_like_word
from clauseguard.queue import streams as qs
from clauseguard.report.build import build_report, load_report_data
from clauseguard.risk.aggregate import RiskSummary, summarize
from clauseguard.risk.catalog import get_catalog, get_finding_type_info
from clauseguard.risk.clause_risk import ClauseRiskSummary
from clauseguard.risk.clause_risk_store import get_clause_risk
from clauseguard.risk.highlights import compute_highlights
from clauseguard.schemas.api import (
    AnalysisRunResponse,
    ClauseLabelItem,
    ClauseResponse,
    ClauseTypesResponse,
    ClauseTypeSummaryItem,
    DocumentAttributesResponse,
    DocumentListItem,
    DocumentResponse,
    DocumentRiskSummaryBrief,
    ErrorResponse,
    FindingFeedbackItem,
    FindingFeedbackRequest,
    FindingHighlightItem,
    FindingResponse,
    FindingTypeListResponse,
    HealthResponse,
    JobStageItem,
    JobStatusResponse,
    PageResponse,
    PaginatedClauses,
    PaginatedDocumentsResponse,
    PaginatedFindings,
    PaginatedPages,
    UploadResponse,
)
from clauseguard.storage.file_store import FileStore, delete_unused_files, stored_files

logger = logging.getLogger(__name__)
router = APIRouter()


_NOT_A_PDF = "Only PDF files can be uploaded. This file is not a PDF."
_NOT_SUPPORTED = "Only PDF and Word (.docx) files can be uploaded."


def _human_size(n: int) -> str:
    if n >= 1024**2:
        return f"{n / 1024**2:g} MB"
    if n >= 1024:
        return f"{n / 1024:g} KB"
    return f"{n} bytes"


def _err(code: str, detail: str, status: int) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ErrorResponse(error=code, detail=detail).model_dump(),
    )


def _deduplicated_response(db: Session, doc: Document) -> JSONResponse:
    """200 response pointing at the document's most recent job."""
    latest_job = db.execute(
        select(Job)
        .where(Job.document_id == doc.id)
        .order_by(Job.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    return JSONResponse(
        status_code=200,
        content=UploadResponse(
            document_id=doc.id,
            job_id=latest_job.id if latest_job else uuid.uuid4(),
            deduplicated=True,
        ).model_dump(mode="json"),
    )


# ---------------------------------------------------------------------------
# POST /v1/documents
# ---------------------------------------------------------------------------


@router.post(
    "/v1/documents",
    response_model=UploadResponse,
    status_code=202,
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    store: FileStore = Depends(get_store),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_verified_user),
) -> JSONResponse:
    """Upload a PDF or a Word (.docx) file. Verified users only.

    Returns 202 (new) or 200 (duplicate for current user).
    """
    # --- Stream + validate without loading unbounded into memory ---
    max_bytes = cfg.max_upload_bytes
    buf = io.BytesIO()
    total = 0
    first_chunk = True
    header_ok = False
    is_word = False

    while True:
        chunk = await file.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            return _err("file_too_large", f"This file is too large. The limit is {_human_size(max_bytes)}.", 413)
        if first_chunk:
            # Check PDF magic bytes in first 1024 bytes
            peek = chunk[:1024]
            is_word = bool(cfg.converter_url) and looks_like_word(peek)
            if not is_word and b"%PDF-" not in peek:
                return _err("not_a_pdf", _NOT_SUPPORTED if cfg.converter_url else _NOT_A_PDF, 400)
            header_ok = True
            first_chunk = False
        buf.write(chunk)

    if total == 0:
        return _err("empty_file", "This file is empty.", 400)
    if not header_ok:
        return _err("not_a_pdf", _NOT_A_PDF, 400)

    data = buf.getvalue()

    # PDF parsing, hashing, file write, DB and Redis are all blocking: run them off the event loop.
    return await run_in_threadpool(
        _validate_store_enqueue, data, is_word, total, file.filename, db, store, cfg, current_user
    )



def _check_pdf(pdf_bytes: bytes, cfg: Settings) -> JSONResponse | None:
    """Error response if the PDF cannot be accepted, else None."""
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - PyMuPDF raises many types on bad input; all mean 422
        logger.info("Rejected unreadable PDF upload: %s", exc)
        return _err(
            "invalid_pdf",
            "This file could not be opened as a PDF. It may be damaged or incomplete.",
            422,
        )

    try:
        if doc.is_encrypted:
            if doc.authenticate("") == 0:
                return _err(
                    "encrypted_pdf",
                    "This PDF is password-protected. Remove the password and upload it again.",
                    422,
                )

        page_count = doc.page_count
        if page_count > cfg.max_pages:
            return _err(
                "too_many_pages",
                f"This PDF has {page_count} pages. The limit is {cfg.max_pages} pages.",
                422,
            )
    finally:
        if not doc.is_closed:
            doc.close()
    return None


def _validate_store_enqueue(
    data: bytes,
    is_word: bool,
    total: int,
    filename: str | None,
    db: Session,
    store: FileStore,
    cfg: Settings,
    current_user: User,
) -> JSONResponse:
    """Validate the file, deduplicate, store it and enqueue the job (blocking work)."""
    if is_word:
        try:
            check_word_file(data)
        except WordFileError as exc:
            return _err(exc.code, str(exc), 422)
    elif (error := _check_pdf(data, cfg)) is not None:
        return error

    # --- SHA-256 deduplication (per-user scoped) ---
    sha256 = hashlib.sha256(data).hexdigest()

    existing_doc = db.execute(
        select(Document).where(
            Document.user_id == current_user.id,
            Document.sha256 == sha256,
        )
    ).scalar_one_or_none()

    if existing_doc is not None:
        return _deduplicated_response(db, existing_doc)

    limit = cfg.max_documents_per_user
    if limit and db.scalar(
        select(func.count()).select_from(Document).where(Document.user_id == current_user.id)
    ) >= limit:
        noun = "document" if limit == 1 else "documents"
        return _err(
            "document_limit_reached",
            f"You have reached the limit of {limit} {noun}. Delete one to upload another.",
            409,
        )

    # --- Store file in shared content-addressed store ---
    storage_key = store.save(data, sha256)

    new_doc = Document(
        id=uuid.uuid4(),
        user_id=current_user.id,
        sha256=sha256,
        original_filename=filename or "upload.pdf",
        size_bytes=total,
        storage_key=storage_key,
        source_key=storage_key if is_word else None,
        page_count=None,
        needs_ocr=False,
        created_at=datetime.now(UTC),
    )
    new_job = Job(
        id=uuid.uuid4(),
        document_id=new_doc.id,
        status="queued",
        attempts=0,
        max_attempts=cfg.max_attempts,
        created_at=datetime.now(UTC),
    )
    db.add(new_doc)
    db.add(new_job)
    try:
        db.flush()
        job_id = new_job.id
        doc_id = new_doc.id
        db.commit()
    except IntegrityError:
        # A parallel upload of the same file by this user committed first.
        db.rollback()
        winner = db.execute(
            select(Document).where(
                Document.user_id == current_user.id,
                Document.sha256 == sha256,
            )
        ).scalar_one_or_none()
        if winner is None:
            raise
        return _deduplicated_response(db, winner)

    # --- XADD to Redis stream ---
    try:
        redis_client = qs._make_client(cfg.redis_url)
        qs.ensure_consumer_group(redis_client, cfg.redis_stream, cfg.redis_consumer_group)
        entry_id = qs.enqueue(redis_client, cfg.redis_stream, job_id, user_id=current_user.id)
        now = datetime.now(UTC)
        db.execute(
            Job.__table__.update()
            .where(Job.__table__.c.id == job_id)
            .values(enqueued_at=now)
        )
        db.commit()
        logger.info("Job %s enqueued as stream entry %s", job_id, entry_id)
    except Exception as exc:  # noqa: BLE001 - job row is saved; the sweeper re-enqueues it
        logger.error(
            "Failed to enqueue job %s to redis; sweeper will pick it up: %s",
            job_id,
            exc,
        )

    return JSONResponse(
        status_code=202,
        content=UploadResponse(
            document_id=doc_id,
            job_id=job_id,
            deduplicated=False,
        ).model_dump(mode="json"),
    )


# ---------------------------------------------------------------------------
# Job Stage Helper
# ---------------------------------------------------------------------------


def _compute_job_stages(job: Job, db: Session) -> list[JobStageItem]:
    stages: list[JobStageItem] = []
    stages.append(JobStageItem(key="upload", label="Upload", status="done"))

    page_count = db.execute(
        select(func.count()).where(Page.document_id == job.document_id)
    ).scalar_one()
    if page_count > 0:
        parse_status = "done"
    elif job.status == "processing":
        parse_status = "running"
    elif job.status == "dead":
        parse_status = "error"
    else:
        parse_status = "pending"
    stages.append(JobStageItem(key="parse", label="Document Parsing", status=parse_status))

    runs = {
        r.module: r
        for r in db.execute(
            select(AnalysisRun).where(AnalysisRun.document_id == job.document_id)
        ).scalars().all()
    }

    def _module_status(mod: str) -> str:
        if mod in runs:
            r = runs[mod]
            if r.status in ("ok", "partial"):
                return "done"
            if r.status == "error":
                return "error"
            return "done"
        if job.status == "succeeded":
            return "skipped"
        if job.status == "processing" and parse_status == "done":
            return "running"
        if job.status == "dead":
            return "skipped"
        return "pending"

    stages.append(JobStageItem(key="forensics", label="PDF Forensics", status=_module_status("pdf_forensics")))
    stages.append(JobStageItem(key="consistency", label="Consistency Checks", status=_module_status("consistency")))
    stages.append(JobStageItem(key="clauses", label="Clause Classification", status=_module_status("clauses")))

    has_risk = db.execute(
        select(RiskSummaryRow.document_id).where(RiskSummaryRow.document_id == job.document_id)
    ).scalar_one_or_none() is not None
    if has_risk or job.status == "succeeded":
        sum_status = "done"
    elif job.status == "processing" and _module_status("clauses") in ("done", "skipped"):
        sum_status = "running"
    elif job.status == "dead":
        sum_status = "skipped"
    else:
        sum_status = "pending"
    stages.append(JobStageItem(key="summary", label="Risk Summary", status=sum_status))

    return stages


def _get_or_compute_risk_summary(db: Session, document_id: uuid.UUID, cfg: Settings) -> RiskSummary:
    row = db.execute(
        select(RiskSummaryRow).where(RiskSummaryRow.document_id == document_id)
    ).scalar_one_or_none()

    if row is not None and row.version == cfg.risk_version:
        return RiskSummary.model_validate(row.summary)

    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    findings = db.execute(
        select(FindingRow).where(FindingRow.document_id == document_id)
    ).scalars().all()

    runs = db.execute(
        select(AnalysisRun).where(AnalysisRun.document_id == document_id)
    ).scalars().all()

    clause_count = db.execute(
        select(func.count()).where(Clause.document_id == document_id)
    ).scalar_one()

    unsegmented_count = db.execute(
        select(func.count()).where(Clause.document_id == document_id, Clause.kind == "unsegmented")
    ).scalar_one()

    cov_runs = [
        {
            "module": r.module,
            "status": r.status,
            "error": r.error,
            "detector_status": r.detector_status or {},
        }
        for r in runs
    ]

    cov_inputs = {
        "needs_ocr": doc.needs_ocr,
        "clause_count": clause_count,
        "unsegmented": clause_count < 2 or unsegmented_count > 0,
        "analysis_runs": cov_runs,
    }

    summary = summarize(findings, cov_inputs, cfg)

    if row is not None:
        row.score = summary.score
        row.band = summary.band
        row.summary = summary.model_dump(mode="json")
        row.version = summary.version
    else:
        new_row = RiskSummaryRow(
            document_id=document_id,
            score=summary.score,
            band=summary.band,
            summary=summary.model_dump(mode="json"),
            version=summary.version,
        )
        db.add(new_row)
    db.commit()

    return summary


# ---------------------------------------------------------------------------
# GET /v1/finding-types (Public)
# ---------------------------------------------------------------------------


@router.get("/v1/finding-types", response_model=FindingTypeListResponse)
def get_finding_types() -> FindingTypeListResponse:
    catalog = get_catalog()
    return FindingTypeListResponse(items=list(catalog.values()))


# ---------------------------------------------------------------------------
# GET /v1/documents (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents", response_model=PaginatedDocumentsResponse)
def list_documents(
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: str | None = Query(None, description="Filter by latest job status"),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_current_user),
) -> PaginatedDocumentsResponse:
    """List documents owned by the current authenticated user."""
    all_docs = db.execute(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    ).scalars().all()

    filtered_docs = []
    doc_job_map: dict[uuid.UUID, tuple[Job | None, str]] = {}
    for d in all_docs:
        latest_job = db.execute(
            select(Job).where(Job.document_id == d.id).order_by(Job.created_at.desc())
        ).scalar_one_or_none()
        j_status = latest_job.status if latest_job else "queued"
        doc_job_map[d.id] = (latest_job, j_status)
        if status is None or j_status == status.lower():
            filtered_docs.append(d)

    total = len(filtered_docs)
    page_docs = filtered_docs[offset : offset + limit]

    items = []
    for d in page_docs:
        latest_job, j_status = doc_job_map[d.id]

        risk_brief = None
        r_row = db.execute(
            select(RiskSummaryRow).where(RiskSummaryRow.document_id == d.id)
        ).scalar_one_or_none()
        if r_row is not None:
            risk_brief = DocumentRiskSummaryBrief(score=r_row.score, band=r_row.band)
        elif j_status == "succeeded":
            r_sum = _get_or_compute_risk_summary(db, d.id, cfg)
            risk_brief = DocumentRiskSummaryBrief(score=r_sum.score, band=r_sum.band)

        sev_counts_res = db.execute(
            select(FindingRow.severity, func.count())
            .where(FindingRow.document_id == d.id)
            .group_by(FindingRow.severity)
        ).all()
        sev_counts = {str(s).lower(): int(c) for s, c in sev_counts_res}

        items.append(
            DocumentListItem(
                id=d.id,
                filename=d.original_filename,
                size=d.size_bytes,
                uploaded_at=d.created_at.isoformat(),
                status=j_status,
                page_count=d.page_count,
                risk=risk_brief,
                finding_counts_by_severity=sev_counts,
            )
        )

    return PaginatedDocumentsResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


# ---------------------------------------------------------------------------
# DELETE /v1/documents (Bulk delete all user's documents)
# ---------------------------------------------------------------------------


@router.delete("/v1/documents", status_code=204)
def bulk_delete_documents(
    confirm: Annotated[bool, Query(description="Must be set to true to confirm deletion")] = False,
    db: Session = Depends(get_db),
    store: FileStore = Depends(get_store),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Bulk delete all documents owned by the current user."""
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation required. Set confirm=true to delete all documents.",
        )

    user_docs = db.execute(
        select(Document).where(Document.user_id == current_user.id)
    ).scalars().all()

    storage_keys = stored_files(user_docs)

    # Delete all documents owned by user
    db.execute(delete(Document).where(Document.user_id == current_user.id))
    db.flush()

    # Clean up orphaned physical files
    delete_unused_files(db, store, storage_keys)

    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# GET /v1/jobs/{job_id} (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/jobs/{job_id}", response_model=JobStatusResponse)
def get_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobStatusResponse:
    job = db.execute(
        select(Job)
        .join(Document, Job.document_id == Document.id)
        .where(Job.id == job_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    stages = _compute_job_stages(job, db)
    return JobStatusResponse(
        job_id=job.id,
        document_id=job.document_id,
        status=job.status,
        attempts=job.attempts,
        max_attempts=job.max_attempts,
        last_error=job.last_error,
        error_kind=job.error_kind,
        enqueued_at=job.enqueued_at.isoformat() if job.enqueued_at else None,
        started_at=job.started_at.isoformat() if job.started_at else None,
        finished_at=job.finished_at.isoformat() if job.finished_at else None,
        next_attempt_at=job.next_attempt_at.isoformat() if job.next_attempt_at else None,
        stages=stages,
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id} (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentResponse:
    doc = db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    latest_job = db.execute(
        select(Job)
        .where(Job.document_id == document_id)
        .order_by(Job.created_at.desc())
    ).scalar_one_or_none()

    clause_count = db.execute(
        select(func.count()).where(Clause.document_id == document_id)
    ).scalar_one()

    finding_count = db.execute(
        select(func.count()).where(FindingRow.document_id == document_id)
    ).scalar_one()

    module_counts_res = db.execute(
        select(FindingRow.module, func.count())
        .where(FindingRow.document_id == document_id)
        .group_by(FindingRow.module)
    ).all()
    finding_counts_by_module = {str(m): int(c) for m, c in module_counts_res}

    return DocumentResponse(
        document_id=doc.id,
        sha256=doc.sha256,
        original_filename=doc.original_filename,
        size_bytes=doc.size_bytes,
        storage_key=doc.storage_key,
        page_count=doc.page_count,
        needs_ocr=doc.needs_ocr,
        pdf_metadata=doc.pdf_metadata,
        created_at=doc.created_at.isoformat(),
        latest_job_id=latest_job.id if latest_job else None,
        latest_job_status=latest_job.status if latest_job else None,
        clause_count=clause_count,
        finding_count=finding_count,
        finding_counts_by_module=finding_counts_by_module,
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/risk (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/risk", response_model=RiskSummary)
def get_document_risk(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_current_user),
) -> RiskSummary:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    return _get_or_compute_risk_summary(db, document_id, cfg)


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/clause-risk (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/clause-risk", response_model=ClauseRiskSummary)
def get_document_clause_risk(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClauseRiskSummary:
    """Terms worth a closer look. Never merged with the integrity score."""
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    return get_clause_risk(db, db.get_one(Document, document_id))


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/report (Owner only)
# ---------------------------------------------------------------------------


@router.get(
    "/v1/documents/{document_id}/report",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}, 409: {"description": "The analysis has not finished"}},
)
def download_report(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_cfg),
    current_user: User = Depends(get_current_user),
) -> Response:
    """The full review as a PDF. Always built from the current stored results."""
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    latest_status = db.execute(
        select(Job.status).where(Job.document_id == document_id).order_by(Job.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    if latest_status != "succeeded":
        raise HTTPException(status_code=409, detail="The analysis has not finished, so there is no report yet.")

    document = db.get_one(Document, document_id)
    risk = _get_or_compute_risk_summary(db, document_id, cfg)
    pdf = build_report(load_report_data(db, document, risk, get_clause_risk(db, document), cfg))
    stem = re.sub(r"[^A-Za-z0-9._ -]+", "_", re.sub(r"\.(pdf|docx)$", "", document.original_filename, flags=re.IGNORECASE))[:100].strip() or "contract"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Aeqi report - {stem}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/file (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/file")
def get_document_file(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    store: FileStore = Depends(get_store),
    current_user: User = Depends(get_current_user),
) -> Response:
    doc = db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.source_key == doc.storage_key:
        raise HTTPException(status_code=409, detail="This Word file has not been converted yet.")

    try:
        pdf_bytes = store.read(doc.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored PDF file not found") from None

    filename = doc.original_filename + (".pdf" if doc.source_key else "")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "private, max-age=3600",
        },
    )


# ---------------------------------------------------------------------------
# DELETE /v1/documents/{document_id} (Owner only, ref-counted)
# ---------------------------------------------------------------------------


@router.delete("/v1/documents/{document_id}", status_code=204)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    store: FileStore = Depends(get_store),
    current_user: User = Depends(get_current_user),
) -> Response:
    doc = db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    storage_keys = stored_files([doc])
    db.delete(doc)
    db.flush()

    # Shared store reference counting
    delete_unused_files(db, store, storage_keys)

    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/findings (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/findings", response_model=PaginatedFindings)
def get_findings(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    severity: str | None = Query(None, description="Filter by severity: low|medium|high|critical"),
    module: str | None = Query(None, description="Filter by module: pdf_forensics|consistency"),
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    current_user: User = Depends(get_current_user),
) -> PaginatedFindings:
    _assert_doc_exists(db, document_id, user_id=current_user.id)

    query = select(FindingRow).where(FindingRow.document_id == document_id)
    count_query = select(func.count()).where(FindingRow.document_id == document_id)

    if severity:
        query = query.where(FindingRow.severity == severity.lower())
        count_query = count_query.where(FindingRow.severity == severity.lower())
    if module:
        query = query.where(FindingRow.module == module)
        count_query = count_query.where(FindingRow.module == module)

    total = db.execute(count_query).scalar_one()
    rows = (
        db.execute(
            query.order_by(FindingRow.created_at, FindingRow.id)
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )

    pages = db.execute(
        select(Page).where(Page.document_id == document_id).order_by(Page.page_no)
    ).scalars().all()

    clauses = db.execute(
        select(Clause).where(Clause.document_id == document_id).order_by(Clause.order_idx)
    ).scalars().all()

    finding_ids = [f.id for f in rows]
    feedback_map = {}
    if finding_ids:
        fbacks = db.execute(
            select(FindingFeedbackRow).where(FindingFeedbackRow.finding_id.in_(finding_ids))
        ).scalars().all()
        for fb in fbacks:
            feedback_map[fb.finding_id] = FindingFeedbackItem(
                verdict=fb.verdict,
                note=fb.note,
                created_at=fb.created_at.isoformat(),
            )

    items = []
    for f in rows:
        info = get_finding_type_info(f.type, f.module)
        uncertain = bool((f.details or {}).get("uncertain"))
        hl_objs = compute_highlights(f, pages, clauses)
        title = (f.details or {}).get("title") or info.title
        items.append(
            FindingResponse(
                id=f.id,
                document_id=f.document_id,
                module=f.module,
                type=f.type,
                severity=f.severity,
                category=info.category,
                title=title,
                what_it_means=(f.details or {}).get("what_it_means") or info.what_it_means,
                what_to_check=(f.details or {}).get("what_to_check") or info.what_to_check,
                uncertain=uncertain,
                feedback=feedback_map.get(f.id),
                highlights=[
                    FindingHighlightItem(
                        page=hl.page,
                        bbox=hl.bbox,
                        page_width=hl.page_width,
                        page_height=hl.page_height,
                        rotation=hl.rotation,
                        approximate=hl.approximate,
                    )
                    for hl in hl_objs
                ],
                page=f.page,
                clause_ref=f.clause_ref,
                bbox=list(f.bbox) if f.bbox else None,
                evidence=f.evidence,
                explanation=f.explanation,
                confidence=f.confidence,
                details=f.details or {},
                created_at=f.created_at.isoformat(),
            )
        )

    return PaginatedFindings(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


# ---------------------------------------------------------------------------
# POST & DELETE /v1/findings/{finding_id}/feedback (Owner only)
# ---------------------------------------------------------------------------


@router.post("/v1/findings/{finding_id}/feedback", response_model=FindingFeedbackItem)
def create_or_update_feedback(
    finding_id: uuid.UUID,
    payload: FindingFeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FindingFeedbackItem:
    f_row = db.execute(
        select(FindingRow)
        .join(Document, FindingRow.document_id == Document.id)
        .where(FindingRow.id == finding_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()

    if f_row is None:
        raise HTTPException(status_code=404, detail="Finding not found")

    if payload.verdict not in ("confirmed", "dismissed"):
        raise HTTPException(status_code=422, detail="Verdict must be 'confirmed' or 'dismissed'")

    now = datetime.now(UTC)
    fb = db.get(FindingFeedbackRow, finding_id)
    if fb is not None:
        fb.verdict = payload.verdict
        fb.note = payload.note
        fb.created_at = now
    else:
        fb = FindingFeedbackRow(
            finding_id=finding_id,
            verdict=payload.verdict,
            note=payload.note,
            created_at=now,
        )
        db.add(fb)
    db.commit()

    return FindingFeedbackItem(
        verdict=fb.verdict,
        note=fb.note,
        created_at=fb.created_at.isoformat(),
    )


@router.delete("/v1/findings/{finding_id}/feedback", status_code=204)
def delete_feedback(
    finding_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    fb = db.execute(
        select(FindingFeedbackRow)
        .join(FindingRow, FindingFeedbackRow.finding_id == FindingRow.id)
        .join(Document, FindingRow.document_id == Document.id)
        .where(FindingFeedbackRow.finding_id == finding_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()

    if fb is None:
        raise HTTPException(status_code=404, detail="Feedback not found")

    db.delete(fb)
    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/analysis (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/analysis", response_model=list[AnalysisRunResponse])
def get_analysis_runs(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AnalysisRunResponse]:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    rows = (
        db.execute(
            select(AnalysisRun)
            .where(AnalysisRun.document_id == document_id)
            .order_by(AnalysisRun.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        AnalysisRunResponse(
            id=r.id,
            document_id=r.document_id,
            module=r.module,
            version=r.version,
            status=r.status,
            duration_ms=r.duration_ms,
            error=r.error,
            detector_status=r.detector_status or {},
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/pages (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/pages", response_model=PaginatedPages)
def get_pages(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    current_user: User = Depends(get_current_user),
) -> PaginatedPages:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    total = db.execute(
        select(func.count()).where(Page.document_id == document_id)
    ).scalar_one()
    rows = db.execute(
        select(Page)
        .where(Page.document_id == document_id)
        .order_by(Page.page_no)
        .limit(limit)
        .offset(offset)
    ).scalars().all()
    return PaginatedPages(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            PageResponse(
                page_no=p.page_no,
                width=p.width,
                height=p.height,
                text=p.text,
                char_count=p.char_count,
                spans=p.spans or [],
            )
            for p in rows
        ],
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/clauses (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/clauses", response_model=PaginatedClauses)
def get_clauses(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    current_user: User = Depends(get_current_user),
) -> PaginatedClauses:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    total = db.execute(
        select(func.count()).where(Clause.document_id == document_id)
    ).scalar_one()
    rows = db.execute(
        select(Clause)
        .where(Clause.document_id == document_id)
        .order_by(Clause.order_idx)
        .limit(limit)
        .offset(offset)
    ).scalars().all()

    clause_ids = [c.clause_id for c in rows]
    labels_by_clause: dict[str, list[ClauseLabelItem]] = {}
    if clause_ids:
        label_rows = db.execute(
            select(ClauseLabelRow)
            .where(
                ClauseLabelRow.document_id == document_id,
                ClauseLabelRow.clause_id.in_(clause_ids),
            )
        ).scalars().all()
        for lr in label_rows:
            labels_by_clause.setdefault(lr.clause_id, []).append(
                ClauseLabelItem(
                    label=lr.label,
                    score=lr.score,
                    method=lr.method,
                    evidence=lr.evidence,
                )
            )

    return PaginatedClauses(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            ClauseResponse(
                order_idx=c.order_idx,
                clause_id=c.clause_id,
                heading=c.heading,
                text=c.text,
                level=c.level,
                parent_clause_id=c.parent_clause_id,
                page_start=c.page_start,
                page_end=c.page_end,
                kind=c.kind,
                labels=labels_by_clause.get(c.clause_id, []),
            )
            for c in rows
        ],
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/clause-types (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/clause-types", response_model=ClauseTypesResponse)
def get_clause_types(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClauseTypesResponse:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    labels = db.execute(
        select(ClauseLabelRow)
        .where(ClauseLabelRow.document_id == document_id)
    ).scalars().all()

    grouped: dict[str, dict[str, Any]] = {}
    for lr in labels:
        if lr.label not in grouped:
            defn = get_label_definition(lr.label)
            name = defn.name if defn else lr.label
            grouped[lr.label] = {
                "label": lr.label,
                "name": name,
                "count": 0,
                "max_score": 0.0,
                "clause_ids": set(),
            }
        grouped[lr.label]["count"] += 1
        grouped[lr.label]["max_score"] = max(grouped[lr.label]["max_score"], lr.score)
        grouped[lr.label]["clause_ids"].add(lr.clause_id)

    items = [
        ClauseTypeSummaryItem(
            label=g["label"],
            name=g["name"],
            count=g["count"],
            max_score=round(g["max_score"], 4),
            clause_ids=sorted(g["clause_ids"]),
        )
        for g in grouped.values()
    ]
    items.sort(key=lambda x: (-x.count, x.label))
    return ClauseTypesResponse(
        document_id=document_id,
        total_types=len(items),
        items=items,
    )


# ---------------------------------------------------------------------------
# GET /v1/documents/{document_id}/attributes (Owner only)
# ---------------------------------------------------------------------------


@router.get("/v1/documents/{document_id}/attributes", response_model=DocumentAttributesResponse)
def get_document_attributes(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentAttributesResponse:
    _assert_doc_exists(db, document_id, user_id=current_user.id)
    attr_row = db.execute(
        select(DocumentAttributeRow)
        .where(DocumentAttributeRow.document_id == document_id)
    ).scalar_one_or_none()

    if attr_row is None:
        return DocumentAttributesResponse(document_id=document_id)

    return DocumentAttributesResponse(
        document_id=document_id,
        governing_law_jurisdiction=attr_row.governing_law_jurisdiction,
        termination_notice_days=attr_row.termination_notice_days,
        auto_renews=attr_row.auto_renews,
        renewal_term_months=attr_row.renewal_term_months,
        non_renewal_notice_days=attr_row.non_renewal_notice_days,
        liability_cap=attr_row.liability_cap,
        limitation_of_liability=attr_row.limitation_of_liability,
        non_compete_duration_months=attr_row.non_compete_duration_months,
        payment_terms_days=attr_row.payment_terms_days,
    )


# ---------------------------------------------------------------------------
# GET /healthz (Public)
# ---------------------------------------------------------------------------


@router.get("/healthz", response_model=HealthResponse)
def healthz(cfg: Settings = Depends(get_cfg)) -> JSONResponse:
    pg_ok = pg_check()
    redis_ok = qs.check_connection(cfg.redis_url)

    status = "ok" if (pg_ok and redis_ok) else "degraded"
    http_code = 200 if (pg_ok and redis_ok) else 503

    return JSONResponse(
        status_code=http_code,
        content=HealthResponse(
            status=status,
            postgres="ok" if pg_ok else "unreachable",
            redis="ok" if redis_ok else "unreachable",
            mail_backend=cfg.mail_backend.strip().lower(),
        ).model_dump(),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _assert_doc_exists(db: Session, document_id: uuid.UUID, user_id: uuid.UUID | None = None) -> None:
    query = select(Document.id).where(Document.id == document_id)
    if user_id is not None:
        query = query.where(Document.user_id == user_id)
    exists = db.execute(query).scalar_one_or_none()
    if exists is None:
        raise HTTPException(status_code=404, detail="Document not found")
