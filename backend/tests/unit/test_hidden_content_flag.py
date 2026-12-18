"""has_hidden_content: document-level hidden-text flag from forensics findings."""

from __future__ import annotations

from types import SimpleNamespace

from clauseguard.ask.privacy import has_hidden_content


def _f(module: str, ftype: str) -> SimpleNamespace:
    return SimpleNamespace(module=module, type=ftype, details={})


def test_flag_true_for_hidden_text_finding_without_snippet() -> None:
    assert has_hidden_content([_f("pdf_forensics", "hidden_text")]) is True


def test_flag_false_for_other_findings() -> None:
    assert has_hidden_content([_f("pdf_forensics", "incremental_update"), _f("consistency", "hidden_text")]) is False


def test_flag_false_when_none() -> None:
    assert has_hidden_content(None) is False
    assert has_hidden_content([]) is False
