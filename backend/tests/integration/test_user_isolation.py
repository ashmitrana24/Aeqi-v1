"""Gate test: Comprehensive multi-tenant data isolation and content-addressed storage ref counting."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.sessions import create_session
from clauseguard.config import Settings
from clauseguard.db.models import (
    AnalysisRun,
    Clause,
    Conversation,
    Document,
    DocumentAttributeRow,
    FindingRow,
    Job,
    Message,
    Page,
    RiskSummaryRow,
    User,
)
from clauseguard.db.session import get_session
from clauseguard.storage.file_store import FileStore


def _make_pdf(text: str = "1. Confidentiality\nKeep secrets.\n\n2. Term\nOne year.") -> bytes:
    doc = pymupdf.open()
    p = doc.new_page(width=595, height=842)
    p.insert_textbox(pymupdf.Rect(50, 50, 500, 700), text)
    b = doc.tobytes()
    doc.close()
    return b


def _create_user_client(email: str, verified: bool = True) -> tuple[uuid.UUID, TestClient]:
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    with get_session() as session:
        user = User(
            email=email,
            password_hash=hash_password("Password123!Secure"),
            email_verified_at=datetime.now(UTC) if verified else None,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        user_id = user.id

        _sess, raw_session_token = create_session(session, user)

    csrf_token = generate_csrf_token()
    client.cookies.set("cg_session", raw_session_token)
    client.cookies.set("cg_csrf", csrf_token)
    client.headers.update({
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": csrf_token,
    })
    return user_id, client


@pytest.mark.integration
def test_two_user_data_isolation_returns_404_on_all_unowned_resources(
    test_cfg: Settings,
    file_store: FileStore,
) -> None:
    """User B attempting to read, modify, or delete any User A resource MUST receive 404."""
    user_a_id, client_a = _create_user_client("user_a@example.com", verified=True)
    _user_b_id, client_b = _create_user_client("user_b@example.com", verified=True)

    # 1. Seed complete data hierarchy for User A
    pdf_bytes = _make_pdf()
    import hashlib
    sha256 = hashlib.sha256(pdf_bytes).hexdigest()
    storage_key = file_store.save(pdf_bytes, sha256)

    doc_a_id = uuid.uuid4()
    job_a_id = uuid.uuid4()
    finding_a_id = uuid.uuid4()
    conv_a_id = uuid.uuid4()
    msg_a_id = uuid.uuid4()

    with get_session() as s:
        doc_a = Document(
            id=doc_a_id,
            user_id=user_a_id,
            sha256=sha256,
            original_filename="user_a_contract.pdf",
            size_bytes=len(pdf_bytes),
            storage_key=storage_key,
            page_count=1,
            created_at=datetime.now(UTC),
        )
        job_a = Job(
            id=job_a_id,
            document_id=doc_a_id,
            status="succeeded",
            created_at=datetime.now(UTC),
        )
        page_a = Page(
            document_id=doc_a_id,
            page_no=1,
            width=595,
            height=842,
            text="Confidentiality Keep secrets",
            char_count=28,
            spans=[],
        )
        clause_a = Clause(
            document_id=doc_a_id,
            order_idx=1,
            clause_id="clause-1",
            heading="1. Confidentiality",
            text="Keep secrets.",
            level=1,
            page_start=1,
            page_end=1,
            kind="body",
        )
        finding_a = FindingRow(
            id=finding_a_id,
            document_id=doc_a_id,
            module="consistency",
            type="amount_figure_words_mismatch",
            severity="high",
            page=1,
            evidence="evidence",
            explanation="explanation",
            confidence=0.95,
        )
        attr_a = DocumentAttributeRow(
            document_id=doc_a_id,
            governing_law_jurisdiction="Delaware",
        )
        risk_a = RiskSummaryRow(
            document_id=doc_a_id,
            score=45,
            band="moderate",
            summary={"score": 45, "band": "moderate", "version": "1.0.0"},
            version="1.0.0",
        )
        run_a = AnalysisRun(
            document_id=doc_a_id,
            module="consistency",
            version="1.0.0",
            status="ok",
            duration_ms=100,
        )
        conv_a = Conversation(
            id=conv_a_id,
            document_id=doc_a_id,
            title="User A Thread",
        )
        msg_a = Message(
            id=msg_a_id,
            conversation_id=conv_a_id,
            role="user",
            content="What is confidentiality?",
        )
        s.add_all([doc_a, job_a, page_a, clause_a, finding_a, attr_a, risk_a, run_a, conv_a, msg_a])
        s.commit()

    # Verify User A can access their own document
    assert client_a.get(f"/v1/documents/{doc_a_id}").status_code == 200

    # User B attempts to access all User A resources -> MUST all be 404 Not Found
    unowned_endpoints = [
        ("GET", f"/v1/documents/{doc_a_id}"),
        ("GET", f"/v1/documents/{doc_a_id}/file"),
        ("GET", f"/v1/jobs/{job_a_id}"),
        ("GET", f"/v1/documents/{doc_a_id}/risk"),
        ("GET", f"/v1/documents/{doc_a_id}/clause-risk"),
        ("GET", f"/v1/documents/{doc_a_id}/findings"),
        ("POST", f"/v1/findings/{finding_a_id}/feedback", {"verdict": "confirmed"}),
        ("DELETE", f"/v1/findings/{finding_a_id}/feedback"),
        ("GET", f"/v1/documents/{doc_a_id}/clauses"),
        ("GET", f"/v1/documents/{doc_a_id}/pages"),
        ("GET", f"/v1/documents/{doc_a_id}/attributes"),
        ("GET", f"/v1/documents/{doc_a_id}/analysis"),
        ("GET", f"/v1/documents/{doc_a_id}/clause-types"),
        ("GET", f"/v1/documents/{doc_a_id}/ask/suggestions"),
        ("POST", f"/v1/documents/{doc_a_id}/ask", {"question": "Is this confidential?"}),
        ("GET", f"/v1/documents/{doc_a_id}/conversations"),
        ("GET", f"/v1/conversations/{conv_a_id}"),
        ("DELETE", f"/v1/conversations/{conv_a_id}"),
        ("DELETE", f"/v1/documents/{doc_a_id}"),
    ]

    for item in unowned_endpoints:
        method = item[0]
        url = item[1]
        json_body = item[2] if len(item) > 2 else None

        if method == "GET":
            res = client_b.get(url)
        elif method == "POST":
            res = client_b.post(url, json=json_body)
        elif method == "DELETE":
            res = client_b.delete(url)
        else:
            raise ValueError(f"Unsupported method: {method}")

        assert res.status_code == 404, (
            f"Security isolation violation: {method} {url} returned {res.status_code} "
            f"instead of 404 Not Found for unowned resource. Response: {res.text}"
        )


@pytest.mark.integration
def test_deduplication_and_file_store_reference_counting(
    test_cfg: Settings,
    file_store: FileStore,
) -> None:
    """Identical files uploaded by two users share storage until all owners delete their documents."""
    user_a_id, client_a = _create_user_client("user_a_dedup@example.com", verified=True)
    user_b_id, client_b = _create_user_client("user_b_dedup@example.com", verified=True)

    pdf_bytes = _make_pdf("Deduplication contract text with identical SHA256")

    # 1. User A uploads file F1
    res_a = client_a.post("/v1/documents", files={"file": ("contract.pdf", pdf_bytes, "application/pdf")})
    assert res_a.status_code == 202
    doc_a_id = res_a.json()["document_id"]

    # 2. User B uploads identical file F1
    res_b = client_b.post("/v1/documents", files={"file": ("contract_b.pdf", pdf_bytes, "application/pdf")})
    assert res_b.status_code == 202
    doc_b_id = res_b.json()["document_id"]

    assert doc_a_id != doc_b_id

    # Verify separate Document rows but shared storage key
    with get_session() as s:
        doc_a = s.get(Document, uuid.UUID(doc_a_id))
        doc_b = s.get(Document, uuid.UUID(doc_b_id))
        assert doc_a is not None and doc_b is not None
        assert doc_a.user_id == user_a_id
        assert doc_b.user_id == user_b_id
        assert doc_a.storage_key == doc_b.storage_key
        shared_key = doc_a.storage_key

    # File exists in FileStore
    assert file_store.exists(shared_key)

    # 3. User A deletes their document
    del_a = client_a.delete(f"/v1/documents/{doc_a_id}")
    assert del_a.status_code == 204

    # User A document is gone
    assert client_a.get(f"/v1/documents/{doc_a_id}").status_code == 404

    # File still exists on disk because User B's document references it
    assert file_store.exists(shared_key)

    # User B can still access their document and stream the file
    res_b_get = client_b.get(f"/v1/documents/{doc_b_id}")
    assert res_b_get.status_code == 200
    res_b_file = client_b.get(f"/v1/documents/{doc_b_id}/file")
    assert res_b_file.status_code == 200
    assert len(res_b_file.content) == len(pdf_bytes)

    # 4. User B deletes their document
    del_b = client_b.delete(f"/v1/documents/{doc_b_id}")
    assert del_b.status_code == 204

    # Both documents are deleted; reference count is now 0 -> file removed from disk
    assert not file_store.exists(shared_key)


@pytest.mark.integration
def test_unverified_user_cannot_upload_or_ask(
    test_cfg: Settings,
) -> None:
    """Unverified users must receive 403 Forbidden with email_not_verified error on protected actions."""
    _unverified_user_id, client_unverified = _create_user_client("unverified@example.com", verified=False)

    pdf_bytes = _make_pdf("Unverified user attempt")
    res_upload = client_unverified.post("/v1/documents", files={"file": ("test.pdf", pdf_bytes, "application/pdf")})
    assert res_upload.status_code == 403
    assert res_upload.json()["error"] == "email_not_verified"

    fake_doc_id = uuid.uuid4()
    res_ask = client_unverified.post(f"/v1/documents/{fake_doc_id}/ask", json={"question": "What is this?"})
    assert res_ask.status_code == 403
    assert res_ask.json()["error"] == "email_not_verified"



def _seed_document(user_id: uuid.UUID, file_store: FileStore, text: str) -> uuid.UUID:
    import hashlib

    pdf_bytes = _make_pdf(text)
    sha256 = hashlib.sha256(pdf_bytes).hexdigest()
    storage_key = file_store.save(pdf_bytes, sha256)
    doc_id = uuid.uuid4()
    with get_session() as s:
        s.add(
            Document(
                id=doc_id,
                user_id=user_id,
                sha256=sha256,
                original_filename=f"{text[:10]}.pdf",
                size_bytes=len(pdf_bytes),
                storage_key=storage_key,
                page_count=1,
                created_at=datetime.now(UTC),
            )
        )
        s.add(Job(id=uuid.uuid4(), document_id=doc_id, status="succeeded", created_at=datetime.now(UTC)))
        s.commit()
    return doc_id


@pytest.mark.integration
def test_compare_routes_return_404_for_unowned_comparisons_and_documents(
    test_cfg: Settings,
    file_store: FileStore,
) -> None:
    """User B cannot read, summarise, delete or build comparisons from User A's data."""
    from clauseguard.db.models import Comparison

    user_a_id, client_a = _create_user_client("cmp_a@example.com")
    user_b_id, client_b = _create_user_client("cmp_b@example.com")

    doc_a1 = _seed_document(user_a_id, file_store, "1. Fees\nTen dollars.")
    doc_a2 = _seed_document(user_a_id, file_store, "1. Fees\nTwenty dollars.")
    doc_b1 = _seed_document(user_b_id, file_store, "1. Term\nOne year.")

    comp_a_id = uuid.uuid4()
    with get_session() as s:
        s.add(
            Comparison(
                id=comp_a_id,
                user_id=user_a_id,
                doc_a_id=doc_a1,
                doc_b_id=doc_a2,
                status="completed",
                result={"counts": {}},
                algorithm_version="test",
            )
        )
        s.commit()

    assert client_a.get(f"/v1/comparisons/{comp_a_id}").status_code == 200

    attempts = [
        ("GET", f"/v1/comparisons/{comp_a_id}", None),
        ("GET", f"/api/comparisons/{comp_a_id}", None),
        ("POST", f"/v1/comparisons/{comp_a_id}/summary", {}),
        ("DELETE", f"/v1/comparisons/{comp_a_id}", None),
        ("DELETE", f"/api/comparisons/{comp_a_id}", None),
        # Building a comparison from someone else's documents, in either slot.
        ("POST", "/v1/comparisons", {"doc_a_id": str(doc_a1), "doc_b_id": str(doc_a2)}),
        ("POST", "/v1/comparisons", {"doc_a_id": str(doc_a1), "doc_b_id": str(doc_b1)}),
        ("POST", "/v1/comparisons", {"doc_a_id": str(doc_b1), "doc_b_id": str(doc_a1)}),
    ]
    for method, url, body in attempts:
        res = client_b.request(method, url, json=body)
        assert res.status_code == 404, f"{method} {url} {body} -> {res.status_code}: {res.text}"

    # B's comparison list must not include A's comparison.
    listing = client_b.get("/v1/comparisons")
    assert listing.status_code == 200
    assert str(comp_a_id) not in listing.text

    # Nothing of A's was changed by B's attempts.
    with get_session() as s:
        assert s.get(Comparison, comp_a_id) is not None
        assert s.query(Comparison).filter(Comparison.user_id == user_b_id).count() == 0


