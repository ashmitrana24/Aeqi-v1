"""Integration tests for Module 7 Compare Storage, API, Authorisation, and Cascading Deletes."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.sessions import create_session
from clauseguard.db.models import (
    Clause,
    Comparison,
    Document,
    Job,
    User,
)
from clauseguard.db.session import get_session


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


def _create_test_document(
    session,
    user_id: uuid.UUID,
    filename: str,
    clauses: list[dict[str, str]],
    job_status: str = "succeeded",
) -> Document:
    doc = Document(
        user_id=user_id,
        sha256=uuid.uuid4().hex,
        original_filename=filename,
        size_bytes=1024,
        storage_key=f"test/{filename}",
        page_count=1,
    )
    session.add(doc)
    session.flush()

    job = Job(
        document_id=doc.id,
        status=job_status,
        attempts=1,
        max_attempts=3,
        created_at=datetime.now(UTC),
    )
    session.add(job)

    for idx, c in enumerate(clauses):
        cl = Clause(
            document_id=doc.id,
            order_idx=idx,
            clause_id=c.get("clause_id", str(idx + 1)),
            heading=c.get("heading", f"Clause {idx + 1}"),
            text=c.get("text", "Sample clause body."),
            level=1,
            page_start=1,
            page_end=1,
            kind="clause",
        )
        session.add(cl)

    session.commit()
    session.refresh(doc)
    return doc


@pytest.mark.integration
def test_compare_own_documents_success() -> None:
    uid, client = _create_user_client(f"compare_user_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_a = _create_test_document(
            session,
            uid,
            "contract_v1.pdf",
            [
                {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for thirty (30) days."},
                {"clause_id": "2", "heading": "Fees", "text": "Fees are Rs. 10,000."},
            ],
        )
        doc_b = _create_test_document(
            session,
            uid,
            "contract_v2.pdf",
            [
                {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for fifteen (15) days."},
                {"clause_id": "2", "heading": "Fees", "text": "Fees are Rs. 10,000."},
            ],
        )
        da_id = str(doc_a.id)
        db_id = str(doc_b.id)

    res = client.post("/api/comparisons", json={"doc_a_id": da_id, "doc_b_id": db_id})
    assert res.status_code == 200
    data = res.json()

    assert data["doc_a_id"] == da_id
    assert data["doc_b_id"] == db_id
    assert data["status"] == "completed"
    assert data["result"]["counts"]["modified"] == 1
    assert data["result"]["counts"]["unchanged"] == 1
    assert data["result"]["counts"]["material_changes"] == 1

    comp_id = data["id"]

    # Verify GET /api/comparisons/{id}
    res_get = client.get(f"/api/comparisons/{comp_id}")
    assert res_get.status_code == 200
    assert res_get.json()["id"] == comp_id


@pytest.mark.integration
def test_compare_same_document_returns_422() -> None:
    uid, client = _create_user_client(f"same_doc_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc = _create_test_document(session, uid, "doc.pdf", [{"clause_id": "1", "heading": "Term", "text": "Text"}])
        doc_id = str(doc.id)

    res = client.post("/api/comparisons", json={"doc_a_id": doc_id, "doc_b_id": doc_id})
    assert res.status_code == 422
    assert "Cannot compare a document to itself" in res.json()["detail"]


@pytest.mark.integration
def test_compare_unprocessed_document_returns_409() -> None:
    uid, client = _create_user_client(f"unproc_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_a = _create_test_document(session, uid, "doc_a.pdf", [{"clause_id": "1", "heading": "A", "text": "A"}], job_status="succeeded")
        doc_b = _create_test_document(session, uid, "doc_b.pdf", [{"clause_id": "1", "heading": "B", "text": "B"}], job_status="processing")
        da_id = str(doc_a.id)
        db_id = str(doc_b.id)

    res = client.post("/api/comparisons", json={"doc_a_id": da_id, "doc_b_id": db_id})
    assert res.status_code == 409
    assert "not finished processing" in res.json()["detail"]


@pytest.mark.integration
def test_user_isolation_cannot_compare_other_user_document() -> None:
    """User B cannot compare User A's document; returns 404 (not 403)."""
    user_a_id, _client_a = _create_user_client(f"user_a_{uuid.uuid4().hex[:6]}@example.com")
    user_b_id, client_b = _create_user_client(f"user_b_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_a = _create_test_document(session, user_a_id, "user_a_contract.pdf", [{"clause_id": "1", "heading": "A", "text": "Secret"}])
        doc_b = _create_test_document(session, user_b_id, "user_b_contract.pdf", [{"clause_id": "1", "heading": "B", "text": "Open"}])
        da_id = str(doc_a.id)
        db_id = str(doc_b.id)

    # User B attempts to compare User A's document with their own
    res = client_b.post("/api/comparisons", json={"doc_a_id": da_id, "doc_b_id": db_id})
    assert res.status_code == 404
    assert res.json()["error"] == "not_found"


@pytest.mark.integration
def test_user_isolation_cannot_get_or_delete_other_user_comparison() -> None:
    """User B cannot view or delete User A's comparison; returns 404."""
    user_a_id, client_a = _create_user_client(f"user_a_{uuid.uuid4().hex[:6]}@example.com")
    _user_b_id, client_b = _create_user_client(f"user_b_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_a1 = _create_test_document(session, user_a_id, "a1.pdf", [{"clause_id": "1", "heading": "1", "text": "1"}])
        doc_a2 = _create_test_document(session, user_a_id, "a2.pdf", [{"clause_id": "1", "heading": "1", "text": "2"}])
        da1_id = str(doc_a1.id)
        da2_id = str(doc_a2.id)

    # User A creates comparison
    res_create = client_a.post("/api/comparisons", json={"doc_a_id": da1_id, "doc_b_id": da2_id})
    assert res_create.status_code == 200
    comp_id = res_create.json()["id"]

    # User B attempts to GET User A's comparison
    res_b_get = client_b.get(f"/api/comparisons/{comp_id}")
    assert res_b_get.status_code == 404

    # User B attempts to DELETE User A's comparison
    res_b_del = client_b.delete(f"/api/comparisons/{comp_id}")
    assert res_b_del.status_code == 404


@pytest.mark.integration
def test_compare_caching() -> None:
    """Subsequent POST requests for the same document pair return the cached record."""
    uid, client = _create_user_client(f"cache_user_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc1.pdf", [{"clause_id": "1", "heading": "1", "text": "A"}])
        doc_2 = _create_test_document(session, uid, "doc2.pdf", [{"clause_id": "1", "heading": "1", "text": "B"}])
        d1_id = str(doc_1.id)
        d2_id = str(doc_2.id)

    res1 = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res1.status_code == 200
    id1 = res1.json()["id"]

    res2 = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res2.status_code == 200
    id2 = res2.json()["id"]

    assert id1 == id2, "Expected cached comparison ID to be returned"


@pytest.mark.integration
def test_list_comparisons_paginated() -> None:
    uid, client = _create_user_client(f"list_user_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc1.pdf", [{"clause_id": "1", "heading": "1", "text": "A"}])
        doc_2 = _create_test_document(session, uid, "doc2.pdf", [{"clause_id": "1", "heading": "1", "text": "B"}])
        doc_3 = _create_test_document(session, uid, "doc3.pdf", [{"clause_id": "1", "heading": "1", "text": "C"}])
        d1_id, d2_id, d3_id = str(doc_1.id), str(doc_2.id), str(doc_3.id)

    client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d3_id})

    res = client.get("/api/comparisons?limit=10&offset=0")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.integration
