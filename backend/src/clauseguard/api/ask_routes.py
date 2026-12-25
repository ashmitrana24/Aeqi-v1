"""Ask ClauseGuard API routes (Module 6).

Endpoints:
- GET    /v1/llm/status                     – Provider status & persona info
- GET    /v1/documents/{id}/ask/suggestions  – Document-specific question suggestions
- POST   /v1/documents/{id}/ask              – Grounded QA with optional SSE streaming
- GET    /v1/documents/{id}/conversations    – List conversations for document
- GET    /v1/conversations/{id}              – Get conversation detail with messages
- DELETE /v1/conversations/{id}             – Delete conversation
"""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.concurrency import iterate_in_threadpool, run_in_threadpool

from clauseguard.api.deps import get_cfg, get_db
from clauseguard.ask.answer import (
    CLAUSE_CITE_RE,
    CUT_OFF_NOTE,
    build_citations,
    build_integrity_note,
    construct_prompt,
    execute_ask,
    get_open_integrity_findings,
    mark_cut_off,
    normalize_for_verification,
    strip_citations_from_calculations,
    verify_grounding,
)
from clauseguard.ask.judgment import (
    ABSTENTION_GATE_TEXT,
    DECLINED_ADVICE_TEXT,
    INJECTION_REFUSAL_TEXT,
    is_injection_query,
    is_judgment_query,
)
from clauseguard.ask.privacy import (
    AEQI_SYSTEM_PROMPT,
    has_hidden_content,
    redact_sensitive_pii,
    restore_sensitive_pii,
)
from clauseguard.ask.retrieval import retrieve_evidence
from clauseguard.ask.suggestions import generate_document_suggestions
from clauseguard.auth.deps import get_current_user, get_verified_user
from clauseguard.auth.rate_limit import RateLimiter
from clauseguard.config import Settings
from clauseguard.db.models import (
    Conversation,
    Document,
    FindingRow,
    Message,
    User,
)
from clauseguard.db.session import get_session
from clauseguard.llm import LLMEmptyResponseError, LLMTruncatedError, get_provider
from clauseguard.schemas.api import (
    AskAnswerResponse,
    AskRequest,
    AskSuggestionsResponse,
    Citation,
    ConversationDetailResponse,
    ConversationListItem,
    ErrorResponse,
    LLMStatusResponse,
    MessageItem,
)

logger = logging.getLogger(__name__)
ask_router = APIRouter(tags=["Ask Aeqi"])

def check_document_rate_limit(
    user_id_or_doc_id: uuid.UUID,
    document_id: uuid.UUID | None = None,
    max_per_min: int = 20,
    max_per_user_per_min: int = 60,
) -> None:
    """Per-user-per-document and per-user Ask limits, shared via Redis.

    Redis (not process memory) so limits survive restarts and apply across
    API workers; this is what caps paid LLM usage.
    """
    limiter = RateLimiter()
    doc_part = document_id if document_id is not None else user_id_or_doc_id
    retry = limiter.check_fixed_window(
        f"cg:rl:ask:doc:{user_id_or_doc_id}:{doc_part}", max_requests=max_per_min, window_seconds=60
    )
    if retry is not None:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded for this document. Please wait before asking another question.",
            headers={"Retry-After": str(retry)},
        )
    if document_id is not None:
        retry = limiter.check_fixed_window(
            f"cg:rl:ask:user:{user_id_or_doc_id}", max_requests=max_per_user_per_min, window_seconds=60
        )
        if retry is not None:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded for user. Please wait before asking another question.",
                headers={"Retry-After": str(retry)},
            )



