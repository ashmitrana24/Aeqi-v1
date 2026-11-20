"""Module 7: Version Comparison ('Compare') package.

Pure deterministic diff engine, clause alignment, material change extraction,
and findings delta computation.
"""

from __future__ import annotations

from clauseguard.compare.aligner import ClauseData, align_clauses
from clauseguard.compare.diff import DiffSegment, compute_word_diff
from clauseguard.compare.engine import ALGORITHM_VERSION, compare_documents
from clauseguard.compare.findings_delta import FindingsDelta, compute_findings_delta
from clauseguard.compare.materiality import MaterialChange, extract_clause_changes
from clauseguard.compare.normalizer import (
    normalize_for_compare,
    normalize_for_display,
)

__all__ = [
    "ALGORITHM_VERSION",
    "ClauseData",
    "DiffSegment",
    "FindingsDelta",
    "MaterialChange",
    "align_clauses",
    "compare_documents",
    "compute_findings_delta",
    "compute_word_diff",
    "extract_clause_changes",
    "normalize_for_compare",
    "normalize_for_display",
]