def test_delete_comparison_and_document_cascade() -> None:
    """Deleting a document cascades to remove its comparison records."""
    uid, client = _create_user_client(f"cascade_user_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc1.pdf", [{"clause_id": "1", "heading": "1", "text": "A"}])
        doc_2 = _create_test_document(session, uid, "doc2.pdf", [{"clause_id": "1", "heading": "1", "text": "B"}])
        d1_id = str(doc_1.id)
        d2_id = str(doc_2.id)

    res = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res.status_code == 200
    comp_id = res.json()["id"]

    # Delete comparison directly
    res_del = client.delete(f"/api/comparisons/{comp_id}")
    assert res_del.status_code == 204

    res_get = client.get(f"/api/comparisons/{comp_id}")
    assert res_get.status_code == 404

    # Recreate comparison and delete document to test cascade
    res_recreate = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res_recreate.status_code == 200
    comp_id2 = uuid.UUID(res_recreate.json()["id"])

    # Delete doc_1 from DB
    with get_session() as session:
        doc_to_delete = session.execute(select(Document).where(Document.id == uuid.UUID(d1_id))).scalar_one()
        session.delete(doc_to_delete)
        session.commit()

        # Check comparison was cascaded
        comp_in_db = session.execute(select(Comparison).where(Comparison.id == comp_id2)).scalar_one_or_none()
        assert comp_in_db is None, "Comparison was not deleted on document cascade"


@pytest.mark.integration
def test_unverified_user_cannot_compare() -> None:
    """Unverified email user receives 403 Forbidden."""
    _uid, client = _create_user_client(f"unverified_{uuid.uuid4().hex[:6]}@example.com", verified=False)

    fake_id = str(uuid.uuid4())
    res = client.post("/api/comparisons", json={"doc_a_id": fake_id, "doc_b_id": fake_id})
    assert res.status_code == 403


