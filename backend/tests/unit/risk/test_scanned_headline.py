"""A scanned (unreadable) document must never get an all-clear headline."""

from __future__ import annotations

from clauseguard.risk.aggregate import summarize
from tests.unit.risk.test_aggregate import _make_finding


def test_scanned_document_headline_is_not_all_clear() -> None:
    s = summarize([], coverage_inputs={"needs_ocr": True, "clause_count": 1, "unsegmented": True})
    assert "No significant integrity risks" not in s.headline
    assert "scanned" in s.headline.lower()
    assert s.has_coverage_warning


def test_scanned_document_with_findings_still_says_text_unread() -> None:
    s = summarize(
        [_make_finding("incremental_update", "high", module="pdf_forensics")],
        coverage_inputs={"needs_ocr": True, "clause_count": 1, "unsegmented": True},
    )
    assert "scanned" in s.headline.lower()


def test_readable_clean_document_unchanged() -> None:
    s = summarize([], coverage_inputs={"needs_ocr": False, "clause_count": 12})
    assert "No significant integrity risks" in s.headline