@pytest.mark.integration
def test_failed_cross_user_writes_leave_owner_data_intact(
    test_cfg: Settings,
    file_store: FileStore,
) -> None:
    """A 404 must also mean nothing happened: B's deletes and feedback do not touch A's rows."""
    user_a_id, client_a = _create_user_client("intact_a@example.com")
    _user_b_id, client_b = _create_user_client("intact_b@example.com")
    doc_a = _seed_document(user_a_id, file_store, "1. Notice\nThirty days.")
    finding_id, conv_id = uuid.uuid4(), uuid.uuid4()
    with get_session() as s:
        s.add(
            FindingRow(
                id=finding_id, document_id=doc_a, module="consistency", type="t", severity="high",
                page=1, evidence="e", explanation="x", confidence=0.9,
            )
        )
        s.add(Conversation(id=conv_id, document_id=doc_a, title="A thread"))
        s.commit()

    assert client_b.delete(f"/v1/documents/{doc_a}").status_code == 404
    assert client_b.delete(f"/v1/conversations/{conv_id}").status_code == 404
    assert client_b.post(f"/v1/findings/{finding_id}/feedback", json={"verdict": "dismissed"}).status_code == 404
    # B's own bulk delete must only touch B's documents.
    assert client_b.delete("/v1/documents?confirm=true").status_code == 204

    with get_session() as s:
        assert s.get(Document, doc_a) is not None
        assert s.get(Conversation, conv_id) is not None
        assert s.get(FindingRow, finding_id) is not None
    assert client_a.get(f"/v1/documents/{doc_a}").status_code == 200
    findings = client_a.get(f"/v1/documents/{doc_a}/findings").json()
    assert all(not f.get("feedback") for f in findings["items"])