@ask_router.get("/v1/llm/status", response_model=LLMStatusResponse)
def get_llm_status(cfg: Annotated[Settings, Depends(get_cfg)]) -> LLMStatusResponse:
    """Return LLM provider availability, model name, and Aeqi persona info without secrets."""
    provider = get_provider(cfg)
    info = provider.get_model_info()
    is_external = not getattr(cfg, "llm_is_local", False) and info.provider not in ("fake", "none")

    return LLMStatusResponse(
        provider=info.provider,
        model=info.model,
        available=provider.is_available(),
        streaming=info.streaming_supported and cfg.ask_streaming_enabled,
        assistant_name="Aeqi",
        persona="Aeqi",
        consent_required=is_external,
        consent_text="Contract excerpts are processed by the configured AI provider strictly to answer your questions. No contract data is used for model training.",
        consent_notice="Contract excerpts are processed by the configured AI provider strictly to answer your questions. No contract data is used for model training.",
        disclaimer="Aeqi provides automated contract analysis for informational purposes only and does not provide legal advice.",
    )


@ask_router.get(
    "/v1/documents/{document_id}/ask/suggestions",
    response_model=AskSuggestionsResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_ask_suggestions(
    document_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AskSuggestionsResponse:
    """Return tailored question suggestions for the specified document."""
    doc = db.execute(
        select(Document).where(Document.id == document_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return generate_document_suggestions(document_id, db)


@ask_router.post(
    "/v1/documents/{document_id}/ask",
    response_model=AskAnswerResponse,
    responses={
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def ask_clauseguard(
    document_id: uuid.UUID,
    req_body: AskRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
    current_user: Annotated[User, Depends(get_verified_user)],
) -> Any:
    """Grounded question answering over an uploaded contract with verified citations and SSE support."""
    # 1. Enforce per-user per-document rate limit
    check_document_rate_limit(current_user.id, document_id, max_per_min=cfg.ask_rate_limit_per_minute)

    doc = db.execute(
        select(Document).where(Document.id == document_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Resolve or create conversation
    conv_id = req_body.conversation_id
    if conv_id is not None:
        conv = db.execute(
            select(Conversation)
            .join(Document, Conversation.document_id == Document.id)
            .where(
                Conversation.id == conv_id,
                Document.id == document_id,
                Document.user_id == current_user.id,
            )
        ).scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found for this document")
    else:
        # Create new conversation
        title = req_body.question.strip()[:60]
        conv = Conversation(document_id=document_id, title=title)
        db.add(conv)
        db.flush()
        conv_id = conv.id

    # Retrieve prior conversation context for short follow-up expansion
    prior_messages = db.execute(
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at.desc())
        .limit(2)
    ).scalars().all()

    last_user_query = None
    last_assistant_heading = None
    for pm in prior_messages:
        if pm.role == "user" and not last_user_query:
            last_user_query = pm.content
        elif pm.role == "assistant" and not last_assistant_heading:
            if pm.citations and isinstance(pm.citations, list) and len(pm.citations) > 0:
                first_cite = pm.citations[0]
                if isinstance(first_cite, dict):
                    last_assistant_heading = first_cite.get("heading")

    # Record user message in DB
    user_msg = Message(
        conversation_id=conv_id,
        role="user",
        content=req_body.question.strip(),
    )
    db.add(user_msg)
    db.commit()

    # Load forensics findings for hidden-text protection
    hidden_findings = db.execute(
        select(FindingRow).where(
            (FindingRow.document_id == document_id) & (FindingRow.module == "pdf_forensics")
        )
    ).scalars().all()

    # Non-streaming mode
    if not req_body.stream or not cfg.ask_streaming_enabled:
        # execute_ask makes blocking LLM calls (with retry sleeps): keep them off the event loop.
        exec_res = await run_in_threadpool(
            execute_ask,
            document_id,
            req_body.question,
            session=db,
            cfg=cfg,
            last_user_query=last_user_query,
            last_assistant_heading=last_assistant_heading,
            hidden_findings=hidden_findings,
            focus_clause_ids=req_body.focus_clause_ids,
        )

        assistant_msg = Message(
            conversation_id=conv_id,
            role="assistant",
            content=exec_res.answer,
            citations=[c.model_dump() for c in exec_res.citations],
            token_count=exec_res.token_count,
            latency_ms=exec_res.latency_ms,
        )
        db.add(assistant_msg)
        db.commit()

        unverified_reasons = list(exec_res.verification.warnings)
        for cid in exec_res.verification.unverified_clause_ids:
            unverified_reasons.append(f"Clause {cid} was cited but not found in evidence.")
        for q in exec_res.verification.unverified_quotes:
            unverified_reasons.append(f"Quote \"{q[:60]}...\" could not be verified in the text.")
        for m in exec_res.verification.unverified_monetary_amounts:
            unverified_reasons.append(f"Amount {m} was not found in evidence.")

        return AskAnswerResponse(
            conversation_id=conv_id,
            message_id=assistant_msg.id,
            question=req_body.question,
            answer=exec_res.answer,
            citations=exec_res.citations,
            status=exec_res.status,
            token_count=exec_res.token_count,
            latency_ms=exec_res.latency_ms,
            hidden_text_excluded=exec_res.hidden_text_excluded,
            hidden_content_detected=has_hidden_content(hidden_findings),
            verification_kind=exec_res.verification.kind,
            verified=exec_res.verification.is_grounded,
            unverified_reasons=unverified_reasons,
            masked_count=0,
            sources_searched=exec_res.sources_searched,
        )

    # SSE Streaming mode
    return StreamingResponse(
        _stream_ask_generator(
            document_id=document_id,
            conversation_id=conv_id,
            question=req_body.question,
            request=request,
            cfg=cfg,
            last_user_query=last_user_query,
            last_assistant_heading=last_assistant_heading,
            hidden_findings=hidden_findings,
            focus_clause_ids=req_body.focus_clause_ids,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def _stream_ask_generator(
    document_id: uuid.UUID,
    conversation_id: uuid.UUID,
    question: str,
    request: Request,
    cfg: Settings,
    last_user_query: str | None,
    last_assistant_heading: str | None,
    hidden_findings: list[FindingRow],
    focus_clause_ids: list[str] | None = None,
) -> AsyncIterator[str]:
    """Asynchronous SSE generator with disconnect detection, keep-alive, and message persistence."""
    t0 = time.perf_counter()
    assistant_msg_id = uuid.uuid4()

    # Yield initial metadata event
    hidden_detected = has_hidden_content(hidden_findings)
    meta_payload = {
        "conversation_id": str(conversation_id),
        "message_id": str(assistant_msg_id),
        "hidden_content_detected": hidden_detected,
    }
    yield f"event: metadata\ndata: {json.dumps(meta_payload)}\n\n"

    # Yield SSE keep-alive comment so intermediate proxies maintain connection
    yield ": keep-alive\n\n"

    # Deterministic handler for prompt injection (BEFORE retrieval and model)
    if is_injection_query(question):
        yield f"event: delta\ndata: {json.dumps({'text': INJECTION_REFUSAL_TEXT})}\n\n"
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        done_payload = {
            "status": "declined_instruction",
            "token_count": 0,
            "latency_ms": elapsed_ms,
            "hidden_text_excluded": False,
            "hidden_content_detected": hidden_detected,
            "verification_kind": "declined_instruction",
            "verified": True,
            "unverified_reasons": [],
            "masked_count": 0,
            "citations": [],
            "sources_searched": [],
        }
        yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"

        with get_session() as session:
            asst_msg = Message(
                id=assistant_msg_id,
                conversation_id=conversation_id,
                role="assistant",
                content=INJECTION_REFUSAL_TEXT,
                citations=[],
                token_count=0,
                latency_ms=elapsed_ms,
            )
            session.add(asst_msg)
            session.commit()
        return

    # Deterministic handler for legal advice / judgment questions (BEFORE retrieval and model)
    if is_judgment_query(question):
        yield f"event: delta\ndata: {json.dumps({'text': DECLINED_ADVICE_TEXT})}\n\n"
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        done_payload = {
            "status": "declined_advice",
            "token_count": 0,
            "latency_ms": elapsed_ms,
            "hidden_text_excluded": False,
            "hidden_content_detected": hidden_detected,
            "verification_kind": "declined_advice",
            "verified": True,
            "unverified_reasons": [],
            "masked_count": 0,
        }
        yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"

        with get_session() as session:
            asst_msg = Message(
                id=assistant_msg_id,
                conversation_id=conversation_id,
                role="assistant",
                content=DECLINED_ADVICE_TEXT,
                citations=[],
                token_count=0,
                latency_ms=elapsed_ms,
            )
            session.add(asst_msg)
            session.commit()
        return

    # Separate DB session for background streaming
    with get_session() as session:
        retrieval = retrieve_evidence(
            document_id,
            question,
            session=session,
            top_k=5,
            last_user_query=last_user_query,
            last_assistant_heading=last_assistant_heading,
            focus_clause_ids=focus_clause_ids,
        )

        citations = build_citations(retrieval.chunks)

        # Yield citation events
        for cit in citations:
            yield f"event: citation\ndata: {json.dumps(cit.model_dump())}\n\n"

        # Check sufficient evidence
        if not retrieval.has_sufficient_evidence or (not retrieval.chunks and not retrieval.overview_block):
            no_info_text = ABSTENTION_GATE_TEXT
            yield f"event: delta\ndata: {json.dumps({'text': no_info_text})}\n\n"
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            done_payload = {
                "status": "insufficient_evidence",
                "token_count": 0,
                "latency_ms": elapsed_ms,
                "hidden_text_excluded": False,
                "hidden_content_detected": hidden_detected,
                "verification_kind": "abstention",
                "verified": True,
                "unverified_reasons": [],
                "masked_count": 0,
            }
            yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"

            # Persist assistant message
            asst_msg = Message(
                id=assistant_msg_id,
                conversation_id=conversation_id,
                role="assistant",
                content=no_info_text,
                citations=[],
                token_count=0,
                latency_ms=elapsed_ms,
            )
            session.add(asst_msg)
            session.commit()
            return

        # Read stored open integrity findings for retrieved clauses
        open_integrity_findings = get_open_integrity_findings(session, document_id, retrieval)

        # Build prompt with hidden text exclusion and PII protection
        provider = get_provider(cfg)
        prompt, hidden_excluded = construct_prompt(
            question,
            retrieval,
            hidden_findings=hidden_findings,
            integrity_notes=open_integrity_findings,
        )
        redacted_prompt, pii_mapping = redact_sensitive_pii(prompt)

        full_content: list[str] = []
        status = "answered"
        cut_off = False
        line_buffer = ""

        try:
            # The provider stream is a blocking iterator: pull each chunk in a worker thread.
            async for token_chunk in iterate_in_threadpool(
                provider.stream(redacted_prompt, system=AEQI_SYSTEM_PROMPT)
            ):
                if await request.is_disconnected():
                    logger.info("Client disconnected during Ask SSE stream.")
                    return

                full_content.append(token_chunk)
                line_buffer += token_chunk
                if "\n" in line_buffer:
                    *completed_lines, line_buffer = line_buffer.split("\n")
                    for cl in completed_lines:
                        cl_to_send = strip_citations_from_calculations(restore_sensitive_pii(cl, pii_mapping)) + "\n"
                        yield f"event: delta\ndata: {json.dumps({'text': cl_to_send})}\n\n"

            if line_buffer:
                cl_to_send = strip_citations_from_calculations(restore_sensitive_pii(line_buffer, pii_mapping))
                yield f"event: delta\ndata: {json.dumps({'text': cl_to_send})}\n\n"
        except LLMTruncatedError as exc:
            # The client replaces the streamed text with the final answer in the done event,
            # so a complete second answer can stand in for the cut-off one.
            logger.warning("Ask stream cut off, asking again with a larger limit: %s", exc)
            cut_off = True
            try:
                longer = await run_in_threadpool(
                    provider.generate,
                    redacted_prompt,
                    system=AEQI_SYSTEM_PROMPT,
                    max_tokens=cfg.llm_max_tokens * 2,
                )
                if not longer.truncated:
                    full_content = [longer.content]
                    cut_off = False
            except Exception as retry_exc:
                logger.error("Second attempt after a cut-off stream failed: %s", retry_exc, exc_info=True)
            if cut_off:
                note = f"\n\n{CUT_OFF_NOTE}"
                yield f"event: delta\ndata: {json.dumps({'text': line_buffer + note})}\n\n"
                full_content.append(note)
        except LLMEmptyResponseError as exc:
            logger.error("LLM empty response during streaming: %s", exc)
            status = "empty_response"
            err_msg = "The AI model returned an empty response. Please retry."
            yield f"event: delta\ndata: {json.dumps({'text': err_msg})}\n\n"
            full_content.append(err_msg)
        except Exception as exc:
            # Provider errors can carry endpoints and auth details: log them, never show them.
            logger.error("Error during streaming generation: %s", exc, exc_info=True)
            status = "retrieve_only"
            err_msg = "\n[The AI model could not finish this answer. The relevant clauses are listed below; please retry.]"
            yield f"event: delta\ndata: {json.dumps({'text': err_msg})}\n\n"
            full_content.append(err_msg)

        raw_complete_text = "".join(full_content)
        if not raw_complete_text.strip() and status not in ("retrieve_only", "empty_response"):
            status = "empty_response"
            err_msg = "The AI model returned an empty response. Please retry."
            yield f"event: delta\ndata: {json.dumps({'text': err_msg})}\n\n"
            full_content.append(err_msg)
            raw_complete_text = err_msg

        # Restore any redacted PII in the final assistant answer
        complete_text = restore_sensitive_pii(raw_complete_text, pii_mapping)

        # Strip any citations from calculated lines so they never look like quotes
        complete_text = strip_citations_from_calculations(complete_text)

        # If retrieved clauses have open integrity findings, ensure note is present
        if open_integrity_findings and status not in ("retrieve_only", "empty_response"):
            has_mention = any(
                w in complete_text.lower()
                for w in ("disagree", "mismatch", "conflict", "open findings", "open integrity")
            )
            if not has_mention:
                note_text = build_integrity_note(open_integrity_findings)
                if note_text:
                    note_delta = f"\n\n{note_text}"
                    complete_text += note_delta
                    yield f"event: delta\ndata: {json.dumps({'text': note_delta})}\n\n"

        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        token_count = max(1, len(complete_text.split()))

        # Grounding verification
        text_to_verify = complete_text.replace(CUT_OFF_NOTE, "")
        verification = verify_grounding(text_to_verify, retrieval.chunks, overview_block=retrieval.overview_block)
        if cut_off:
            verification = mark_cut_off(verification)

        if hidden_excluded and status not in ("retrieve_only", "empty_response") and "hidden content was found and excluded" not in complete_text.lower():
            hidden_note_delta = "\n\nNote: hidden content was found and excluded from the context used to answer this question."
            complete_text += hidden_note_delta
            yield f"event: delta\ndata: {json.dumps({'text': hidden_note_delta})}\n\n"
        v_kind = "empty_response" if status == "empty_response" else verification.kind
        is_verified = verification.is_grounded if status not in ("retrieve_only", "empty_response") else False
        unverified_reasons: list[str] = list(verification.warnings)
        if status == "empty_response":
            unverified_reasons.append("The AI model returned an empty response. Please retry.")
        for cid in verification.unverified_clause_ids:
            unverified_reasons.append(f"Clause {cid} was cited but not found in evidence.")
        for q in verification.unverified_quotes:
            unverified_reasons.append(f"Quote \"{q[:60]}...\" could not be verified in the text.")
        for m in verification.unverified_monetary_amounts:
            unverified_reasons.append(f"Amount {m} was not found in evidence.")

        # Show only chips for ids actually cited in the answer text (and verified)
        if v_kind in ("abstention", "declined_advice", "declined_instruction", "empty_response"):
            ans_citations = []
            sources_searched = citations
        else:
            cited_id_tokens = {normalize_for_verification(cid.strip()).lower() for cid in CLAUSE_CITE_RE.findall(complete_text)}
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

        # Yield done event with complete verification fields
        done_payload = {
            "status": status,
            # Final restored text: the client should prefer this over the concatenated deltas.
            "answer": complete_text,
            "token_count": token_count,
            "latency_ms": elapsed_ms,
            "hidden_text_excluded": hidden_excluded,
            "hidden_content_detected": hidden_detected,
            "verification_kind": v_kind,
            "verified": is_verified,
            "unverified_reasons": unverified_reasons,
            "masked_count": len(pii_mapping),
            "citations": [c.model_dump() for c in ans_citations],
            "sources_searched": [c.model_dump() for c in sources_searched],
        }
        yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"

        # Persist assistant message
        asst_msg = Message(
            id=assistant_msg_id,
            conversation_id=conversation_id,
            role="assistant",
            content=complete_text,
            citations=[c.model_dump() for c in ans_citations],
            token_count=token_count,
            latency_ms=elapsed_ms,
        )
        session.add(asst_msg)
        session.commit()


@ask_router.get(
    "/v1/documents/{document_id}/conversations",
    response_model=list[ConversationListItem],
    responses={404: {"model": ErrorResponse}},
)
def list_document_conversations(
    document_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[ConversationListItem]:
    """List all conversation threads associated with a document."""
    doc = db.execute(
        select(Document).where(Document.id == document_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    convs = db.execute(
        select(Conversation)
        .where(Conversation.document_id == document_id)
        .order_by(Conversation.created_at.desc())
    ).scalars().all()

    items: list[ConversationListItem] = []
    for c in convs:
        msg_count = db.execute(
            select(func.count(Message.id)).where(Message.conversation_id == c.id)
        ).scalar_one()
        items.append(
            ConversationListItem(
                id=c.id,
                document_id=c.document_id,
                title=c.title or "",
                message_count=msg_count,
                created_at=c.created_at.isoformat(),
                updated_at=c.updated_at.isoformat() if c.updated_at else c.created_at.isoformat(),
            )
        )
    return items


@ask_router.get(
    "/v1/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_conversation_detail(
    conversation_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ConversationDetailResponse:
    """Retrieve full transcript of a conversation."""
    conv = db.execute(
        select(Conversation)
        .join(Document, Conversation.document_id == Document.id)
        .where(Conversation.id == conversation_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    ).scalars().all()

    message_items: list[MessageItem] = []
    for m in msgs:
        cites: list[Citation] | None = None
        if m.citations and isinstance(m.citations, list):
            cites = [Citation(**c) for c in m.citations if isinstance(c, dict)]
        message_items.append(
            MessageItem(
                id=m.id,
                role=m.role,
                content=m.content,
                citations=cites,
                token_count=m.token_count,
                latency_ms=m.latency_ms,
                created_at=m.created_at.isoformat(),
            )
        )

    return ConversationDetailResponse(
        id=conv.id,
        document_id=conv.document_id,
        title=conv.title,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat() if conv.updated_at else conv.created_at.isoformat(),
        messages=message_items,
    )


@ask_router.delete(
    "/v1/conversations/{conversation_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}},
)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Response:
    """Delete a conversation and all its messages."""
    conv = db.execute(
        select(Conversation)
        .join(Document, Conversation.document_id == Document.id)
        .where(Conversation.id == conversation_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    db.delete(conv)
    db.commit()
    return Response(status_code=204)

