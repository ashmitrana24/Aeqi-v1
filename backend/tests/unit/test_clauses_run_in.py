"""Run-in headings ("1. Term. The term is...") must split title from body text."""

from __future__ import annotations

import pytest

from clauseguard.parsing.clauses import segment_clauses
from tests.unit.test_clauses import _make_page


def _by_id(text: str) -> dict[str, tuple[str, str]]:
    return {c.clause_id: (c.heading, c.text) for c in segment_clauses([_make_page(text)])}


@pytest.mark.unit
def test_run_in_top_level() -> None:
    got = _by_id(
        "1. Term. The term of this Agreement is two years.\n"
        "2. Payment. Fees are due within 30 days.\n"
        "3. Governing Law. This Agreement is governed by the laws of Delaware."
    )
    assert got["1"] == ("Term", "The term of this Agreement is two years.")
    assert got["2"] == ("Payment", "Fees are due within 30 days.")
    assert got["3"] == ("Governing Law", "This Agreement is governed by the laws of Delaware.")


@pytest.mark.unit
def test_run_in_sublevel_and_caps() -> None:
    got = _by_id(
        "1. Definitions\n"
        "1.1 Term. The term is five years.\n"
        "1.2 LIMITATION OF LIABILITY. Neither party is liable for indirect loss.\n"
        "2. Termination\n"
        "2.1 Notice: Either party may terminate on 60 days notice."
    )
    assert got["1.1"] == ("Term", "The term is five years.")
    assert got["1.2"] == ("LIMITATION OF LIABILITY", "Neither party is liable for indirect loss.")
    assert got["2.1"] == ("Notice", "Either party may terminate on 60 days notice.")


@pytest.mark.unit
def test_run_in_continues_on_next_line() -> None:
    got = _by_id(
        "1. Confidentiality. Each party shall keep\nthe other party's information secret.\n"
        "2. Fees. Fees apply."
    )
    assert got["1"] == ("Confidentiality", "Each party shall keep\nthe other party's information secret.")


@pytest.mark.unit
def test_plain_heading_unchanged() -> None:
    got = _by_id("1. Term\nThe term is two years.\n2. Payment\nFees are due in 30 days.")
    assert got["1"] == ("Term", "The term is two years.")
    assert got["2"] == ("Payment", "Fees are due in 30 days.")


@pytest.mark.unit
def test_sentence_clause_goes_to_body_not_heading() -> None:
    got = _by_id(
        "1. The Supplier shall deliver the goods by the due date. Late delivery incurs a fee.\n"
        "2. Payment\nFees apply.\n"
        "3. Client engages Developer to perform the Project.\n"
        "4. Client may either: a) accept; or b) reject with written description of defects."
    )
    assert got["1"] == ("", "The Supplier shall deliver the goods by the due date. Late delivery incurs a fee.")
    assert got["3"] == ("", "Client engages Developer to perform the Project.")
    assert got["4"][0] == ""
    assert got["4"][1].startswith("Client may either")


@pytest.mark.unit
def test_long_title_case_heading_stays_heading() -> None:
    got = _by_id(
        "1. Remuneration of the Authority's Engineer\nFees are fixed.\n"
        "2. TERM AND TERMINATION OF THIS SERVICES AGREEMENT\nTwo years."
    )
    assert got["1"][0] == "Remuneration of the Authority's Engineer"
    assert got["2"][0] == "TERM AND TERMINATION OF THIS SERVICES AGREEMENT"
