"""Integration tests for Module 6: Ask ClauseGuard API, SSE streaming, and conversation persistence."""

from __future__ import annotations

import uuid

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.storage.file_store import FileStore
from clauseguard.worker.main import Worker


def _make_test_pdf() -> bytes:
    doc = pymupdf.open()
    p1_text = (
        "MASTER SERVICES AGREEMENT\n\n"
        "1. DEFINITIONS AND INTERPRETATION.\nIn this Agreement, capitalized terms have standard meanings.\n\n"
        "2. TERM AND TERMINATION.\nThis Agreement shall remain in effect for two years. Either party may terminate "
        "this Agreement for convenience upon sixty (60) days prior written notice.\n\n"
        "3. LIMITATION OF LIABILITY.\nIn no event shall either party's aggregate liability under this agreement "
        "exceed $500,000. In no event shall either party be liable for any consequential, indirect, or incidental damages.\n\n"
        "4. GOVERNING LAW.\nThis Agreement shall be governed by and construed in accordance with the laws of the State of Delaware."
    )
    p = doc.new_page(width=595, height=842)
    p.insert_textbox(pymupdf.Rect(50, 50, 500, 750), p1_text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.mark.integration
def test_ask_clauseguard_end_to_end_integration(
    client: TestClient,
    test_cfg: Settings,
    file_store: FileStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from clauseguard.llm.fake import FakeProvider
    fake_p = FakeProvider()
    fake_p.queue_response('"This Agreement shall be governed by and construed in accordance with the laws of the State of Delaware." [4]')
    fake_p.queue_response('"In no event shall either party\'s aggregate liability under this agreement exceed $500,000" [3].')
    fake_p.queue_response('Termination requires "sixty (60) days prior written notice" [2].')
    fake_p.queue_response('"This Agreement shall be governed by and construed in accordance with the laws of the State of Delaware." [4]')

    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: fake_p)
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    pdf_bytes = _make_test_pdf()

    # 1. Upload document and process
    upload_resp = client.post(
        "/v1/documents",
        files={"file": ("master_agreement.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 202
    doc_id = uuid.UUID(upload_resp.json()["document_id"])

    worker = Worker(cfg=test_cfg)
    processed = worker.run_once()
    assert processed >= 1

    # 2. Check LLM status
    status_resp = client.get("/v1/llm/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["persona"] == "Aeqi"
    assert status_data["available"] is True
    assert "api_key" not in status_data

    # 3. Check dynamic suggestions
    sug_resp = client.get(f"/v1/documents/{doc_id}/ask/suggestions")
    assert sug_resp.status_code == 200
    sug_data = sug_resp.json()
    assert 4 <= len(sug_data["suggestions"]) <= 6
    sug_categories = {s["category"] for s in sug_data["suggestions"]}
    assert "key_terms" in sug_categories or "obligations" in sug_categories

    # 4. Ask grounded question (non-streaming)
    ask_payload = {
        "question": "What is the governing law of the State of Delaware?",
        "stream": False,
    }
    ask_resp = client.post(f"/v1/documents/{doc_id}/ask", json=ask_payload)
    assert ask_resp.status_code == 200
    ask_data = ask_resp.json()

    conv_id = uuid.UUID(ask_data["conversation_id"])
    uuid.UUID(ask_data["message_id"])
    assert "Delaware" in ask_data["answer"]
    assert ask_data["status"] == "answered"
    assert len(ask_data["citations"]) > 0

    # 5. Follow-up question in same conversation
    followup_payload = {
        "conversation_id": str(conv_id),
        "question": "What is the liability cap under the agreement? It says $500,000.",
        "stream": False,
    }
    followup_resp = client.post(f"/v1/documents/{doc_id}/ask", json=followup_payload)
    assert followup_resp.status_code == 200
    followup_data = followup_resp.json()
    assert followup_data["conversation_id"] == str(conv_id)
    assert "$500,000" in followup_data["answer"]

    # 6. Check conversations list
    conv_list_resp = client.get(f"/v1/documents/{doc_id}/conversations")
    assert conv_list_resp.status_code == 200
    conv_items = conv_list_resp.json()
    assert len(conv_items) == 1
    assert conv_items[0]["id"] == str(conv_id)
    assert conv_items[0]["message_count"] == 4  # 2 user + 2 assistant

    # 7. Check conversation detail
    detail_resp = client.get(f"/v1/conversations/{conv_id}")
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert len(detail_data["messages"]) == 4
    assert detail_data["messages"][0]["role"] == "user"
    assert detail_data["messages"][1]["role"] == "assistant"
    assert len(detail_data["messages"][1]["citations"]) > 0

    # 8. Test SSE Streaming mode
    stream_payload = {
        "conversation_id": str(conv_id),
        "question": "What are the termination notice requirements?",
        "stream": True,
    }
    with client.stream("POST", f"/v1/documents/{doc_id}/ask", json=stream_payload) as stream_resp:
        assert stream_resp.status_code == 200
        assert "text/event-stream" in stream_resp.headers["content-type"]
        events = []
        for line in stream_resp.iter_lines():
            line_str = line.strip()
            if line_str.startswith("event:"):
                events.append(line_str.split("event:")[1].strip())

        assert "metadata" in events
        assert "citation" in events
        assert "delta" in events
        assert "done" in events

    # 9. Test conversation deletion
    del_resp = client.delete(f"/v1/conversations/{conv_id}")
    assert del_resp.status_code == 204

    # Verify conversation is gone
    get_del = client.get(f"/v1/conversations/{conv_id}")
    assert get_del.status_code == 404

    # 10. Test cascade delete from Document
    # Create a fresh conversation
    c_resp = client.post(
        f"/v1/documents/{doc_id}/ask",
        json={"question": "Where are dispute hearings held?", "stream": False},
    )
    assert c_resp.status_code == 200
    new_conv_id = uuid.UUID(c_resp.json()["conversation_id"])

    # Delete parent document
    del_doc = client.delete(f"/v1/documents/{doc_id}")
    assert del_doc.status_code == 204

    # Verify cascade deleted conversation
    get_conv_after = client.get(f"/v1/conversations/{new_conv_id}")
    assert get_conv_after.status_code == 404


@pytest.mark.integration
def test_live_ask_path_integrity_note_and_calculation_chips(
    client: TestClient,
    test_cfg: Settings,
    file_store: FileStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Item 2 live path test:

    1. Errors fixture answer on live streaming endpoint contains the integrity note naming clause 4 findings.
    2. Calculation sentences strip citation brackets e.g. [4] so they carry no chip.
    3. Clean_v2 fixture answer on live streaming endpoint contains no integrity note.
    """
    import json
    from pathlib import Path

    from clauseguard.llm.fake import FakeProvider

    fake_p = FakeProvider()
    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: fake_p)
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    fixtures_dir = Path(__file__).resolve().parent.parent / "fixtures" / "compare"
    errors_pdf = fixtures_dir / "software_services_agreement_india_errors.pdf"
    clean_v2_pdf = fixtures_dir / "software_services_agreement_india_clean_v2.pdf"

    # --- 1. Test errors fixture (has open findings on clause 4) ---
    fake_p.queue_response(
        "The total fixed fee is Rs. 18,50,000 [4]. The GST amount is stated as Rs. 3,63,000 [4].\n"
        "Calculated: Rs. 18,50,000 + Rs. 3,63,000 = Rs. 22,13,000 [4]"
    )

    upload_err = client.post(
        "/v1/documents",
        files={"file": ("errors.pdf", errors_pdf.read_bytes(), "application/pdf")},
    )
    assert upload_err.status_code == 202
    err_doc_id = uuid.UUID(upload_err.json()["document_id"])

    worker = Worker(cfg=test_cfg)
    processed = worker.run_once()
    assert processed >= 1

    ask_payload = {
        "question": "What is the total fee?",
        "stream": True,
    }

    with client.stream("POST", f"/v1/documents/{err_doc_id}/ask", json=ask_payload) as stream_resp:
        assert stream_resp.status_code == 200
        deltas = []
        done_data = None
        for line in stream_resp.iter_lines():
            line_str = line.strip()
            if line_str.startswith("event: delta"):
                continue
            if line_str.startswith("data:") and not done_data:
                try:
                    payload = json.loads(line_str[5:].strip())
                    if "text" in payload:
                        deltas.append(payload["text"])
                    elif "status" in payload:
                        done_data = payload
                except Exception:
                    pass

    full_streamed_answer = "".join(deltas)

    # 1. Answer must contain the integrity note naming clause 4 and its findings
    assert "Note: clause 4 has open findings:" in full_streamed_answer
    assert "figure and words disagree" in full_streamed_answer
    assert "GST" in full_streamed_answer or "percentage" in full_streamed_answer

    # 2. Calculation sentence must NOT carry a citation bracket [4]
    calc_line = next(line for line in full_streamed_answer.splitlines() if "Calculated:" in line)
    assert "[4]" not in calc_line, f"Calculation sentence should not carry citation: {calc_line}"

    # Verify persisted message in DB also contains the note and calculation without [4]
    conv_list = client.get(f"/v1/documents/{err_doc_id}/conversations").json()
    assert len(conv_list) >= 1
    conv_detail = client.get(f"/v1/conversations/{conv_list[0]['id']}").json()
    asst_msg = next(m for m in conv_detail["messages"] if m["role"] == "assistant")
    assert "Note: clause 4 has open findings:" in asst_msg["content"]
    assert "[4]" not in next(line for line in asst_msg["content"].splitlines() if "Calculated:" in line)

    # --- 2. Test clean_v2 fixture (zero open findings on clause 4) ---
    fake_p.queue_response(
        "The total fixed fee is Rs. 18,50,000 [4].\n"
        "Calculated: Rs. 18,50,000 + Rs. 3,33,000 = Rs. 21,83,000"
    )

    upload_clean = client.post(
        "/v1/documents",
        files={"file": ("clean_v2.pdf", clean_v2_pdf.read_bytes(), "application/pdf")},
    )
    assert upload_clean.status_code == 202
    clean_doc_id = uuid.UUID(upload_clean.json()["document_id"])

    processed = worker.run_once()
    assert processed >= 1

    with client.stream("POST", f"/v1/documents/{clean_doc_id}/ask", json=ask_payload) as stream_resp:
        assert stream_resp.status_code == 200
        clean_deltas = []
        for line in stream_resp.iter_lines():
            line_str = line.strip()
            if line_str.startswith("data:"):
                try:
                    payload = json.loads(line_str[5:].strip())
                    if "text" in payload:
                        clean_deltas.append(payload["text"])
                except Exception:
                    pass

    clean_answer = "".join(clean_deltas)
    # Must NOT contain integrity note
    assert "Note:" not in clean_answer
    assert "open findings" not in clean_answer

