"""Table-of-contents entries must not become (duplicate, empty) clauses."""

from __future__ import annotations

from itertools import pairwise

import pytest

from clauseguard.parsing.clauses import segment_clauses
from tests.unit.test_clauses import _make_page


def _seg(text: str):
    return segment_clauses([_make_page(text)])


@pytest.mark.unit
def test_dot_leaders_without_page_number_are_toc() -> None:
    cl = _seg(
        "CONTENTS\n1. Definitions ..............\n2. Term ..............\n"
        "1. Definitions\nWords have meanings.\n2. Term\nThe term is two years.\n"
    )
    ids = [c.clause_id for c in cl if c.kind == "clause"]
    assert ids == ["1", "2"]
    assert cl[1].text == "Words have meanings."


@pytest.mark.unit
def test_leading_toc_without_leaders_is_dropped_into_preamble() -> None:
    cl = _seg(
        "AGREEMENT\n1. Definitions\n2. Term\n3. Fees\n"
        "1. Definitions\nWords have meanings.\n2. Term\nTwo years.\n3. Fees\nMonthly fees.\n"
    )
    clauses = [c for c in cl if c.kind == "clause"]
    assert [c.clause_id for c in clauses] == ["1", "2", "3"]
    assert all(c.text for c in clauses)
    assert cl[0].kind == "preamble" and "Definitions" in cl[0].text
    # offsets stay contiguous
    for a, b in pairwise(cl):
        assert a.char_end == b.char_start


@pytest.mark.unit
def test_empty_parent_heading_is_kept() -> None:
    cl = _seg("1. General\n1.1 Term. The term is two years.\n1.2 Fees. Fees apply.\n2. Law\nDelaware law.")
    assert [c.clause_id for c in cl if c.kind == "clause"] == ["1", "1.1", "1.2", "2"]


@pytest.mark.unit
def test_repeated_id_with_bodies_both_kept() -> None:
    cl = _seg("1. Alpha\nFirst body.\n2. Beta\nSecond.\n1. Alpha again\nThird body.\n2. Gamma\nFourth.")
    ids = [c.clause_id for c in cl if c.kind == "clause"]
    assert ids == ["1", "2", "1_2", "2_2"]  # both kept; repeats suffixed so ids are unique