@pytest.mark.integration
def test_compare_summary_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    """POST /api/comparisons/{id}/summary returns the model's summary once it is verified."""
    import clauseguard.compare.summary as summary_module
    from clauseguard.llm.fake import FakeProvider

    llm = FakeProvider()
    llm.queue_response("The term was reduced from thirty (30) days to fifteen (15) days [c1].")
    monkeypatch.setattr(summary_module, "get_provider", lambda cfg: llm)

    uid, client = _create_user_client(f"sum_user_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc1.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for thirty (30) days."}
        ])
        doc_2 = _create_test_document(session, uid, "doc2.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for fifteen (15) days."}
        ])
        d1_id, d2_id = str(doc_1.id), str(doc_2.id)

    res_comp = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res_comp.status_code == 200
    comp_id = res_comp.json()["id"]

    res_sum = client.post(f"/api/comparisons/{comp_id}/summary", json={"consent_granted": True})
    assert res_sum.status_code == 200
    data = res_sum.json()
    assert "summary" in data
    assert len(data["summary"]) > 0
    assert data["verified"] is True


@pytest.mark.integration
def test_compare_failed_summary_is_not_persisted(monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed or unverified fallback comparison summary is not persisted in DB."""
    uid, client = _create_user_client(f"sum_fail_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc1.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for thirty (30) days."}
        ])
        doc_2 = _create_test_document(session, uid, "doc2.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement lasts for fifteen (15) days."}
        ])
        d1_id, d2_id = str(doc_1.id), str(doc_2.id)

    res_comp = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res_comp.status_code == 200
    comp_id = res_comp.json()["id"]

    # Mock explain_changes to return an unverified fallback with error_reason
    import clauseguard.api.compare_routes as cr
    monkeypatch.setattr(
        cr,
        "explain_changes",
        lambda **kwargs: {
            "summary": "Deterministic fallback [c1].",
            "citations": [],
            "verified": False,
            "verification_note": "Failed verification",
            "requires_consent": False,
            "provider": "openai_compat",
            "error_reason": "failed_verification",
        },
    )

    res_sum = client.post(f"/api/comparisons/{comp_id}/summary", json={"consent_granted": True})
    assert res_sum.status_code == 200
    assert res_sum.json()["verified"] is False
    assert res_sum.json()["error_reason"] == "failed_verification"

    # Verify that DB comp.summary was NOT persisted
    with get_session() as session:
        db_comp = session.execute(select(Comparison).where(Comparison.id == uuid.UUID(comp_id))).scalar_one()
        assert db_comp.summary is None


@pytest.mark.integration
def test_reprocessing_with_different_parser_version_invalidates_cache() -> None:
    """Reprocessing a document with a different parser_version invalidates the cached comparison."""
    uid, client = _create_user_client(f"parser_cache_{uuid.uuid4().hex[:6]}@example.com")

    with get_session() as session:
        doc_1 = _create_test_document(session, uid, "doc_v1.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement shall last for two (2) years."}
        ])
        doc_2 = _create_test_document(session, uid, "doc_v2.pdf", [
            {"clause_id": "1", "heading": "Term", "text": "This agreement shall last for five (5) years."}
        ])
        d1_id, d2_id = str(doc_1.id), str(doc_2.id)

    # 1. Initial compare: creates comparison 1
    res1 = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res1.status_code == 200
    comp_id1 = res1.json()["id"]

    # 2. Subsequent compare with same parser version returns cached comparison 1
    res1_cached = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res1_cached.status_code == 200
    assert res1_cached.json()["id"] == comp_id1

    # 3. Simulate reprocessing doc_1 with an updated parser_version (e.g. 2.0.0)
    with get_session() as session:
        d1 = session.execute(select(Document).where(Document.id == uuid.UUID(d1_id))).scalar_one()
        d1.parser_version = "2.0.0"
        session.commit()

    # 4. Third compare: cache must be invalidated, creating a new comparison
    res2 = client.post("/api/comparisons", json={"doc_a_id": d1_id, "doc_b_id": d2_id})
    assert res2.status_code == 200
    comp_id2 = res2.json()["id"]
    assert comp_id2 != comp_id1, "Comparison cache was not invalidated after parser_version changed!"

    # 5. Verify in DB that comp_id2 has parser_version_a = '2.0.0'
    with get_session() as session:
        comp2_db = session.execute(select(Comparison).where(Comparison.id == uuid.UUID(comp_id2))).scalar_one()
        assert comp2_db.parser_version_a == "2.0.0"
        assert comp2_db.parser_version_b == "1.0.0"
